# C9 FEARLESS — JetBrains Junie Agent Guidelines

## Project Mission
**C9 FEARLESS** is a League of Legends **Bo5 Fearless Draft Simulator, Role-Pinch Winrate Engine & Summoner's Rift Early-Objective Macro War-Room** built for **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026 (Category 2: League of Legends)**.

## Non-Negotiable License & Telemetry Rules
1. **Zero Proprietary GRID Data Redistribution (`STL_DATA_DIR`):**
   - Never stage, commit, or bundle any `.zst`, `.jsonl`, `.parquet`, `.sqlite`, `.duckdb`, or `meta/*.csv` / `series.csv` file from `stl-hackathon-2026-grid-starter`.
   - Load local League of Legends series strictly from `STL_DATA_DIR` (default `../stl-hackathon-2026-grid-starter`) or via client-side RAM Zstandard decompression (`fzstd`) drag-and-drop in `docs/app.js`.
   - Ship a 100% synthetic Bo5 scrim simulation dataset (`docs/synthetic_bo5_pack.js`) for zero-install GitHub Pages evaluation.
2. **Official Tournament Fearless Draft Invariants:**
   - Enforce the 20-action tournament draft order:
     - Ban Phase 1 (`6`): `B1, R1, B2, R2, B3, R3`
     - Pick Phase 1 (`6`): `B1, R1, R2, B2, B3, R3`
     - Ban Phase 2 (`4`): `R4, B4, R5, B5`
     - Pick Phase 2 (`4`): `R4, B4, B5, R5`
   - Across a Fearless Bo3/Bo5 series, **every champion picked by either team in Games $1 \dots k-1$ is permanently locked out ("Fearless Locked") in Games $k \dots 5$** (up to 40 champions fearless-locked by Game 5!).
3. **GRID LoL Feed Integrity:**
   - Respect `seriesState.valid` session filtering, multi-session `grid-started-feed` resets, and `player-!purchased-item` shop undo rollbacks.
   - Reconstruct 3:30 Jungle Pathing direction from `slayRiftScuttlerTop` vs `slayRiftScuttlerBot`, early objective priority (`slayVoidGrub`, `slayDragon`, `slayRiftHerald`, `slayBaron`), and lane turret-plate distribution (`destroyTurretPlateTop/Mid/Bot`).
