# Darkan (2012Scape, build 727) data audit – 2026-12-22

Purpose: find out what real 2012Scape data exists to replace the 2009Scape data this repository was copied from.

## What was checked

| Source | Result |
| --- | --- |
| `Sammy-Salt/2012scape-mobile` (GitHub) | Launcher only (PojavLauncher fork that downloads the Darkan 727 client). **No game data.** |
| `DarkanRS/*` on GitHub | Not reachable. Darkan moved to GitLab (`gitlab.com/darkanrs/world-server`, archived/read-only). |
| `gitlab.com/darkanrs/world-server` | Blocked from this session's network, and its web pages need JavaScript, so it cannot be read here. **Newest data (tags up to 2.0.x) is therefore not audited.** |
| `titandino/rsps-world-server` (GitHub) | Reachable. A fork of the Darkan world server, last commit 2023-02-17, GPL-3.0. Audited below. |

## What the 2023 fork contains

| Data | Where | Size | Fits app page |
| --- | --- | --- | --- |
| NPC drop tables | `data/npcs/drops/*.json` | 712 files, 688 NPC names, chance/outOf + shared `rollTable` references | Drop stats, monsters, items (drops) |
| Shops | `data/items/shops/*.json` | 708 files (243 top-level), stock, currency, general/buy-only flags | Shops, map |
| NPC combat definitions | `data/npcs/combatdefs/**` | 2,576 files: hitpoints, max hit, combat levels, attack style, aggression | Monsters, combat stats |
| NPC spawns | `data/npcs/spawns/rsSpawns.json` | 16,225 spawns with x/y/plane | Map |
| Item spawns | `data/items/spawns/spawns.json` | 503 | Map |
| Item config | `data/items/config.json` | 25,357 items: name key, examine text, weight | Items |
| Item names | `developer-information/item_names.json` | ~31,800 id/name pairs (text format) | Items, search |
| Item properties | `developer-information/itemList.txt` | 29,300 items, build 727, raw cache params | Items (needs decoding) |
| NPC names/levels | `developer-information/npcList.txt` | 15,663 NPCs with combat level | Monsters, NPCs |
| NPC bonuses | `developer-information/npcListBonuses.txt` | 15,662 NPCs: 10 bonuses + 3 extra values | Monsters |
| Skill requirements | `developer-information/itemReqs.txt` | 5,320 entries (Java source, version 883) | Crafting, calculators (partial) |
| World map area labels | `developer-information/worldMap.txt` | raw area definitions | Map labels (needs decoding) |
| Quests | Java source only (`quest/**`, `QuestInformation`), 31 quests implemented | not data files | Quests (hand extraction) |

## What is missing

- **Map tiles/imagery.** Not in the repo. Needs the game cache, or a decision to draw a simpler map from spawns and area data.
- **Item stats (attack/defence bonuses), prices, high/low alchemy values, tradeability.** Not in the data files; `itemList.txt` holds raw params that must be decoded against cache param definitions.
- **Quest requirements, rewards, steps.** Only partly in Java source.
- **Skill recipes** (crafting, smithing, fletching and so on). `itemReqs.txt` covers some; the rest would come from a wiki.
- **Anything newer than February 2023.**

## Recommended mapping (pages)

1. Keep and re-feed: monsters, drop stats, shops, items (names, examine, weight), NPC pages.
2. Re-feed with limits: map (spawn markers, no tiles at first), combat stats.
3. Rebuild from other sources (RuneScape Wiki, 2012-era): quests, skills, calculators, crafting recipes.
4. Remove or hide until data exists: any page whose data cannot be sourced.

## Licence note

The Darkan world server is GPL-3.0. The app is for personal use and is not distributed. If it is ever published, review whether the bundled data and the app need to be GPL-3.0 as well.

## Open items

- Get the 2.0.x data: either allow gitlab.com for the session or upload a zip of the GitLab repository's `data/` folder.
- Decide how to get map tiles (cache render versus simplified map).
- Confirm whether the RuneScape Wiki (2012 era) may be used as the secondary source.

## Update – same day (GitLab access, cache)

- Policy approved: ADR-0008 accepted.
- The session reads GitLab only through a connector, not from the shell. Newest Darkan data is `darkanrs/world-server` tag `2.0.12` (default branch `dev`); the same `data/` folders exist (areas, items, map, music, npcs, partyroom). Files must be fetched one at a time through the connector.
- The game cache is `darkanrs/cache` (default branch `dev`): a standard RuneScape cache, `main_file_cache.dat2` is **876 MB in Git LFS** and cannot be read through the connector. Map tiles from the cache therefore need the cache file inside the sandbox (upload, or allow `gitlab.com` for the shell; the Free plan only allows package-manager domains).
