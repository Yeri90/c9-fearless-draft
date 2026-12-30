import os
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.fearless_engine import (
    TOURNAMENT_DRAFT_ORDER,
    analyze_lol_series,
    compute_fearless_locked_pool,
    evaluate_draft_state,
)


class TestFearlessDraftAndMacroEngine(unittest.TestCase):
    def test_20_step_tournament_draft_order(self):
        self.assertEqual(len(TOURNAMENT_DRAFT_ORDER), 20)
        bans = [x for x in TOURNAMENT_DRAFT_ORDER if x[2] == "ban"]
        picks = [x for x in TOURNAMENT_DRAFT_ORDER if x[2] == "pick"]
        self.assertEqual(len(bans), 10)
        self.assertEqual(len(picks), 10)

    def test_fearless_cumulative_pool_depletion_to_game5(self):
        prior = [
            ["Rumble", "Wukong", "Syndra", "Lucian", "Rakan", "K'Sante", "Qiyana", "Viktor", "Jhin", "Alistar"],
            ["Camille", "Lee Sin", "Galio", "Ziggs", "Nautilus", "Jax", "Xin Zhao", "Ahri", "Yunara", "Lulu"],
            ["Renekton", "Vi", "Ryze", "Ezreal", "Neeko", "Varus", "Naafiri", "Orianna", "Sivir", "Karma"],
            ["Ambessa", "Pantheon", "Lissandra", "Ashe", "Seraphine", "Olaf", "Skarner", "Aurora", "Caitlyn", "Bard"],
        ]
        locked = compute_fearless_locked_pool(prior)
        self.assertEqual(len(locked), 40, "Game 5 Fearless Draft must lock out all 40 prior unique picks!")
        ev = evaluate_draft_state(["Ornn", "Sejuani"], ["Gnar"], ["Azir", "Kalista"], locked)
        self.assertEqual(ev["fearless_locked_count"], 40)
        for rec in ev["recommended_c9_picks"]:
            self.assertNotIn(rec["champion"], locked, "Must never recommend a Fearless-locked champion!")

    def test_mixed_damage_and_engage_synergy_boosts_win_prob(self):
        # Balanced C9 comp (Ornn, Vi, Ahri, Kai'Sa, Rakan) vs all-AD zero-frontline comp
        ev = evaluate_draft_state(
            c9_picks=["Ornn", "Vi", "Ahri", "Kai'Sa", "Rakan"],
            opp_picks=["Jayce", "Naafiri", "Yone", "Lucian", "Karma"],
            current_bans=[],
            fearless_locked=set(),
        )
        self.assertGreater(ev["c9_win_prob_pct"], 58.0)

    def test_real_cloud9_kia_lcs_fearless_bo5_if_present(self):
        data_dir = pathlib.Path(os.environ.get("STL_DATA_DIR", str(ROOT.parent / "stl-hackathon-2026-grid-starter")))
        feed = data_dir / "lol" / "events_3000374_grid.jsonl.zst"
        if not feed.exists():
            self.skipTest("External STL_DATA_DIR LoL feed not checked out locally")
        rep = analyze_lol_series(feed, {"series_id": "3000374"})
        self.assertEqual(rep["summary"]["total_games"], 4)
        self.assertEqual(rep["summary"]["unique_fearless_champions_picked"], 40)
        self.assertTrue(rep["summary"]["is_strict_fearless_series"])
        self.assertGreater(rep["summary"]["shop_undos_rolled_back"], 10)
        self.assertEqual(len(rep["coach_playbooks"]), 2)


if __name__ == "__main__":
    unittest.main()
