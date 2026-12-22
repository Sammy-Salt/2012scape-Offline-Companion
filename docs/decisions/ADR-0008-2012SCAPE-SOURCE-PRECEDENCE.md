# ADR-0008: Source precedence for the 2012Scape companion

- Status: **proposed** (awaiting owner approval; `AGENTS.md` and ADR-0001 still describe the 2009Scape policy until this is accepted)
- Date: 2026-12-22

## Context

This repository was copied from Gielinor Wayfinder (2009Scape). Its data layer and its source policy (2009Scape, then OSRS Wiki, then unknown) do not apply to 2012Scape. See `docs/data/DARKAN_DATA_AUDIT_2026-12-22.md`.

## Decision (proposed)

1. **Darkan world-server data (build 727)** is the primary source: drops, shops, spawns, combat definitions, item names and examine text.
2. **RuneScape Wiki, 2012-era pages** are secondary, only for what Darkan lacks (quests, recipes, item stats, prices). OSRS Wiki content is not used because OSRS differs from 2012 RuneScape.
3. Anything unresolved is shown as **unknown**. No invented values.
4. Displayed values keep a visible source marker so the two sources stay distinguishable.
5. 2009Scape data is removed page by page as each page is re-fed; no page mixes the two games.

## Consequences

- ADR-0001, `AGENTS.md`, `CLAUDE.md`, the data contracts and the tests that mention 2009Scape need rewriting as pages migrate.
- Each migrated data set needs its own import script in `data-pipeline/` and a PASS record.
