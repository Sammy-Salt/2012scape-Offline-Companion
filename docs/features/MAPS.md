# Maps

The world map shows the 2012Scape (Darkan, build 727) world rendered from the game cache.

- **Tiles:** `site/data/map2012/{surface,underground}/<zoom>/<x>/<y>.png`, built by `data-pipeline/cache/render_map.py` (see PASS31.84). Terrain colours only for now.
- **NPC spawns:** `site/data/map2012/npcs.js`, built by `data-pipeline/build_map_npcs.py` from Darkan's world server data.
- **Layers:** `site/data/map2012/layers.js` holds region bounds and the tile Y offset.
- **Page:** `site/map.html` and `site/js/pages/map.js`: search, Show on map, surface/underground switch, drop pin with x/y.
- **Coordinates:** Leaflet `lat` = game y, `lng` = game x. Underground is y >= 6400.
- **Not yet on the map:** shops, quests, items, buildings and objects, upper floors.
