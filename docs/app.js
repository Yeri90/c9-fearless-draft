/**
 * C9 FEARLESS — Interactive Bo5 Fearless Draft Simulator, Winrate Engine,
 * Summoner's Rift Macro Map & Zero-Upload `.jsonl.zst` RAM Decoder (`fzstd`).
 */
(function () {
  const DB = window.CHAMPION_META_DB;
  const ORDER = window.FEARLESS_DRAFT_ORDER;

  const state = {
    series: window.SYNTHETIC_LOL_BO5,
    activeGameNum: 5, // Default to Game 5 Decider (40 champions Fearless-locked!) for instant wow-factor!
    c9Side: "blue",
    roleFilter: "ALL",
    draftActions: [], // [{seq, side, type, champion}]
  };

  function getChamp(name) {
    return DB[name] || { role: "FLEX", dmg: "AD", engage: 6, frontline: 6, scaling: 7, prio: 7 };
  }

  function getFearlessLockedSet(upToGameNum) {
    const locked = new Set();
    (state.series.completed_games || []).forEach((g) => {
      if (g.game_number < upToGameNum) {
        (g.c9_picks || []).forEach((c) => locked.add(c));
        (g.opp_picks || []).forEach((c) => locked.add(c));
      }
    });
    return locked;
  }

  function loadPrepopulatedOrFreshGame(gNum) {
    state.activeGameNum = gNum;
    const existing = (state.series.completed_games || []).find((g) => g.game_number === gNum);
    state.draftActions = [];
    if (existing) {
      state.c9Side = existing.c9_side || "blue";
      const oppSide = state.c9Side === "blue" ? "red" : "blue";
      const bPicks = (state.c9Side === "blue" ? existing.c9_picks : existing.opp_picks).slice();
      const rPicks = (state.c9Side === "red" ? existing.c9_picks : existing.opp_picks).slice();
      const bans = (existing.bans || []).slice();
      let bi = 0, piB = 0, piR = 0;
      ORDER.forEach(([seq, side, type]) => {
        if (type === "ban") {
          state.draftActions.push({ seq, side, type, champion: bans[bi++] || "" });
        } else if (side === "blue") {
          state.draftActions.push({ seq, side, type, champion: bPicks[piB++] || "" });
        } else {
          state.draftActions.push({ seq, side, type, champion: rPicks[piR++] || "" });
        }
      });
    } else {
      // Game 5 Live Interactive Decider: pre-seed first 4 bans so coach can immediately draft!
      state.c9Side = "blue";
      ["Azir", "Kalista", "Yone", "Sylas"].forEach((ch, idx) => {
        const [seq, side, type] = ORDER[idx];
        if (!getFearlessLockedSet(gNum).has(ch)) {
          state.draftActions.push({ seq, side, type, champion: ch });
        }
      });
    }
    renderAll();
  }

  function evaluateCurrentDraft() {
    const locked = getFearlessLockedSet(state.activeGameNum);
    const c9Picks = [];
    const oppPicks = [];
    const bans = [];

    state.draftActions.forEach((da) => {
      if (!da.champion) return;
      if (da.type === "ban") bans.push(da.champion);
      else if (da.side === state.c9Side) c9Picks.push(da.champion);
      else oppPicks.push(da.champion);
    });

    const unavailable = new Set([...locked, ...c9Picks, ...oppPicks, ...bans]);

    const scoreTeam = (picks) => {
      if (!picks.length) return { engage: 0, frontline: 0, scaling: 0, prio: 0, ap: 0, ad: 0, roles: [], power: 50 };
      let eng = 0, frt = 0, scl = 0, pri = 0, ap = 0, ad = 0;
      const roles = new Set();
      picks.forEach((c) => {
        const p = getChamp(c);
        eng += p.engage; frt += p.frontline; scl += p.scaling; pri += p.prio;
        if (p.dmg === "AP" || p.dmg === "MIX") ap++;
        if (p.dmg === "AD" || p.dmg === "MIX") ad++;
        if (p.role !== "FLEX") roles.add(p.role);
      });
      const mixB = picks.length >= 3 && ap >= 1 && ad >= 1 ? 4.2 : (picks.length >= 4 ? -3.5 : 0);
      const engB = eng >= 18 ? 3.0 : (picks.length >= 4 && eng < 12 ? -2.5 : 0);
      const frtB = frt >= 16 ? 2.5 : (picks.length >= 4 && frt < 11 ? -2.0 : 0);
      const power = 50 + 0.32 * (eng + frt + scl + pri - 28 * picks.length) + mixB + engB + frtB + roles.size * 0.9;
      return { engage: eng, frontline: frt, scaling: scl, prio: pri, ap, ad, roles: Array.from(roles), power };
    };

    const c9S = scoreTeam(c9Picks);
    const oppS = scoreTeam(oppPicks);
    const winProb = Number((100 / (1 + Math.exp(-(c9S.power - oppS.power) * 0.14))).toFixed(1));

    const roleRem = { TOP: [], JNG: [], MID: [], BOT: [], SUP: [] };
    Object.keys(DB).forEach((cn) => {
      if (!unavailable.has(cn) && roleRem[DB[cn].role]) roleRem[DB[cn].role].push(cn);
    });

    const nextStep = ORDER[state.draftActions.length] || null;
    const targetSide = nextStep ? nextStep[1] : state.c9Side;
    const isBanTurn = nextStep && nextStep[2] === "ban";
    const activeRolesFilled = targetSide === state.c9Side ? c9S.roles : oppS.roles;
    const neededRoles = isBanTurn
      ? ["TOP", "JNG", "MID", "BOT", "SUP"].filter((r) => !(targetSide === state.c9Side ? oppS.roles : c9S.roles).includes(r))
      : ["TOP", "JNG", "MID", "BOT", "SUP"].filter((r) => !activeRolesFilled.includes(r));

    const recs = [];
    Object.keys(DB).forEach((cn) => {
      if (unavailable.has(cn)) return;
      const p = DB[cn];
      if (neededRoles.length && !neededRoles.includes(p.role)) return;
      const scarcityBonus = roleRem[p.role].length <= 3 ? 6.5 : 0;
      const needAp = !isBanTurn && c9S.ap === 0 && c9Picks.length >= 2 && (p.dmg === "AP" || p.dmg === "MIX") ? 7.0 : 0;
      const fit = p.engage * 1.2 + p.frontline * 1.1 + p.prio * 1.15 + p.scaling + scarcityBonus + needAp;
      const why = [];
      if (scarcityBonus > 0) why.push(`Pinches ${p.role} (${roleRem[p.role].length} left)`);
      if (needAp > 0) why.push("Fixes AP balance");
      if (p.engage >= 9) why.push("S-tier Engage");
      if (p.prio >= 9) why.push("Early Grub/Drake Prio");
      recs.push({ name: cn, role: p.role, dmg: p.dmg, fit: fit.toFixed(1), why: why.slice(0, 2).join(" · ") || `${p.role} Meta Flex` });
    });
    recs.sort((a, b) => Number(b.fit) - Number(a.fit));

    return { locked, unavailable, c9Picks, oppPicks, bans, c9S, oppS, winProb, roleRem, nextStep, recs: recs.slice(0, 5) };
  }

  function selectChampionForNextStep(champName) {
    const ev = evaluateCurrentDraft();
    if (!ev.nextStep || ev.unavailable.has(champName)) return;
    const [seq, side, type] = ev.nextStep;
    state.draftActions.push({ seq, side, type, champion: champName });
    renderAll();
  }

  function drawSummonersRiftCanvas() {
    const canvas = document.getElementById("riftCanvas");
    if (!canvas) return;
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const W = Math.max(360, Math.floor(rect.width));
    const H = Math.max(320, Math.floor(rect.height));
    if (canvas.width !== W * dpr || canvas.height !== H * dpr) {
      canvas.width = W * dpr;
      canvas.height = H * dpr;
    }
    const ctx = canvas.getContext("2d");
    ctx.save();
    ctx.scale(dpr, dpr);

    ctx.fillStyle = "#06111f";
    ctx.fillRect(0, 0, W, H);

    const pad = 28;
    const toPx = (nx, ny) => ({
      x: pad + Math.max(0, Math.min(1, nx)) * (W - 2 * pad),
      y: H - pad - Math.max(0, Math.min(1, ny)) * (H - 2 * pad),
    });

    // Summoner's Rift Top / Mid / Bot Lanes + River Schematic
    const bl = toPx(0.06, 0.06), tl = toPx(0.06, 0.94), tr = toPx(0.94, 0.94), br = toPx(0.94, 0.06);
    ctx.strokeStyle = "rgba(148, 163, 184, 0.22)";
    ctx.lineWidth = 10;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(bl.x, bl.y); ctx.lineTo(tl.x, tl.y); ctx.lineTo(tr.x, tr.y); // Top Lane
    ctx.moveTo(bl.x, bl.y); ctx.lineTo(br.x, br.y); ctx.lineTo(tr.x, tr.y); // Bot Lane
    ctx.moveTo(bl.x, bl.y); ctx.lineTo(tr.x, tr.y); // Mid Lane
    ctx.stroke();

    // River diagonal
    const r1 = toPx(0.16, 0.84), r2 = toPx(0.84, 0.16);
    ctx.strokeStyle = "rgba(0, 174, 239, 0.18)";
    ctx.lineWidth = 16;
    ctx.beginPath(); ctx.moveTo(r1.x, r1.y); ctx.lineTo(r2.x, r2.y); ctx.stroke();

    // Bases
    ctx.fillStyle = "#0ea5e9";
    ctx.beginPath(); ctx.arc(bl.x, bl.y, 11, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#f43f5e";
    ctx.beginPath(); ctx.arc(tr.x, tr.y, 11, 0, Math.PI * 2); ctx.fill();

    // Plot Macro Landmarks (Scuttles, Voidgrubs, Dragons, First Bloods, Barons)
    const ICON_STYLE = {
      scuttle_top: { col: "#10b981", r: 7, tag: "TOP CRAB" },
      scuttle_bot: { col: "#10b981", r: 7, tag: "BOT CRAB" },
      voidgrub:    { col: "#a855f7", r: 9, tag: "VOIDGRUBS" },
      dragon:      { col: "#f59e0b", r: 9, tag: "DRAGON" },
      herald:      { col: "#c084fc", r: 8, tag: "HERALD" },
      baron:       { col: "#e879f9", r: 10, tag: "BARON" },
      first_blood: { col: "#f43f5e", r: 7, tag: "FIRST BLOOD" },
      kill:        { col: "#38bdf8", r: 4, tag: "" },
    };

    (state.series.macro_events || []).slice(0, 90).forEach((ev) => {
      const p = toPx(ev.nx, ev.ny);
      const st = ICON_STYLE[ev.kind] || ICON_STYLE.kill;
      const isC9 = String(ev.team || "").toLowerCase().includes("cloud9");
      ctx.fillStyle = st.col;
      ctx.beginPath(); ctx.arc(p.x, p.y, st.r, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = isC9 ? "#00aeef" : "#fda4af";
      ctx.lineWidth = 1.6;
      ctx.stroke();
      if (st.tag && ev.kind !== "kill") {
        ctx.fillStyle = "#e2e8f0";
        ctx.font = "700 9.5px 'JetBrains Mono', monospace";
        ctx.fillText(st.tag, p.x + st.r + 4, p.y + 3);
      }
    });

    ctx.restore();
  }

  // Client-Side `.jsonl.zst` LoL GRID Parser (Zero Server Upload!)
  async function parseLocalLoLZst(file) {
    const buf = new Uint8Array(await file.arrayBuffer());
    let rawBytes = buf;
    if (file.name.endsWith(".zst") || (buf[0] === 0x28 && buf[1] === 0xb5)) {
      if (!window.fzstd) throw new Error("fzstd decoder unavailable offline.");
      rawBytes = window.fzstd.decompress(buf);
    }
    const lines = new TextDecoder("utf-8").decode(rawBytes).split(/\r?\n/).filter((l) => l.trim());
    const gamesMap = new Map();
    const teamNames = new Map();
    const playerMap = new Map();
    const macroEvents = [];
    const scuttles = {};
    const plates = {};
    const objs = {};
    let curGid = null;
    const fbSeen = new Set();

    for (const ln of lines) {
      const env = JSON.parse(ln);
      for (const e of env.events || []) {
        const et = e.type || "";
        if (e.includesFullState && e.seriesState) {
          for (const g of e.seriesState.games || []) {
            const gid = String(g.id);
            const tms = [];
            for (const tm of g.teams || []) {
              const tid = String(tm.id);
              teamNames.set(tid, tm.name || tid);
              const picks = [];
              for (const pl of tm.players || []) {
                const ch = ((pl.character || {}).name || "").trim();
                if (ch) picks.push(ch);
                playerMap.set(String(pl.id), { name: pl.name || "", team: tm.name || tid });
              }
              tms.push({ team_id: tid, team_name: tm.name || tid, side: tm.side || "blue", won: Boolean(tm.won), picks });
            }
            const bans = (g.draftActions || []).filter((d) => d.type === "ban").map((d) => ((d.draftable || {}).name || "").trim());
            gamesMap.set(gid, {
              game_id: gid,
              game_number: Number(g.sequenceNumber || gamesMap.size + 1),
              bounds: (g.map || {}).bounds || { min: { x: 0, y: -300 }, max: { x: 15000, y: 14700 } },
              teams: tms,
              bans,
            });
            if (!g.finished) curGid = gid;
          }
        }
        if (et === "series-started-game") curGid = String((e.target || {}).id || curGid || "");
        else if (curGid && (et.startsWith("player-completed-slay") || et.startsWith("player-completed-destroyTurretPlate") || et === "player-killed-player")) {
          const pid = String((e.actor || {}).id || "");
          const tm = (playerMap.get(pid) || {}).team || "Team";
          const pos = (((e.actor || {}).state || {}).game || {}).position || ((e.actor || {}).state || {}).position;
          const b = (gamesMap.get(curGid) || {}).bounds || { min: { x: 0, y: -300 }, max: { x: 15000, y: 14700 } };
          const nx = pos && pos.x != null ? (pos.x - b.min.x) / (b.max.x - b.min.x) : null;
          const ny = pos && pos.y != null ? (pos.y - b.min.y) / (b.max.y - b.min.y) : null;

          scuttles[tm] = scuttles[tm] || { top: 0, bot: 0 };
          plates[tm] = plates[tm] || { TOP: 0, MID: 0, BOT: 0 };
          objs[tm] = objs[tm] || { grubs: 0, drakes: 0, barons: 0 };

          if (et.includes("ScuttlerTop")) { scuttles[tm].top++; macroEvents.push({ kind: "scuttle_top", team: tm, nx: nx || 0.33, ny: ny || 0.63 }); }
          else if (et.includes("ScuttlerBot")) { scuttles[tm].bot++; macroEvents.push({ kind: "scuttle_bot", team: tm, nx: nx || 0.67, ny: ny || 0.36 }); }
          else if (et.includes("VoidGrub")) { objs[tm].grubs++; macroEvents.push({ kind: "voidgrub", team: tm, nx: nx || 0.32, ny: ny || 0.68 }); }
          else if (et === "player-completed-slayDragon") { objs[tm].drakes++; macroEvents.push({ kind: "dragon", team: tm, nx: nx || 0.68, ny: ny || 0.32 }); }
          else if (et.includes("Baron")) { objs[tm].barons++; macroEvents.push({ kind: "baron", team: tm, nx: nx || 0.32, ny: ny || 0.68 }); }
          else if (et.includes("TurretPlate")) {
            const ln2 = et.includes("Top") ? "TOP" : et.includes("Mid") ? "MID" : "BOT";
            plates[tm][ln2]++;
          } else if (et === "player-killed-player" && nx != null) {
            const fb = !fbSeen.has(curGid);
            fbSeen.add(curGid);
            macroEvents.push({ kind: fb ? "first_blood" : "kill", team: tm, nx, ny });
          }
        }
      }
    }

    const gamesArr = Array.from(gamesMap.values()).sort((a, b) => a.game_number - b.game_number);
    const tList = Array.from(teamNames.values());
    const c9Name = tList.find((n) => n.toLowerCase().includes("cloud9")) || tList[0] || "Blue Team";
    const oppName = tList.find((n) => n !== c9Name) || tList[1] || "Red Team";

    const completed_games = gamesArr.map((g) => {
      const c9T = g.teams.find((t) => t.team_name === c9Name) || g.teams[0];
      const opT = g.teams.find((t) => t !== c9T) || g.teams[1];
      return {
        game_number: g.game_number,
        winner: c9T.won ? c9Name : oppName,
        c9_side: c9T.side || "blue",
        c9_picks: c9T.picks,
        opp_picks: opT ? opT.picks : [],
        bans: g.bans,
      };
    });

    const team_macro_profiles = {};
    const coach_playbooks = [];
    [c9Name, oppName].forEach((tm) => {
      const sc = scuttles[tm] || { top: 0, bot: 0 };
      const pl = plates[tm] || { TOP: 0, MID: 0, BOT: 0 };
      const ob = objs[tm] || { grubs: 0, drakes: 0, barons: 0 };
      const tot = Math.max(1, sc.top + sc.bot);
      const topPct = Number(((100 * sc.top) / tot).toFixed(1));
      team_macro_profiles[tm] = {
        top_scuttle: sc.top, bot_scuttle: sc.bot, top_scuttle_pct: topPct,
        voidgrubs: ob.grubs, dragons: ob.drakes, barons: ob.barons, plates: pl,
      };
      const isC9 = tm.toLowerCase().includes("cloud9");
      const favLane = Object.entries(pl).sort((a, b) => b[1] - a[1])[0];
      coach_playbooks.push({
        badge: isC9 ? "C9 KIA LIVE GRID SELF-SCOUT" : "OPPONENT LIVE GRID MACRO TELL",
        team: tm,
        title: `${tm}: ${topPct >= 50 ? topPct + "% Top" : (100 - topPct).toFixed(1) + "% Bot"} Scuttle & ${favLane[0]} Plate Funnel (${favLane[1]}x)`,
        evidence: `Parsed ${gamesArr.length} real GRID games: Top/Bot Scuttles ${sc.top}/${sc.bot} · Voidgrubs ${ob.grubs} · Drakes ${ob.drakes} · Plates T/M/B ${pl.TOP}/${pl.MID}/${pl.BOT}.`,
        how_to_win: isC9
          ? `Vary Level-3 jungle arrival timing entering Game ${gamesArr.length + 1} so opponents cannot cross-map dive opposite lane plates.`
          : `Contest ${topPct >= 50 ? "Top" : "Bot"} Scuttle @ 3:30, deny ${favLane[0]} plates pre-14m, and exploit the ${gamesArr.length * 10}-champion Fearless lockout!`,
      });
    });

    state.series = {
      series_id: file.name.replace(/^events_/, "").replace(/_grid.*$/, ""),
      is_synthetic: false,
      meta: { teams: `${c9Name} vs ${oppName}`, event: "Live Local GRID LoL .jsonl.zst Stream" },
      c9_team: c9Name,
      opp_team: oppName,
      completed_games,
      team_macro_profiles,
      macro_events: macroEvents,
      coach_playbooks,
    };
    loadPrepopulatedOrFreshGame(Math.min(5, completed_games.length + 1));
  }

  function renderAll() {
    const ev = evaluateCurrentDraft();
    const s = state.series;

    document.getElementById("sourcePill").textContent = s.is_synthetic
      ? `SIMULATION MODE · ${s.meta.teams} (0 Proprietary Bytes)`
      : `LIVE GRID TELEMETRY · ${s.meta.teams} (Local RAM)`;

    // Game 1..5 Fearless Tabs
    const gTabs = document.getElementById("gameTabs");
    gTabs.innerHTML = "";
    for (let g = 1; g <= 5; g++) {
      const btn = document.createElement("button");
      const done = (s.completed_games || []).find((x) => x.game_number === g);
      btn.className = g === state.activeGameNum ? "g-tab active" : "g-tab";
      btn.textContent = done ? `G${g} (${done.winner.includes("Cloud9") ? "C9 W" : "OPP W"})` : `GAME ${g} DECIDER (LIVE)`;
      btn.onclick = () => loadPrepopulatedOrFreshGame(g);
      gTabs.appendChild(btn);
    }

    // KPIs
    document.getElementById("kpiWinProb").textContent = `${ev.winProb}%`;
    document.getElementById("kpiWinProb").style.color = ev.winProb >= 51.5 ? "#6ee7b7" : ev.winProb <= 48.5 ? "#fda4af" : "#bae6fd";
    document.getElementById("kpiLockedCnt").textContent = `${ev.locked.size} Locked`;
    document.getElementById("kpiDmgSplit").textContent = `${ev.c9S.ap} AP / ${ev.c9S.ad} AD`;
    document.getElementById("kpiTurnStatus").textContent = ev.nextStep
      ? `#${ev.nextStep[0]} ${ev.nextStep[1].toUpperCase()} ${ev.nextStep[2].toUpperCase()}`
      : "20/20 DRAFT COMPLETE";

    // Picks & Bans Slots
    const renderSlots = (arr, maxN, cls) => {
      const out = [];
      for (let i = 0; i < maxN; i++) {
        const ch = arr[i];
        const p = ch ? getChamp(ch) : null;
        out.push(`<div class="draft-slot ${cls} ${ch ? "filled" : ""}">
          <div><strong>${ch || `SLOT ${i + 1}`}</strong></div>
          <div class="slot-meta">${p ? `${p.role} · ${p.dmg} · Eng ${p.engage}` : "Awaiting selection"}</div>
        </div>`);
      }
      return out.join("");
    };
    document.getElementById("c9NameHdr").textContent = `${s.c9_team} (${state.c9Side.toUpperCase()})`;
    document.getElementById("oppNameHdr").textContent = `${s.opp_team} (${state.c9Side === "blue" ? "RED" : "BLUE"})`;
    document.getElementById("c9PickList").innerHTML = renderSlots(ev.c9Picks, 5, "c9-slot");
    document.getElementById("oppPickList").innerHTML = renderSlots(ev.oppPicks, 5, "opp-slot");
    document.getElementById("banStrip").innerHTML = ev.bans.length
      ? ev.bans.map((b) => `<span class="ban-chip">✕ ${b}</span>`).join("")
      : `<span class="muted">No active game bans yet</span>`;

    // Fearless Vault Pills
    document.getElementById("fearlessVault").innerHTML = ev.locked.size
      ? Array.from(ev.locked).map((c) => `<span class="locked-chip">🔒 ${c}</span>`).join("")
      : `<span class="muted">Game 1: 0 champions Fearless-locked yet.</span>`;

    // Role Scarcity & Top-5 AI Counter-Pick Recommendations
    document.getElementById("scarcityBar").innerHTML = ["TOP", "JNG", "MID", "BOT", "SUP"]
      .map((r) => {
        const cnt = ev.roleRem[r].length;
        return `<div class="scarce-box ${cnt <= 3 ? "pinched" : ""}">
          <span>${r} POOL</span><strong>${cnt} left</strong>
        </div>`;
      })
      .join("");

    document.getElementById("recList").innerHTML = ev.recs
      .map(
        (rc) => `<div class="rec-card" data-champ="${rc.name}">
          <div>
            <strong>${rc.name}</strong> <span class="role-tag">${rc.role} · ${rc.dmg}</span>
            <div class="rec-why">${rc.why}</div>
          </div>
          <button class="pick-mini-btn">Select (${rc.fit})</button>
        </div>`
      )
      .join("");
    document.querySelectorAll(".rec-card").forEach((el) => {
      el.onclick = () => selectChampionForNextStep(el.getAttribute("data-champ"));
    });

    // 55-Champion Interactive Pool Grid
    const poolEl = document.getElementById("champGrid");
    poolEl.innerHTML = Object.keys(DB)
      .filter((cn) => state.roleFilter === "ALL" || DB[cn].role === state.roleFilter)
      .map((cn) => {
        const isFearless = ev.locked.has(cn);
        const isUsed = ev.unavailable.has(cn);
        const p = DB[cn];
        return `<button class="champ-tile ${isFearless ? "fearless-out" : isUsed ? "used-out" : ""}" ${isUsed ? "disabled" : ""} data-cn="${cn}">
          <span class="c-name">${cn}</span>
          <span class="c-sub">${isFearless ? "🔒 FEARLESS" : `${p.role} · ${p.dmg}`}</span>
        </button>`;
      })
      .join("");
    document.querySelectorAll(".champ-tile:not([disabled])").forEach((btn) => {
      btn.onclick = () => selectChampionForNextStep(btn.getAttribute("data-cn"));
    });

    // Macro Profiles & "How to Win" Cards
    document.getElementById("macroCards").innerHTML = (s.coach_playbooks || [])
      .map(
        (pb) => `<div class="pb-card ${pb.badge.includes("C9") ? "c9-pb" : ""}">
          <div class="pb-badge">${pb.badge}</div>
          <h4>${pb.title}</h4>
          <p>${pb.evidence}</p>
          <div class="pb-win">${pb.how_to_win}</div>
        </div>`
      )
      .join("");

    drawSummonersRiftCanvas();
  }

  function exportStageBinder() {
    const ev = evaluateCurrentDraft();
    const s = state.series;
    const md = [
      `# C9 FEARLESS — Stage Walkout Fearless Draft & Macro Binder`,
      `- **Matchup:** ${s.meta.teams} | **Active Stage:** Game ${state.activeGameNum}`,
      `- **Fearless Locked Champions (${ev.locked.size}):** ${Array.from(ev.locked).join(", ") || "None"}`,
      `- **Projected C9 Draft Win Probability:** ${ev.winProb}%`,
      `- **C9 Draft:** ${ev.c9Picks.join(", ") || "TBD"} | **Opponent Draft:** ${ev.oppPicks.join(", ") || "TBD"}`,
      ``,
      `## Top Recommended Next Selections`,
      ...ev.recs.map((r, i) => `${i + 1}. **${r.name}** (${r.role} / ${r.dmg}) — ${r.why}`),
      ``,
      `## Early-Game Macro & "How to Win" Gameplan`,
      ...(s.coach_playbooks || []).map((p) => `### [${p.badge}] ${p.title}\n- ${p.evidence}\n- **Action:** ${p.how_to_win}\n`),
    ].join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([md], { type: "text/markdown;charset=utf-8" }));
    a.download = `C9_FEARLESS_Game${state.activeGameNum}_Walkout_Binder.md`;
    a.click();
  }

  window.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".role-btn").forEach((b) => {
      b.onclick = () => {
        document.querySelectorAll(".role-btn").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        state.roleFilter = b.getAttribute("data-role");
        renderAll();
      };
    });
    document.getElementById("btnAutoStep").onclick = () => {
      const ev = evaluateCurrentDraft();
      if (ev.nextStep && ev.recs.length) selectChampionForNextStep(ev.recs[0].name);
    };
    document.getElementById("btnResetDraft").onclick = () => {
      state.draftActions = [];
      renderAll();
    };
    document.getElementById("btnExportBinder").onclick = exportStageBinder;

    const drop = document.getElementById("lolDropZone");
    const fIn = document.getElementById("lolZstInput");
    drop.onclick = () => fIn.click();
    fIn.onchange = (e) => { if (e.target.files[0]) parseLocalLoLZst(e.target.files[0]).catch((err) => alert(err.message)); };
    window.addEventListener("dragover", (e) => e.preventDefault());
    window.addEventListener("drop", (e) => {
      e.preventDefault();
      if (e.dataTransfer && e.dataTransfer.files[0]) parseLocalLoLZst(e.dataTransfer.files[0]).catch((err) => alert(err.message));
    });
    window.addEventListener("resize", drawSummonersRiftCanvas);

    loadPrepopulatedOrFreshGame(5);
  });
})();
