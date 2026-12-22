#!/usr/bin/env python3
"""Build site/data/map2012/npcs.js from the Darkan world server data (ADR-0008, source 1).

usage: build_map_npcs.py DARKAN_SERVER_CHECKOUT
Inputs : data/npcs/spawns/rsSpawns.json (npcId + tile), developer-information/npcList.txt ("id - Name (level)")
Output : window.WAYFINDER_NPCS = {"Name": {"lvl": n, "at": [[x, y, plane], ...]}, ...}
"""
import json, re, sys
from pathlib import Path

src = Path(sys.argv[1])
names = {}
for line in (src / "developer-information/npcList.txt").read_text(encoding="utf-8", errors="replace").splitlines():
    m = re.match(r"(\d+) - (.*?)(?: \((\d+)\))?$", line)
    if m and m.group(2) and m.group(2).lower() != "null":
        names[int(m.group(1))] = (m.group(2).strip(), int(m.group(3) or 0))
out = {}
skipped = 0
for sp in json.loads((src / "data/npcs/spawns/rsSpawns.json").read_text()):
    n = names.get(sp["npcId"])
    if not n:
        skipped += 1
        continue
    t = sp["tile"]
    e = out.setdefault(n[0], {"lvl": n[1], "at": []})
    e["lvl"] = max(e["lvl"], n[1])
    e["at"].append([t["x"], t["y"], t["plane"]])
dest = Path(__file__).resolve().parents[1] / "site/data/map2012/npcs.js"
dest.write_text("window.WAYFINDER_NPCS=" + json.dumps(out, separators=(",", ":"), sort_keys=True) + ";\n")
print(f"{len(out)} names, {sum(len(v['at']) for v in out.values())} spawns, {skipped} spawns without a name -> {dest} ({dest.stat().st_size//1024} KB)")
