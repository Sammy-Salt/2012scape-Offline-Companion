#!/usr/bin/env python3
"""Render the 727 cache's surface terrain into a Leaflet XYZ tile pyramid.

usage: render_map.py CACHE_DIR OUT_DIR [--only RX_RY] [--plane N]
One region (64x64 tiles) is one tile at the highest zoom; lower zooms merge 2x2.
Tile (z, X, Y): X = region x, Y = yOffset - 1 - region y at the highest zoom (yOffset is a multiple of 128).
"""
import argparse, json, sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from jagcache import Cache, java_hash, parse_terrain, parse_underlay, parse_overlay

S = 4  # pixels per game tile at the highest zoom


def shade(rgb, k=1.0):
    r, g, b = (rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255
    return (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)))


def rot(pts, r):
    for _ in range(r):
        pts = [(1 - y, x) for x, y in pts]
    return pts


SHAPES = {
    1: [(0, 0), (1, 0), (0, 1)], 2: [(0, 0), (1, 0), (0, 1)],
    3: [(1, 0), (1, 1), (0, 1)], 4: [(1, 0), (1, 1), (0, 1)],
    5: [(0, 0), (1, 0), (1, 1), (0, 1)],
}


class Palette:
    def __init__(self, cache):
        self.under = {k: parse_underlay(d) for k, d in cache.files(2, 1).items()}
        self.over = {}
        for k, d in cache.files(2, 4).items():
            self.over[k] = parse_overlay(d)

    def underlay_rgb(self, token):
        d = self.under.get(token - 1)
        return d.get("rgb", 0x203020) if d else 0x203020

    def overlay_rgb(self, token):
        d = self.over.get(token - 1)
        if not d:
            return None, False
        if "water_rgb" in d:
            return d["water_rgb"], True
        rgb = d.get("rgb")
        if rgb is None or rgb == 0xFF00FF:
            rgb = d.get("blend", 0x808080)
        return rgb, False


def render_region(cache, pal, rx, ry, plane=0, light=1.45):
    arch = cache.table(5)["byname"].get(java_hash(f"m{rx}_{ry}"))
    if arch is None:
        return None
    grid = parse_terrain(cache.archive(5, arch), plane + 1)[plane]
    # underlay colours, 3x3 blur like the client's blending
    base = [[shade(pal.underlay_rgb(grid[x][y][0]) if grid[x][y][0] else 0x202020, light) for y in range(64)] for x in range(64)]
    img = Image.new("RGB", (64 * S, 64 * S))
    d = ImageDraw.Draw(img)
    for x in range(64):
        for y in range(64):
            acc, n = [0, 0, 0], 0
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < 64 and 0 <= yy < 64 and grid[xx][yy][0]:
                        c = base[xx][yy]; acc[0] += c[0]; acc[1] += c[1]; acc[2] += c[2]; n += 1
            col = tuple(v // n for v in acc) if n else base[x][y]
            px, py = x * S, (63 - y) * S
            d.rectangle([px, py, px + S - 1, py + S - 1], fill=col)
            u, o, shape, r, st, h = grid[x][y]
            if o:
                rgb, water = pal.overlay_rgb(o)
                if rgb is None:
                    continue
                ocol = shade(rgb, 1.0 if water else light)
                if shape in (0, 5) or shape >= 6:
                    d.rectangle([px, py, px + S - 1, py + S - 1], fill=ocol)
                else:
                    pts = rot(SHAPES[shape], r)
                    poly = [(px + X * (S - 1), py + (1 - Y) * (S - 1)) for X, Y in pts]
                    d.polygon(poly, fill=ocol)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cache"); ap.add_argument("out")
    ap.add_argument("--only"); ap.add_argument("--plane", type=int, default=0)
    ap.add_argument("--bbox", help="rx0,rx1,ry0,ry1 inclusive")
    a = ap.parse_args()
    cache = Cache(a.cache); pal = Palette(cache)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    names = cache.table(5)["byname"]
    regions = []
    for rx in range(0, 160):
        for ry in range(0, 260):
            if java_hash(f"m{rx}_{ry}") in names:
                regions.append((rx, ry))
    if a.bbox:
        x0, x1, y0, y1 = map(int, a.bbox.split(","))
        regions = [r for r in regions if x0 <= r[0] <= x1 and y0 <= r[1] <= y1]
    if a.only:
        rx, ry = map(int, a.only.split("_")); regions = [(rx, ry)]
    maxy = max(r[1] for r in regions)
    offset = (maxy // 128 + 1) * 128  # multiple of 128 so every zoom level lines up with Leaflet's tile grid
    tiles = {}
    for rx, ry in regions:
        im = render_region(cache, pal, rx, ry, a.plane)
        if im is not None:
            tiles[(rx, offset - 1 - ry)] = im
    zmax = 7  # a region is one tile here; lower zooms merge 2x2
    meta = {"regions": len(tiles), "maxRegionY": maxy, "yOffset": offset, "minX": min(r[0] for r in regions), "maxX": max(r[0] for r in regions),
            "minY": min(r[1] for r in regions), "tileSize": 256, "zoomMax": zmax, "pixelsPerTile": S}
    cur = tiles
    for z in range(zmax, -1, -1):
        folder = out / str(z)
        for (X, Y), im in cur.items():
            p = folder / str(X) / f"{Y}.png"
            p.parent.mkdir(parents=True, exist_ok=True)
            im.quantize(colors=128, method=Image.MEDIANCUT).save(p, optimize=True)
        if z == 0:
            break
        nxt = {}
        for (X, Y), im in cur.items():
            key = (X // 2, Y // 2)
            if key not in nxt:
                nxt[key] = Image.new("RGB", (256, 256), (0, 0, 0))
            nxt[key].paste(im.resize((128, 128), Image.LANCZOS), ((X % 2) * 128, (Y % 2) * 128))
        cur = nxt
    (out / "meta.json").write_text(json.dumps(meta))
    print(meta)


if __name__ == "__main__":
    main()
