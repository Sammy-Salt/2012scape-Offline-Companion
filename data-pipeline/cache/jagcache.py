"""Minimal reader for the RuneScape build-727 cache (main_file_cache.dat2 + .idxN).

Only what the companion needs: containers (none/bzip2/gzip), reference tables
(formats 5-7), multi-file groups and XTEA for map archives. Pure Python, no deps.
"""
from __future__ import annotations
import bz2, struct, zlib
from pathlib import Path

SECTOR = 520


def java_hash(text: str) -> int:
    h = 0
    for ch in text:
        h = (31 * h + ord(ch)) & 0xFFFFFFFF
    return h - (1 << 32) if h & 0x80000000 else h


class Buf:
    def __init__(self, data: bytes, pos: int = 0):
        self.d, self.p = data, pos

    def u8(self):
        v = self.d[self.p]; self.p += 1; return v

    def u16(self):
        v = struct.unpack_from(">H", self.d, self.p)[0]; self.p += 2; return v

    def i32(self):
        v = struct.unpack_from(">i", self.d, self.p)[0]; self.p += 4; return v

    def u24(self):
        v = int.from_bytes(self.d[self.p:self.p + 3], "big"); self.p += 3; return v

    def smart32(self):  # big smart: 2 bytes, or 4 bytes with the top bit set
        if self.d[self.p] & 0x80:
            return self.i32() & 0x7FFFFFFF
        return self.u16()


