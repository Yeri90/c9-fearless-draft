#!/usr/bin/env python3
"""
C9 FEARLESS — League of Legends Bo5 Fearless Draft Simulator,
Role-Pinch Winrate Engine & Summoner's Rift Early-Objective Macro Scout.

Built for Cloud9 x JetBrains: Sky's The Limit Hackathon 2026 (Category 2: LoL).
License Guard: Streams official GRID LoL feeds strictly from STL_DATA_DIR
(default: ../stl-hackathon-2026-grid-starter) with zero proprietary data bundled.
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import http.server
import json
import math
import os
import pathlib
import socketserver
import sys
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

try:
    from compression import zstd as _stdlib_zstd  # Python 3.14+
except ImportError:
    _stdlib_zstd = None

try:
    import zstandard as _ext_zstd  # Python <= 3.13
except ImportError:
    _ext_zstd = None


# Official 20-Step Tournament Draft Sequence (Blue vs Red)
TOURNAMENT_DRAFT_ORDER: List[Tuple[int, str, str]] = [
    # Ban Phase 1 (1..6)
    (1, "blue", "ban"), (2, "red", "ban"), (3, "blue", "ban"),
    (4, "red", "ban"),  (5, "blue", "ban"), (6, "red", "ban"),
    # Pick Phase 1 (7..12)
    (7, "blue", "pick"), (8, "red", "pick"), (9, "red", "pick"),
    (10, "blue", "pick"), (11, "blue", "pick"), (12, "red", "pick"),
    # Ban Phase 2 (13..16)
    (13, "red", "ban"), (14, "blue", "ban"), (15, "red", "ban"), (16, "blue", "ban"),
    # Pick Phase 2 (17..20)
    (17, "red", "pick"), (18, "blue", "pick"), (19, "blue", "pick"), (20, "red", "pick"),
]

# Competitive Meta Champion Knowledge Base (Role, Damage, Engage, Scaling, Early Prio, Counters)
CHAMPION_META_DB: Dict[str, Dict[str, Any]] = {
    # Top Lane
    "K'Sante":   {"role": "TOP", "dmg": "AD", "engage": 8, "frontline": 10, "scaling": 8, "prio": 6, "tags": ["tank", "warden"]},
    "Rumble":    {"role": "TOP", "dmg": "AP", "engage": 6, "frontline": 5,  "scaling": 7, "prio": 9, "tags": ["zone", "bully"]},
    "Renekton":  {"role": "TOP", "dmg": "AD", "engage": 7, "frontline": 7,  "scaling": 4, "prio": 9, "tags": ["dive", "bully"]},
    "Ambessa":   {"role": "TOP", "dmg": "AD", "engage": 8, "frontline": 7,  "scaling": 8, "prio": 7, "tags": ["dive", "skirmish"]},
    "Camille":   {"role": "TOP", "dmg": "AD", "engage": 9, "frontline": 6,  "scaling": 9, "prio": 6, "tags": ["lockdown", "side"]},
    "Jax":       {"role": "TOP", "dmg": "AD", "engage": 7, "frontline": 7,  "scaling": 9, "prio": 6, "tags": ["side", "counter"]},
    "Gnar":      {"role": "TOP", "dmg": "AD", "engage": 8, "frontline": 7,  "scaling": 7, "prio": 7, "tags": ["teamfight", "side"]},
    "Ornn":      {"role": "TOP", "dmg": "AP", "engage": 9, "frontline": 10, "scaling": 10,"prio": 5, "tags": ["tank", "engage"]},
    "Olaf":      {"role": "TOP", "dmg": "AD", "engage": 6, "frontline": 8,  "scaling": 6, "prio": 8, "tags": ["anti-cc", "brawl"]},
    "Aurora":    {"role": "TOP", "dmg": "AP", "engage": 7, "frontline": 4,  "scaling": 8, "prio": 8, "tags": ["flex", "zone"]},
    "Jayce":     {"role": "TOP", "dmg": "AD", "engage": 3, "frontline": 3,  "scaling": 7, "prio": 9, "tags": ["poke", "flex"]},
    # Jungle
    "Vi":        {"role": "JNG", "dmg": "AD", "engage": 10,"frontline": 7,  "scaling": 6, "prio": 7, "tags": ["lockdown", "dive"]},
    "Skarner":   {"role": "JNG", "dmg": "AP", "engage": 9, "frontline": 10, "scaling": 8, "prio": 7, "tags": ["tank", "pick"]},
    "Wukong":    {"role": "JNG", "dmg": "AD", "engage": 9, "frontline": 7,  "scaling": 7, "prio": 7, "tags": ["teamfight", "dive"]},
    "Lee Sin":   {"role": "JNG", "dmg": "AD", "engage": 8, "frontline": 6,  "scaling": 5, "prio": 9, "tags": ["tempo", "playmaker"]},
    "Xin Zhao":  {"role": "JNG", "dmg": "AD", "engage": 7, "frontline": 7,  "scaling": 5, "prio": 9, "tags": ["skirmish", "front"]},
    "Nocturne":  {"role": "JNG", "dmg": "AD", "engage": 9, "frontline": 6,  "scaling": 6, "prio": 7, "tags": ["global", "dive"]},
    "Sejuani":   {"role": "JNG", "dmg": "AP", "engage": 9, "frontline": 9,  "scaling": 7, "prio": 6, "tags": ["tank", "melee-syn"]},
    "Maokai":    {"role": "JNG", "dmg": "AP", "engage": 9, "frontline": 9,  "scaling": 8, "prio": 5, "tags": ["vision", "zone"]},
    "Pantheon":  {"role": "JNG", "dmg": "AD", "engage": 8, "frontline": 6,  "scaling": 5, "prio": 9, "tags": ["global", "early"]},
    "Naafiri":   {"role": "JNG", "dmg": "AD", "engage": 7, "frontline": 4,  "scaling": 7, "prio": 7, "tags": ["assassin", "dive"]},
    "Qiyana":    {"role": "JNG", "dmg": "AD", "engage": 8, "frontline": 4,  "scaling": 7, "prio": 7, "tags": ["objective", "burst"]},
    # Mid Lane
    "Ahri":      {"role": "MID", "dmg": "AP", "engage": 7, "frontline": 3,  "scaling": 7, "prio": 8, "tags": ["pick", "blind"]},
    "Azir":      {"role": "MID", "dmg": "AP", "engage": 8, "frontline": 4,  "scaling": 10,"prio": 7, "tags": ["dps", "playmaker"]},
    "Orianna":   {"role": "MID", "dmg": "AP", "engage": 7, "frontline": 3,  "scaling": 9, "prio": 8, "tags": ["wombo", "control"]},
    "Syndra":    {"role": "MID", "dmg": "AP", "engage": 6, "frontline": 2,  "scaling": 8, "prio": 9, "tags": ["burst", "lane"]},
    "Viktor":    {"role": "MID", "dmg": "AP", "engage": 4, "frontline": 3,  "scaling": 10,"prio": 7, "tags": ["zone", "hyper"]},
    "Sylas":     {"role": "MID", "dmg": "AP", "engage": 7, "frontline": 6,  "scaling": 8, "prio": 6, "tags": ["skirmish", "counter"]},
    "Yone":      {"role": "MID", "dmg": "AD", "engage": 8, "frontline": 5,  "scaling": 10,"prio": 6, "tags": ["side", "wombo"]},
    "Galio":     {"role": "MID", "dmg": "AP", "engage": 8, "frontline": 8,  "scaling": 7, "prio": 7, "tags": ["global", "anti-ap"]},
    "Ryze":      {"role": "MID", "dmg": "AP", "engage": 6, "frontline": 5,  "scaling": 9, "prio": 8, "tags": ["tempo", "side"]},
    "Lissandra": {"role": "MID", "dmg": "AP", "engage": 9, "frontline": 5,  "scaling": 7, "prio": 7, "tags": ["lockdown", "anti-dive"]},
    "Cassiopeia":{"role": "MID", "dmg": "AP", "engage": 5, "frontline": 4,  "scaling": 9, "prio": 8, "tags": ["anti-dash", "dps"]},
    # Bot / ADC
    "Ezreal":    {"role": "BOT", "dmg": "AD", "engage": 2, "frontline": 3,  "scaling": 8, "prio": 7, "tags": ["poke", "safe"]},
    "Kai'Sa":    {"role": "BOT", "dmg": "MIX","engage": 6, "frontline": 3,  "scaling": 9, "prio": 6, "tags": ["dive-syn", "hyper"]},
    "Jhin":      {"role": "BOT", "dmg": "AD", "engage": 6, "frontline": 2,  "scaling": 7, "prio": 8, "tags": ["utility", "pick"]},
    "Ashe":      {"role": "BOT", "dmg": "AD", "engage": 8, "frontline": 2,  "scaling": 7, "prio": 9, "tags": ["utility", "prio"]},
    "Varus":     {"role": "BOT", "dmg": "MIX","engage": 7, "frontline": 2,  "scaling": 7, "prio": 9, "tags": ["poke", "prio"]},
    "Lucian":    {"role": "BOT", "dmg": "AD", "engage": 3, "frontline": 3,  "scaling": 6, "prio": 9, "tags": ["bully", "tempo"]},
    "Caitlyn":   {"role": "BOT", "dmg": "AD", "engage": 3, "frontline": 2,  "scaling": 8, "prio": 10,"tags": ["siege", "plates"]},
    "Ziggs":     {"role": "BOT", "dmg": "AP", "engage": 3, "frontline": 2,  "scaling": 8, "prio": 9, "tags": ["ap-bot", "siege"]},
    "Sivir":     {"role": "BOT", "dmg": "AD", "engage": 6, "frontline": 2,  "scaling": 9, "prio": 7, "tags": ["waveclear", "rush"]},
    "Kalista":   {"role": "BOT", "dmg": "AD", "engage": 7, "frontline": 3,  "scaling": 5, "prio": 10,"tags": ["objective", "bully"]},
    "Yunara":    {"role": "BOT", "dmg": "AD", "engage": 4, "frontline": 3,  "scaling": 9, "prio": 7, "tags": ["hyper", "dps"]},
    # Support
    "Rakan":     {"role": "SUP", "dmg": "AP", "engage": 10,"frontline": 6,  "scaling": 8, "prio": 6, "tags": ["engage", "mobility"]},
    "Nautilus":  {"role": "SUP", "dmg": "AP", "engage": 10,"frontline": 8,  "scaling": 6, "prio": 7, "tags": ["hook", "lockdown"]},
    "Alistar":   {"role": "SUP", "dmg": "AP", "engage": 9, "frontline": 9,  "scaling": 7, "prio": 5, "tags": ["tank", "peel"]},
    "Rell":      {"role": "SUP", "dmg": "AP", "engage": 10,"frontline": 8,  "scaling": 7, "prio": 6, "tags": ["wombo", "engage"]},
    "Leona":     {"role": "SUP", "dmg": "AP", "engage": 10,"frontline": 9,  "scaling": 6, "prio": 6, "tags": ["lockdown", "tank"]},
    "Braum":     {"role": "SUP", "dmg": "AP", "engage": 5, "frontline": 9,  "scaling": 8, "prio": 5, "tags": ["warden", "counter-engage"]},
    "Lulu":      {"role": "SUP", "dmg": "AP", "engage": 2, "frontline": 2,  "scaling": 9, "prio": 7, "tags": ["enchanter", "hyper-syn"]},
    "Karma":     {"role": "SUP", "dmg": "AP", "engage": 4, "frontline": 2,  "scaling": 6, "prio": 10,"tags": ["lane-king", "poke"]},
    "Neeko":     {"role": "SUP", "dmg": "AP", "engage": 9, "frontline": 4,  "scaling": 7, "prio": 9, "tags": ["wombo", "flex"]},
    "Bard":      {"role": "SUP", "dmg": "AP", "engage": 8, "frontline": 5,  "scaling": 8, "prio": 7, "tags": ["roam", "tempo"]},
    "Seraphine": {"role": "SUP", "dmg": "AP", "engage": 7, "frontline": 2,  "scaling": 9, "prio": 7, "tags": ["deathball", "sustain"]},
}


def get_champion_profile(name: str) -> Dict[str, Any]:
    clean = (name or "Unknown").strip()
    if clean in CHAMPION_META_DB:
        return dict(CHAMPION_META_DB[clean], name=clean)
    return {
        "name": clean, "role": "FLEX", "dmg": "AD",
        "engage": 6, "frontline": 6, "scaling": 7, "prio": 7, "tags": ["meta"],
    }


def stream_jsonl_zst(path: pathlib.Path) -> Iterable[Dict[str, Any]]:
    if _stdlib_zstd is not None:
        with _stdlib_zstd.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)
    elif _ext_zstd is not None:
        with _ext_zstd.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)
    else:
        raise RuntimeError("Install `zstandard` (`pip install zstandard`) or run on Python 3.14+.")


# ---------------------------------------------------------------------------
# Fearless Draft Composition Evaluator & Counter-Recommendation Engine
# ---------------------------------------------------------------------------

def compute_fearless_locked_pool(prior_games_picks: List[List[str]]) -> Set[str]:
    """
    Official Fearless Draft Rule: Every champion picked by EITHER team in
    Games 1..(k-1) is permanently locked out for the remainder of the Bo3/Bo5.
    """
    locked: Set[str] = set()
    for gpicks in prior_games_picks:
        for ch in gpicks:
            if ch:
                locked.add(ch.strip())
    return locked


def evaluate_draft_state(
    c9_picks: List[str],
    opp_picks: List[str],
    current_bans: List[str],
    fearless_locked: Set[str],
) -> Dict[str, Any]:
    """
    Evaluates structural win-probability, damage balance, role-pinch opportunities,
    and recommends optimal next picks / bans for Cloud9 Kia under Fearless lockout.
    """
    unavailable = set(c9_picks) | set(opp_picks) | set(current_bans) | set(fearless_locked)

    def score_comp(picks: List[str]) -> Dict[str, Any]:
        profs = [get_champion_profile(p) for p in picks if p]
        if not profs:
            return {"engage": 0, "frontline": 0, "scaling": 0, "prio": 0, "ap_cnt": 0, "ad_cnt": 0, "filled_roles": [], "raw_power": 50.0}
        eng = sum(p["engage"] for p in profs)
        frt = sum(p["frontline"] for p in profs)
        scl = sum(p["scaling"] for p in profs)
        pri = sum(p["prio"] for p in profs)
        ap_c = sum(1 for p in profs if p["dmg"] in ("AP", "MIX"))
        ad_c = sum(1 for p in profs if p["dmg"] in ("AD", "MIX"))
        roles = {p["role"] for p in profs if p["role"] != "FLEX"}

        # Reward mixed damage (hard to itemize armor/MR against), reliable engage >= 16, frontline >= 15
        mix_bonus = 4.2 if (len(profs) >= 3 and ap_c >= 1 and ad_c >= 1) else (-3.5 if len(profs) >= 4 else 0.0)
        eng_bonus = 3.0 if eng >= 18 else (-2.5 if len(profs) >= 4 and eng < 12 else 0.0)
        frt_bonus = 2.5 if frt >= 16 else (-2.0 if len(profs) >= 4 and frt < 11 else 0.0)
        role_bonus = len(roles) * 0.9
        power = 50.0 + 0.32 * (eng + frt + scl + pri - 28 * len(profs)) + mix_bonus + eng_bonus + frt_bonus + role_bonus
        return {
            "engage": eng, "frontline": frt, "scaling": scl, "prio": pri,
            "ap_cnt": ap_c, "ad_cnt": ad_c, "filled_roles": sorted(roles), "raw_power": power,
        }

    c9_s = score_comp(c9_picks)
    opp_s = score_comp(opp_picks)
    diff = c9_s["raw_power"] - opp_s["raw_power"]
    c9_win_prob = round(100.0 / (1.0 + math.exp(-diff * 0.14)), 1)

    # Role-Pinch Detector: count remaining S/A-tier meta options per role after Fearless Lockout!
    role_remaining: Dict[str, List[str]] = {"TOP": [], "JNG": [], "MID": [], "BOT": [], "SUP": []}
    for cname, cprof in CHAMPION_META_DB.items():
        if cname not in unavailable and cprof["role"] in role_remaining:
            role_remaining[cprof["role"]].append(cname)

    pinched_roles = sorted(
        [(r, len(pool), pool) for r, pool in role_remaining.items()],
        key=lambda t: t[1],
    )

    # Recommend Top 4 C9 Picks for unfilled roles
    needed_roles = [r for r in ("TOP", "JNG", "MID", "BOT", "SUP") if r not in c9_s["filled_roles"]]
    need_ap = c9_s["ap_cnt"] == 0 and len(c9_picks) >= 2
    need_engage = c9_s["engage"] < 14 and len(c9_picks) >= 2
    need_front = c9_s["frontline"] < 13 and len(c9_picks) >= 2

    recs = []
    for cname, cprof in CHAMPION_META_DB.items():
        if cname in unavailable:
            continue
        if needed_roles and cprof["role"] not in needed_roles:
            continue
        fit = cprof["engage"] * (1.45 if need_engage else 0.9) + cprof["frontline"] * (1.4 if need_front else 0.85) + cprof["prio"] + cprof["scaling"]
        reasons = []
        if need_ap and cprof["dmg"] in ("AP", "MIX"):
            fit += 7.5
            reasons.append("balances AP threat")
        if need_engage and cprof["engage"] >= 8:
            reasons.append("adds primary engage")
        if need_front and cprof["frontline"] >= 8:
            reasons.append("anchors frontline")
        if cprof["prio"] >= 9:
            reasons.append("unlocks Voidgrub/Drake prio")
        if len(role_remaining.get(cprof["role"], [])) <= 4:
            fit += 4.5
            reasons.append(f"scarce {cprof['role']} pool ({len(role_remaining[cprof['role']])} left)")
        recs.append({
            "champion": cname,
            "role": cprof["role"],
            "dmg": cprof["dmg"],
            "fit_score": round(fit, 1),
            "rationale": ", ".join(reasons[:2]) or f"high-value {cprof['role']} flex",
        })
    recs.sort(key=lambda r: r["fit_score"], reverse=True)

    return {
        "c9_win_prob_pct": c9_win_prob,
        "fearless_locked_count": len(fearless_locked),
        "total_unavailable_count": len(unavailable),
        "c9_metrics": c9_s,
        "opp_metrics": opp_s,
        "role_scarcity": [{"role": r, "remaining_meta": cnt, "options": pool[:6]} for r, cnt, pool in pinched_roles],
        "recommended_c9_picks": recs[:5],
    }


# ---------------------------------------------------------------------------
# Streaming GRID LoL Series Analyzer (Fearless Draft + Early Macro Scouting)
# ---------------------------------------------------------------------------

def analyze_lol_series(
    feed_path: pathlib.Path,
    series_meta: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    sessions: List[List[Dict[str, Any]]] = []
    cur_sess: List[Dict[str, Any]] = []
    for env in stream_jsonl_zst(feed_path):
        evs = env.get("events", [])
        if any(e.get("type") == "grid-started-feed" for e in evs) and cur_sess:
            sessions.append(cur_sess)
            cur_sess = []
        cur_sess.append(env)
    if cur_sess:
        sessions.append(cur_sess)

    chosen = sessions[-1] if sessions else []
    for sess in reversed(sessions):
        valid_flag = True
        for env in reversed(sess):
            done = False
            for e in reversed(env.get("events", [])):
                if e.get("includesFullState") and e.get("seriesState"):
                    valid_flag = bool(e["seriesState"].get("valid", True))
                    done = True
                    break
            if done:
                break
        if valid_flag:
            chosen = sess
            break

    games_map: Dict[str, Dict[str, Any]] = {}
    player_team: Dict[str, Dict[str, str]] = {}
    team_names: Dict[str, str] = {}
    cur_gid: Optional[str] = None
    shop_undo_count = 0

    macro_events: List[Dict[str, Any]] = []
    plates_by_team_lane: Dict[Tuple[str, str], int] = collections.Counter()
    scuttles_by_team_side: Dict[Tuple[str, str], int] = collections.Counter()
    objectives_by_team: Dict[Tuple[str, str], int] = collections.Counter()
    first_blood_by_game: Set[str] = set()

    for env in chosen:
        for e in env.get("events", []):
            et = e.get("type", "")
            if et == "player-!purchased-item":
                shop_undo_count += 1
                continue

            if e.get("includesFullState") and e.get("seriesState"):
                ss = e["seriesState"]
                for g in ss.get("games", []):
                    gid = str(g.get("id") or "")
                    if not gid:
                        continue
                    mp = g.get("map") or {}
                    bounds = mp.get("bounds") or {"min": {"x": 0.0, "y": -300.0}, "max": {"x": 15000.0, "y": 14700.0}}
                    t_list = []
                    for tm in g.get("teams") or []:
                        tid = str(tm.get("id") or "")
                        tname = tm.get("name") or tid
                        team_names[tid] = tname
                        roster = []
                        for pl in tm.get("players") or []:
                            pid = str(pl.get("id") or "")
                            ch_name = ((pl.get("character") or {}).get("name") or "").strip()
                            pname = (pl.get("name") or pid).strip()
                            player_team[pid] = {"name": pname, "team_id": tid, "team_name": tname, "champion": ch_name}
                            roster.append({
                                "player_id": pid,
                                "player_name": pname,
                                "champion": ch_name,
                                "kills": int(pl.get("kills") or 0),
                                "deaths": int(pl.get("deaths") or 0),
                                "net_worth": int(pl.get("netWorth") or 0),
                            })
                        t_list.append({
                            "team_id": tid,
                            "team_name": tname,
                            "side": str(tm.get("side") or ""),
                            "won": bool(tm.get("won")),
                            "kills": int(tm.get("kills") or 0),
                            "net_worth": int(tm.get("netWorth") or 0),
                            "roster": roster,
                        })
                    draft_acts = []
                    for da in g.get("draftActions") or []:
                        drafter_id = str((da.get("drafter") or {}).get("id") or "")
                        draft_acts.append({
                            "seq": int(da.get("sequenceNumber") or (len(draft_acts) + 1)),
                            "type": str(da.get("type") or ""),
                            "team_id": drafter_id,
                            "team_name": team_names.get(drafter_id, drafter_id),
                            "champion": str(((da.get("draftable") or {}).get("name") or "")).strip(),
                        })
                    games_map[gid] = {
                        "game_id": gid,
                        "game_number": int(g.get("sequenceNumber") or (len(games_map) + 1)),
                        "duration_s": int((g.get("clock") or {}).get("currentSeconds") or 0),
                        "bounds": bounds,
                        "teams": t_list,
                        "draft_actions": draft_acts,
                    }
                    if not g.get("finished"):
                        cur_gid = gid

            if et == "series-started-game":
                cur_gid = str((e.get("target") or {}).get("id") or cur_gid or "")

            elif cur_gid and (
                et.startswith("player-completed-slay")
                or et.startswith("player-completed-destroyTurretPlate")
                or et in ("player-killed-player", "player-destroyed-tower")
            ):
                pid = str((e.get("actor") or {}).get("id") or "")
                pinfo = player_team.get(pid, {})
                tname = pinfo.get("team_name") or team_names.get(str(((e.get("actor") or {}).get("state") or {}).get("teamId") or ""), "Unknown")
                astate = (e.get("actor") or {}).get("state") or {}
                pos = ((astate.get("game") or {}).get("position")) or astate.get("position")

                gobj = games_map.get(cur_gid, {})
                b = gobj.get("bounds") or {"min": {"x": 0.0, "y": -300.0}, "max": {"x": 15000.0, "y": 14700.0}}
                sx = max(1.0, float(b["max"]["x"]) - float(b["min"]["x"]))
                sy = max(1.0, float(b["max"]["y"]) - float(b["min"]["y"]))
                nx = round((float(pos["x"]) - float(b["min"]["x"])) / sx, 4) if pos and pos.get("x") is not None else None
                ny = round((float(pos["y"]) - float(b["min"]["y"])) / sy, 4) if pos and pos.get("y") is not None else None

                if et == "player-completed-slayRiftScuttlerTop":
                    scuttles_by_team_side[(tname, "TOP_SCUTTLE")] += 1
                    macro_events.append({"game_id": cur_gid, "kind": "scuttle_top", "team": tname, "player": pinfo.get("name", pid), "nx": nx or 0.33, "ny": ny or 0.62})
                elif et == "player-completed-slayRiftScuttlerBot":
                    scuttles_by_team_side[(tname, "BOT_SCUTTLE")] += 1
                    macro_events.append({"game_id": cur_gid, "kind": "scuttle_bot", "team": tname, "player": pinfo.get("name", pid), "nx": nx or 0.66, "ny": ny or 0.36})
                elif "VoidGrub" in et:
                    objectives_by_team[(tname, "VOIDGRUBS")] += 1
                    macro_events.append({"game_id": cur_gid, "kind": "voidgrub", "team": tname, "player": pinfo.get("name", pid), "nx": nx or 0.32, "ny": ny or 0.67})
                elif et == "player-completed-slayDragon":
                    objectives_by_team[(tname, "DRAGONS")] += 1
                    macro_events.append({"game_id": cur_gid, "kind": "dragon", "team": tname, "player": pinfo.get("name", pid), "nx": nx or 0.67, "ny": ny or 0.32})
                elif "RiftHerald" in et:
                    objectives_by_team[(tname, "HERALD")] += 1
                    macro_events.append({"game_id": cur_gid, "kind": "herald", "team": tname, "player": pinfo.get("name", pid), "nx": nx or 0.32, "ny": ny or 0.67})
                elif "Baron" in et:
                    objectives_by_team[(tname, "BARON")] += 1
                    macro_events.append({"game_id": cur_gid, "kind": "baron", "team": tname, "player": pinfo.get("name", pid), "nx": nx or 0.32, "ny": ny or 0.67})
                elif et.startswith("player-completed-destroyTurretPlate"):
                    lane = "TOP" if "Top" in et else ("MID" if "Mid" in et else "BOT")
                    plates_by_team_lane[(tname, lane)] += 1
                elif et == "player-killed-player" and nx is not None and ny is not None:
                    is_fb = cur_gid not in first_blood_by_game
                    if is_fb:
                        first_blood_by_game.add(cur_gid)
                    macro_events.append({"game_id": cur_gid, "kind": "first_blood" if is_fb else "kill", "team": tname, "player": pinfo.get("name", pid), "nx": nx, "ny": ny})

    games_sorted = sorted(games_map.values(), key=lambda g: g["game_number"])

    # Compute cumulative Fearless Lockout progression across Games 1..K!
    cumulative_picks: List[str] = []
    fearless_violations = 0
    seen_picks: Set[str] = set()
    for g in games_sorted:
        g["fearless_locked_entering_game"] = sorted(seen_picks)
        game_picks = [da["champion"] for da in g["draft_actions"] if da["type"] == "pick" and da["champion"]]
        if not game_picks:
            for tm in g["teams"]:
                game_picks.extend(r["champion"] for r in tm["roster"] if r["champion"])
        for ch in game_picks:
            if ch in seen_picks:
                fearless_violations += 1
            seen_picks.add(ch)
            cumulative_picks.append(ch)
        g["picks_this_game"] = game_picks

    # Build Team Macro Profiles & "How to Win" Coach Cards
    all_teams = sorted({t["team_name"] for g in games_sorted for t in g["teams"] if t["team_name"]})
    macro_profiles = {}
    playbooks = []
    for tm in all_teams:
        top_sc = scuttles_by_team_side[(tm, "TOP_SCUTTLE")]
        bot_sc = scuttles_by_team_side[(tm, "BOT_SCUTTLE")]
        tot_sc = max(1, top_sc + bot_sc)
        top_pct = round(100.0 * top_sc / tot_sc, 1)
        grubs = objectives_by_team[(tm, "VOIDGRUBS")]
        drakes = objectives_by_team[(tm, "DRAGONS")]
        heralds = objectives_by_team[(tm, "HERALD")]
        barons = objectives_by_team[(tm, "BARON")]
        p_top = plates_by_team_lane[(tm, "TOP")]
        p_mid = plates_by_team_lane[(tm, "MID")]
        p_bot = plates_by_team_lane[(tm, "BOT")]

        bans_against_or_by = collections.Counter(
            da["champion"] for g in games_sorted for da in g["draft_actions"]
            if da["type"] == "ban" and da["team_name"] == tm and da["champion"]
        )
        macro_profiles[tm] = {
            "top_scuttle": top_sc,
            "bot_scuttle": bot_sc,
            "top_scuttle_pct": top_pct,
            "voidgrubs": grubs,
            "dragons": drakes,
            "heralds": heralds,
            "barons": barons,
            "plates": {"TOP": p_top, "MID": p_mid, "BOT": p_bot},
            "priority_bans": [b for b, _ in bans_against_or_by.most_common(5)],
        }

        is_c9 = "cloud9" in tm.lower()
        fav_crab = "Top River Scuttle" if top_sc >= bot_sc else "Bot River Scuttle"
        fav_pct = top_pct if top_sc >= bot_sc else round(100.0 - top_pct, 1)
        fav_plate_lane = max(("TOP", p_top), ("MID", p_mid), ("BOT", p_bot), key=lambda x: x[1])
        playbooks.append({
            "badge": "C9 KIA SELF-SCOUT" if is_c9 else "OPPONENT MACRO TELL",
            "team": tm,
            "title": f"{tm}: {fav_pct}% {fav_crab} Control & {fav_plate_lane[0]} Plate Funnel ({fav_plate_lane[1]} plates)",
            "evidence": (
                f"Across {len(games_sorted)} games: {top_sc} Top vs {bot_sc} Bot Scuttles | "
                f"{grubs} Voidgrubs, {drakes} Drakes, {heralds} Heralds, {barons} Barons | "
                f"Plates Top/Mid/Bot = {p_top}/{p_mid}/{p_bot}."
            ),
            "how_to_win": (
                f"C9 Macro Adjustment: Mask Level-3 pathing cadence so opponents cannot cross-map punish opposite plates; pair next Fearless game draft with high-prio Mid/Sup roam."
                if is_c9 else
                f"How to Win vs {tm}: Contest {fav_crab} @ 3:30 with early Mid push, trade or deny {fav_plate_lane[0]} turret plates pre-14:00, and pinch their remaining Game {len(games_sorted)+1} comfort pool ({len(seen_picks)} champions already Fearless-locked!)."
            ),
        })

    # Next-Game (e.g. Game 5 Decider!) Fearless Pool Pinch Forecast
    next_game_eval = evaluate_draft_state([], [], [], seen_picks)

    return {
        "series_id": str((series_meta or {}).get("series_id") or feed_path.stem.replace("events_", "").replace("_grid.jsonl", "")),
        "meta": series_meta or {},
        "summary": {
            "total_games": len(games_sorted),
            "unique_fearless_champions_picked": len(seen_picks),
            "is_strict_fearless_series": (fearless_violations == 0 and len(games_sorted) >= 2),
            "shop_undos_rolled_back": shop_undo_count,
            "total_macro_landmarks": len(macro_events),
        },
        "games": games_sorted,
        "fearless_locked_after_series": sorted(seen_picks),
        "next_game_fearless_forecast": next_game_eval,
        "team_macro_profiles": macro_profiles,
        "macro_events": macro_events,
        "coach_playbooks": playbooks,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="C9 FEARLESS — LoL Fearless Draft & Macro Scouting Engine")
    parser.add_argument(
        "--data-dir",
        default=os.environ.get("STL_DATA_DIR", "../stl-hackathon-2026-grid-starter"),
        help="External stl-hackathon-2026-grid-starter directory",
    )
    parser.add_argument("--series-id", help="Analyze a specific LoL GRID series ID")
    parser.add_argument("--serve", action="store_true", help="Run local web war-room + STL_DATA_DIR API on --port")
    parser.add_argument("--port", type=int, default=8770)
    args = parser.parse_args(argv)

    repo_root = pathlib.Path(__file__).resolve().parent.parent
    data_dir = pathlib.Path(args.data_dir).expanduser()
    if not data_dir.is_absolute():
        data_dir = (repo_root / data_dir).resolve()

    if args.series_id:
        feed = data_dir / "lol" / f"events_{args.series_id}_grid.jsonl.zst"
        if not feed.exists():
            print(f"[ERROR] Feed not found: {feed}", file=sys.stderr)
            return 1
        rep = analyze_lol_series(feed, {"series_id": args.series_id})
        print(json.dumps(rep["summary"], indent=2))
        print("Role scarcity entering next Fearless game:", rep["next_game_fearless_forecast"]["role_scarcity"])
        for pb in rep["coach_playbooks"]:
            print(f"  - [{pb['badge']}] {pb['title']}\n    -> {pb['how_to_win']}")
        return 0

    if args.serve:
        docs_dir = repo_root / "docs"

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **kw):
                super().__init__(*a, directory=str(docs_dir), **kw)

            def do_GET(self):
                if self.path.startswith("/api/series/"):
                    sid = self.path.split("/api/series/")[1].split("?")[0].strip("/")
                    feed = data_dir / "lol" / f"events_{sid}_grid.jsonl.zst"
                    body = json.dumps(analyze_lol_series(feed, {"series_id": sid}) if feed.exists() else {"error": "not fetched"}).encode("utf-8")
                    self.send_response(200 if feed.exists() else 404)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(body)
                    return
                return super().do_GET()

        socketserver.TCPServer.allow_reuse_address = True
        with socketserver.TCPServer(("127.0.0.1", args.port), Handler) as httpd:
            print(f"C9 FEARLESS War-Room live at http://127.0.0.1:{args.port}")
            httpd.serve_forever()

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
