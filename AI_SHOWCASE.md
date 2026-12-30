# AI-Powered Workflow Story: Engineering C9 FEARLESS for Bo5 Fearless Drafts with JetBrains PyCharm & Junie CLI

> **Bonus Prize Submission — Best AI-Powered Workflow Story**  
> **Hackathon:** Cloud9 x JetBrains: *Sky's The Limit 2026* (Category 2: League of Legends Macro Scouting & Fearless Draft)  
> **JetBrains Tooling Stack:** **JetBrains PyCharm (`2025.2.6.1`)** + **JetBrains Junie CLI (`26.12.2 / build 4327.12`)** + **`.junie/guidelines.md` & `.idea/runConfigurations`**

---

## 1. The Coaching Problem: Game-4 & Game-5 "Fearless Draft" Cognitive Overload

Under modern competitive League of Legends **Fearless Draft** rules, every champion picked by either team in Games $1 \dots k-1$ is permanently locked out for the rest of a Best-of-5 series. By **Game 5**, **40 unique champions** are already removed before the 10 standard Game-5 bans even begin (`50` total champions unavailable!). Spreadsheets break down completely on stage under a 30-second draft clock, while coaches simultaneously need early-game macro context (*3:30 Top vs. Bot River Scuttle habits, Voidgrub vs. Dragon priority, and pre-14:00 turret-plate gold funneling*).

---

## 2. How JetBrains Junie CLI (`4327.12`) & PyCharm Accelerated Our Build

We codified three non-negotiable domain invariants inside [`.junie/guidelines.md`](.junie/guidelines.md) and verified every module through PyCharm run configurations ([`.idea/runConfigurations/`](.idea/runConfigurations/)) and [`tests/test_fearless_engine.py`](tests/test_fearless_engine.py):

### Breakthrough #1: Strict 20-Step Tournament State Machine + Cumulative Fearless Pool Pinching
- **How JetBrains Tooling Solved It:** Using `.junie/guidelines.md` to enforce the exact pro tournament sequence (`6 Phase-1 Bans → 6 Phase-1 Picks → 4 Phase-2 Bans → 4 Phase-2 Picks`) and cumulative set subtraction across Games 1–5, we built `evaluate_draft_state` in [`backend/fearless_engine.py`](backend/fearless_engine.py) and mirrored it in [`docs/app.js`](docs/app.js).
- **Real LCS Verification (`Series 3000374` — *Team Liquid Alienware vs. Cloud9 Kia*):** Streaming the 4-game LCS Split 3 series from external `STL_DATA_DIR`, our test suite verified **40/40 unique champions (`0` repeat picks)**, rolled back **30 undone shop purchases (`player-!purchased-item`)**, and automatically surfaced a **Game 5 Bot-Lane Role Pinch** where only `2` S/A-tier meta ADCs (`Kai'Sa`, `Kalista`) remained unlocked!

### Breakthrough #2: Extracting 3:30 Jungle Pathing Direction Without Replay Files
- GRID LoL series feeds don't label "Bot-to-Top Jungle Clear" explicitly—they stream discrete NPC completion events (`player-completed-slayRiftScuttlerTop` vs. `slayRiftScuttlerBot`, `slayVoidGrub`, `slayDragon`, and `destroyTurretPlateTop1..Bot5`).
- Guided by PyCharm's rapid test-runner loop (`1.24s` for all 4 unit + live LCS integration tests), we joined NPC completions with normalized Summoner's Rift bounds (`x:[0, 15000], y:[-300, 14700]`) to expose actionable coaching tells—such as **FlyQuest taking 85.7% Bot Scuttles** (`2964606`) vs. **Team Liquid taking 68.0% Top Scuttles & funneling 25 Mid Plates** (`3000374`).

### Breakthrough #3: Zero-Redistribution License Compliance (`0` Proprietary Bytes in Git)
- Enforced by `.junie/guidelines.md` and `.gitignore`, `c9-fearless-draft` commits **0 bytes** of proprietary `.zst`/`.jsonl` feeds while enabling instant GitHub Pages evaluation via synthetic Bo5 data (`docs/synthetic_bo5_pack.js`) plus **0-upload browser RAM `.jsonl.zst` drag-and-drop (`fzstd`)**.