def xtea_decrypt(data: bytes, keys, start: int, end: int) -> bytes:
    out = bytearray(data)
    for off in range(start, start + ((end - start) // 8) * 8, 8):
        v0, v1 = struct.unpack_from(">II", out, off)
        s = (0x9E3779B9 * 32) & 0xFFFFFFFF
        for _ in range(32):
            v1 = (v1 - ((((v0 << 4) ^ (v0 >> 5)) + v0) ^ (s + (keys[(s >> 11) & 3] & 0xFFFFFFFF)))) & 0xFFFFFFFF
            s = (s - 0x9E3779B9) & 0xFFFFFFFF
            v0 = (v0 - ((((v1 << 4) ^ (v1 >> 5)) + v1) ^ (s + (keys[s & 3] & 0xFFFFFFFF)))) & 0xFFFFFFFF
        struct.pack_into(">II", out, off, v0, v1)
    return bytes(out)


def unwrap(container: bytes, keys=None) -> bytes:
    """Container bytes (no version trailer needed) -> decompressed payload."""
    comp = container[0]
    clen = struct.unpack_from(">I", container, 1)[0]
    end = 5 + clen + (4 if comp else 0)
    if keys:
        container = xtea_decrypt(container, keys, 5, end)
    if comp == 0:
        return container[5:5 + clen]
    ulen = struct.unpack_from(">I", container, 5)[0]
    body = container[9:9 + clen]
    if comp == 1:
        out = bz2.decompress(b"BZh1" + body)
    elif comp == 2:
        out = zlib.decompress(body, 31)
    else:
        raise ValueError(f"unsupported compression {comp}")
    if len(out) != ulen:
        raise ValueError(f"length mismatch {len(out)} != {ulen}")
    return out


class Cache:
    def __init__(self, folder):
        self.dir = Path(folder)
        self.dat = open(self.dir / "main_file_cache.dat2", "rb")
        self.idx = {}
        self._tables = {}

    def _index_bytes(self, index: int) -> bytes:
        if index not in self.idx:
            self.idx[index] = (self.dir / f"main_file_cache.idx{index}").read_bytes()
        return self.idx[index]

    def read_raw(self, index: int, archive: int) -> bytes | None:
        table = self._index_bytes(index)
        if (archive + 1) * 6 > len(table):
            return None
        size = int.from_bytes(table[archive * 6:archive * 6 + 3], "big")
        sector = int.from_bytes(table[archive * 6 + 3:archive * 6 + 6], "big")
        if size == 0 or sector == 0:
            return None
        out, chunk = bytearray(), 0
        header = 10 if archive > 65535 else 8
        while len(out) < size:
            self.dat.seek(sector * SECTOR)
            block = self.dat.read(SECTOR)
            take = min(size - len(out), SECTOR - header)
            if header == 8:
                a, c = struct.unpack_from(">HH", block, 0)
                nxt = int.from_bytes(block[4:7], "big"); i = block[7]
            else:
                a, c = struct.unpack_from(">IH", block, 0)
                nxt = int.from_bytes(block[6:9], "big"); i = block[9]
            if a != archive or c != chunk or i != index:
                raise ValueError(f"sector chain broken at index {index} archive {archive}")
            out += block[header:header + take]
            sector, chunk = nxt, chunk + 1
        return bytes(out)

    def table(self, index: int) -> dict:
        if index in self._tables:
            return self._tables[index]
        b = Buf(unwrap(self.read_raw(255, index)))
        protocol = b.u8()
        if protocol >= 6:
            b.i32()
        flags = b.u8()
        count = b.smart32() if protocol >= 7 else b.u16()
        ids, acc = [], 0
        for _ in range(count):
            acc += b.smart32() if protocol >= 7 else b.u16()
            ids.append(acc)
        names = {}
        if flags & 1:
            for a in ids:
                names[a] = b.i32()
        for a in ids:
            b.i32()  # crc
        if flags & 2:
            b.p += 64 * count
        if flags & 4:
            b.p += 8 * count
        versions = {a: b.i32() for a in ids}
        fcount = {a: (b.smart32() if protocol >= 7 else b.u16()) for a in ids}
        files = {}
        for a in ids:
            acc, fl = 0, []
            for _ in range(fcount[a]):
                acc += b.smart32() if protocol >= 7 else b.u16()
                fl.append(acc)
            files[a] = fl
        t = {"ids": ids, "names": names, "files": files, "versions": versions,
             "byname": {h: a for a, h in names.items()}}
        self._tables[index] = t
        return t

    def archive(self, index: int, archive: int, keys=None) -> bytes | None:
        raw = self.read_raw(index, archive)
        return None if raw is None else unwrap(raw, keys)

    def files(self, index: int, archive: int, keys=None) -> dict[int, bytes]:
        data = self.archive(index, archive, keys)
        ids = self.table(index)["files"][archive]
        if len(ids) == 1:
            return {ids[0]: data}
        chunks = data[-1]
        n = len(ids)
        p = len(data) - 1 - chunks * n * 4
        sizes = [[0] * n for _ in range(chunks)]
        for c in range(chunks):
            acc = 0
            for f in range(n):
                acc += struct.unpack_from(">i", data, p)[0]; p += 4
                sizes[c][f] = acc
        out = {i: bytearray() for i in ids}
        pos = 0
        for c in range(chunks):
            for f, fid in enumerate(ids):
                out[fid] += data[pos:pos + sizes[c][f]]; pos += sizes[c][f]
        return {k: bytes(v) for k, v in out.items()}


def parse_terrain(data: bytes, levels: int = 4):
    """-> dict level -> 64x64 list [x][y] of (underlay, overlay, shape, rotation, settings, height|None)."""
    b = Buf(data)
    out = {}
    for lv in range(levels):
        grid = [[None] * 64 for _ in range(64)]
        for x in range(64):
            for y in range(64):
                under = over = shape = rot = settings = 0
                height = None
                while True:
                    op = b.u8()
                    if op == 0:
                        break
                    if op == 1:
                        height = b.u8(); break
                    if op <= 49:
                        over = b.u8(); shape = (op - 2) >> 2; rot = (op - 2) & 3
                    elif op <= 81:
                        settings = op - 49
                    else:
                        under = op - 81
                grid[x][y] = (under, over, shape, rot, settings, height)
        out[lv] = grid
    return out


def region_archive(cache, rx: int, ry: int, prefix: str = "m"):
    return cache.table(5)["byname"].get(java_hash(f"{prefix}{rx}_{ry}"))


def parse_underlay(d: bytes) -> dict:
    b, r = Buf(d), {}
    while True:
        op = b.u8()
        if op == 0: break
        if op == 1: r["rgb"] = b.u24()
        elif op == 2: r["tex"] = b.u16()
        elif op == 3: r["scale"] = b.u16() * 4
        elif op in (4, 5): pass
        else: raise ValueError(f"underlay opcode {op}")
    return r


def parse_overlay(d: bytes) -> dict:
    """Opcodes checked against Darkan's unpacked JSON (config/overlay)."""
    b, r = Buf(d), {"hide_underlay": True}
    while True:
        op = b.u8()
        if op == 0: break
        if op == 1: r["rgb"] = b.u24()
        elif op == 2: r["tex_b"] = b.u8()
        elif op == 3: r["tex"] = b.u16()
        elif op == 5: r["hide_underlay"] = False
        elif op == 7: r["blend"] = b.u24()
        elif op == 8: pass
        elif op == 9: r["scale"] = b.u16() * 4
        elif op == 10: pass
        elif op == 11: r["slot"] = b.u8()
        elif op == 12: r["underlay_overrides"] = True
        elif op == 13: r["water_rgb"] = b.u24()
        elif op == 14: r["water_scale"] = b.u8() * 4
        elif op == 15: r["water_intensity"] = b.u16()
        elif op == 16: b.u8()
        else: raise ValueError(f"overlay opcode {op}")
    return r
