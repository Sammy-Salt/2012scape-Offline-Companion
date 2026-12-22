#!/usr/bin/env python3
"""PASS31.84 gate: 2012Scape map from the 727 cache (tiles) + Darkan NPC spawns."""
import json, subprocess
from pathlib import Path
R = Path(__file__).resolve().parents[1]; S = R / "site"
html = (S / "map.html").read_text(encoding="utf-8"); js = (S / "js/pages/map.js").read_text(encoding="utf-8")
for n in ("data/map2012/layers.js", "data/map2012/npcs.js", "mapSearch", "mapShow", "mapFloor"):
    assert n in html, n
for n in ("L.CRS.Simple", "yOffset", "esc(", "dropPin", "Math.floor(latlng.lng)"):
    assert n in js, n
assert not (S / "data/map/npcs.js").exists() and not (S / "data/map/assets").exists(), "2009Scape map data must be gone"
assert subprocess.run(["node", "--check", str(S / "js/pages/map.js")]).returncode == 0
layers = json.loads((S / "data/map2012/layers.js").read_text().split("=", 1)[1].rsplit(";", 1)[0])
for name, d in layers.items():
    assert d["yOffset"] % 128 == 0, name
    tiles = list((S / d["dir"] / "7").glob("*/*.png"))
    assert len(tiles) > 250, (name, len(tiles))
    for z in range(0, 8):
        assert (S / d["dir"] / str(z)).is_dir(), (name, z)
assert (S / "data/map2012/surface/7/50/77.png").exists(), "Lumbridge region tile"
npcs = json.loads((S / "data/map2012/npcs.js").read_text().split("=", 1)[1].rsplit(";", 1)[0])
assert npcs["Hans"]["at"][0][:2] == [3207, 3233], "Hans stands in Lumbridge Castle"
assert len(npcs) > 1500
for t in (R / "data-pipeline/cache/jagcache.py", R / "data-pipeline/cache/render_map.py", R / "data-pipeline/build_map_npcs.py"):
    assert t.exists(), t
print("PASS31.84 gate: 2012Scape map tiles + spawns, errors=0")
