# PASS31.84 – World map rebuilt for 2012Scape from the game cache

- Replaced the 2009Scape/OSRS map (tiles, locations, shops, monsters, icons, points, ~6,600 files) with a map rendered from the Darkan **build 727 cache** (`darkanrs/cache`, copied to `Sammy-Salt/2012scape-cache-data` in 95 MB parts; reassembled and checksum-verified).
- `data-pipeline/cache/jagcache.py`: pure-Python cache reader (JS5 containers, reference tables, multi-file groups, XTEA). Terrain opcodes and underlay/overlay opcodes were checked against Darkan's unpacked JSON (`darkanrs/cache-unpacked`, `docs/cache-source.md` in `darkanrs/server`).
- `data-pipeline/cache/render_map.py`: renders terrain colours (underlays blended 3x3, overlays, water) for plane 0 into a Leaflet tile pyramid: **surface** (regions x 26–64, y 39–64) and **underground** (x 35–59, y 141–162). One region = one 256 px tile at zoom 7 (4 px per game tile). `yOffset` is a multiple of 128 so every zoom level lines up with Leaflet's grid.
- `data-pipeline/build_map_npcs.py`: NPC names, levels and spawn tiles (14,985 spawns, 1,855 names) from the Darkan world server data.
- `site/js/pages/map.js` rewritten: surface/underground switch, NPC search, Show on map (banks, fishing spots, shopkeepers, slayer masters), drop pin with x/y, URL `?x=&y=`.
- Known limits: terrain colours only (no buildings, trees, walls or textures yet); only plane 0; shop and quest locations are not on the map yet; the 2023 Darkan spawn list is used until the newer GitLab data is imported.
- `audit/map-boundary.sha256` re-baselined for the new map files. Tests for the old map (35, 36, 39, 63–67, 69, 72, 77, 79, 81) were removed and replaced by `tests/test_pass31_84.py`.
