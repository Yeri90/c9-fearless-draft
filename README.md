# C9 FEARLESS // League of Legends Bo5 Fearless Draft & Macro Scouting War-Room

[![License: MIT](https://img.shields.io/badge/License-MIT-00AEEF.svg)](LICENSE)
[![Category 2](https://img.shields.io/badge/Cloud9_x_JetBrains-Category_2_LoL_Coaching-0284c7.svg)](https://cloud9.devpost.com/)
[![JetBrains Tooling](https://img.shields.io/badge/Built_With-PyCharm_%26_Junie_CLI-10b981.svg)](AI_SHOWCASE.md)

**Live Interactive War-Room (Zero Install):** **`https://yeri90.github.io/c9-fearless-draft/`**  
**JetBrains AI Workflow Case Study (`$1,000` Bonus Entry):** **[`AI_SHOWCASE.md`](AI_SHOWCASE.md)**

**C9 FEARLESS** is an integrated **League of Legends Best-of-5 Fearless Draft Simulator, Role-Pinch Winrate Engine, and Summoner's Rift Early-Objective Macro War-Room** built for **Cloud9 Kia** coaching staff (**Category 2**). It eliminates pre-match spreadsheet chaos and gives stage coaches real-time clarity when 30–40 champions are locked out in Games 4 and 5.

---

## Core Coaching Modules

1. **Full Bo3 / Bo5 Fearless Draft Simulator & Role-Pinch Radar:**
   - Tracks cumulative **Fearless Lockouts** across **Game 1 → Game 5** (up to 40 prior picks + 10 active bans = 50 unavailable champions) across the official **20-Step Tournament Pick/Ban Sequence**.
   - **Live Predicted Draft Winrate & Role Scarcity Detector:** Evaluates `AP/AD Damage Balance`, `Primary Engage`, `Frontline Durability`, `Early Lane Prio`, and `Late Scaling` while alerting coaches when an opponent role is pinched down to `2–3` remaining meta options.
2. **Automated 3:30 Jungle Pathing & Early-Objective Macro Map (Summoner's Rift):**
   - Streams official GRID `.jsonl.zst` LoL feeds to profile **Top vs. Bot River Scuttle habits**, **Voidgrub vs. Dragon priority**, **Top/Mid/Bot Turret Plate gold funneling**, **First Blood hotspots**, and **`player-!purchased-item` shop undo rollbacks**.
3. **Data-Backed "How to Win" Gameplans & 1-Click `.MD` Stage Walkout Binder:**
   - Generates deterministic opponent counter-strategies and Cloud9 Kia self-scouting adjustments ready to print or export between stage games.

---

## Strict GRID License Compliance (`0` Proprietary Bytes Bundled)

1. **Instant GitHub Pages Evaluation:** Visit **`https://yeri90.github.io/c9-fearless-draft/`** to simulate a Game 5 Silver Scrapes Fearless Draft on our 100% synthetic Bo5 scrim dataset (`docs/synthetic_bo5_pack.js`).
2. **0-Upload Browser RAM `.jsonl.zst` Drag & Drop:** Drop any real `lol/events_{seriesId}_grid.jsonl.zst` from your local `stl-hackathon-2026-grid-starter` clone directly onto the web page (`fzstd` client-side RAM decoding, zero server upload).
3. **Local Python `STL_DATA_DIR` CLI & Server (PyCharm Run Configs Included):**

```bash
pip install zstandard
python -m unittest discover -s tests -v
python backend/fearless_engine.py --series-id 3000374
python backend/fearless_engine.py --serve --port 8770
```

## License
Released under the [MIT License](LICENSE).
