"""Тесты tools/woc_economy_gui_gen.py: файлы в репозитории совпадают с выводом генератора.

Запуск из корня репозитория: python3 -I -m unittest discover -s tools/tests
"""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "woc_economy_gui_gen.py"
_spec = importlib.util.spec_from_file_location("woc_economy_gui_gen", MODULE_PATH)
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)

_SIM_PATH = Path(__file__).resolve().parents[1] / "woc_economy_sim.py"
_sspec = importlib.util.spec_from_file_location("woc_economy_sim", _SIM_PATH)
sim = importlib.util.module_from_spec(_sspec)
_sspec.loader.exec_module(sim)


class GeneratedFilesTest(unittest.TestCase):
    def test_files_match_generator(self):
        for rel, (fn, enc) in gen.OUTPUTS.items():
            with self.subTest(file=rel):
                path = Path(gen.ROOT) / rel
                self.assertTrue(path.exists(), rel)
                self.assertEqual(path.read_text(encoding=enc), fn())

    def test_effect_constants_match_laws(self):
        self.assertEqual(gen.check_effects(), [])

    def test_every_zone_has_click_and_every_block_has_frame(self):
        gui = gen.gen_gui()
        sg = gen.gen_scripted_gui()
        eff = gen.gen_law_effects()
        for law in gen.LAWS:
            lid = law["id"]
            for k in range(gen.ZONES):
                self.assertIn(f'name = "woc_econ_{lid}_z_{k}"', gui)
                self.assertIn(f"woc_econ_{lid}_z_{k}_click = {{", sg)
            for b in range(gen.BLOCKS):
                self.assertIn(f'name = "woc_econ_{lid}_fill_{b}"', gui)
                self.assertIn(f"frame = woc_econ_fr_{lid}_{b}", sg)
                self.assertIn(f"var = woc_econ_fr_{lid}_{b} ", eff)
            self.assertIn(f"woc_econ_set_{lid} = {{", eff)
            self.assertIn(f"woc_econ_step_{lid} = {{", eff)

    def test_zones_cover_the_track_without_gaps(self):
        xs = [gen.zone_x(k) for k in range(gen.ZONES)]
        self.assertEqual(xs[0], gen.TRACK_X)
        self.assertEqual(xs[1], gen.TRACK_X + gen.TRACK_PAD)
        for a, b in zip(xs[1:], xs[2:]):
            self.assertEqual(b - a, gen.STEP_PX)
        self.assertLessEqual(xs[-1] + gen.STEP_PX, gen.TRACK_X + gen.TRACK_W)

    def test_draft_apply_reset_and_inertia_are_generated(self):
        eff = gen.gen_law_effects()
        for name in ("woc_econ_apply", "woc_econ_reset_draft", "woc_econ_inertia"):
            self.assertIn(f"{name} = {{", eff)
        for law in gen.LAWS:
            lid = law["id"]
            self.assertIn(f"var = woc_econ_goal_{lid} value = woc_econ_tgt_{lid}", eff)
            self.assertIn(f"var = woc_econ_tgt_{lid} value = woc_econ_goal_{lid}", eff)
            self.assertIn(f"min = -{gen.INERTIA} max = {gen.INERTIA}", eff)

    def test_set_and_step_change_only_the_draft(self):
        eff = gen.gen_law_effects()
        for law in gen.LAWS:
            lid = law["id"]
            block = eff.split(f"woc_econ_set_{lid} = {{")[1].split("\n}\n")[0]
            self.assertIn(f"woc_econ_tgt_{lid}", block)
            self.assertNotIn(f"woc_econ_pct_{lid}", block)
            self.assertNotIn("woc_econ_recalc", block)

    def test_every_modifier_variable_is_computed(self):
        calc = gen.gen_calc_effects()
        dm = gen.gen_dynamic_modifiers()
        for key, _, mod in gen.MODS:
            self.assertIn(f"{mod} = woc_econ_m_{key}\n", dm)
            self.assertIn(f"var = woc_econ_m_{key} value = woc_econ_m_{key}_pp", calc)

    def test_gui_has_one_click_handler_per_button(self):
        import re
        gui, sg = gen.gen_gui(), gen.gen_scripted_gui()
        buttons = set(re.findall(r'buttonType = \{\s*name = "(woc_econ_\w+)"', gui))
        clicks = set(re.findall(r"^\t\t\t(woc_econ_\w+?)_click = \{", sg, re.M))
        for b in buttons:
            self.assertIn(b, clicks)
        for c in clicks:
            self.assertIn(re.sub(r"_(shift|control)$", "", c), buttons)

    def test_columns_do_not_overlap(self):
        self.assertLess(gen.COL_ARR_X + gen.ARROW_W, gen.COL_SHARE_X)
        self.assertLessEqual(gen.COL_SHARE_X + gen.COL_SHARE_W, gen.COL_MONEY_X)
        self.assertLessEqual(gen.COL_MONEY_X + gen.COL_MONEY_W, gen.PANEL_W)

    def test_panel_has_apply_reset_print_and_no_manual_debt_buttons(self):
        import re
        gui = gen.gen_gui()
        buttons = set(re.findall(r'buttonType = \{\s*name = "(woc_econ_\w+)"', gui))
        for name in ("woc_econ_apply", "woc_econ_reset", "woc_econ_print"):
            self.assertIn(name, buttons)
        self.assertNotIn("woc_econ_borrow", buttons)
        self.assertNotIn("woc_econ_repay", buttons)
        yml = gen.gen_yml()
        for old in ("WOC_ECON_BORROW", "WOC_ECON_REPAY", "WOC_ECON_APPLY_HINT"):
            self.assertNotIn(old, yml)
        self.assertIn(" WOC_ECON_PRINT_TEXT:0 ", yml)
        self.assertIn(" WOC_ECON_PRINT_TOOLTIP:0 ", yml)

    def test_hand_effects_define_the_debt_machinery(self):
        import re
        hand = (Path(gen.ROOT) / gen.HAND_EFFECTS).read_text(encoding="ascii")
        defined = set(re.findall(r"^(woc_econ_\w+) = \{", hand, re.M))
        for name in ("woc_econ_settle", "woc_econ_default", "woc_econ_print", "woc_econ_print_do"):
            self.assertIn(name, defined)
        for name in ("woc_econ_borrow", "woc_econ_repay"):
            self.assertNotIn(name, defined)

    def test_reserve_issuers_have_a_higher_debt_ceiling(self):
        hand = (Path(gen.ROOT) / gen.HAND_EFFECTS).read_text(encoding="ascii")
        seed = hand.split("woc_econ_seed = {")[1].split("\n}\n")[0]
        self.assertIn(f"var = woc_econ_debt_cap value = {gen.g(gen.DEBT_CAP)} ", seed)
        reserve = seed.split("OR = {")[1].split("}")[0]
        for tag in ("USA", "JAP", "GER", "ENG", "FRA"):
            self.assertIn(f"original_tag = {tag}", reserve)
        self.assertGreater(gen.DEBT_CAP_RESERVE, gen.DEBT_CAP)

    def test_default_event_is_defined_localised_and_fired_only_for_humans(self):
        ev = (Path(gen.ROOT) / gen.HAND_EVENTS).read_text(encoding="ascii")
        self.assertIn("add_namespace = woc_econ", ev)
        self.assertIn("id = woc_econ.1", ev)
        self.assertIn("is_triggered_only = yes", ev)
        hand = (Path(gen.ROOT) / gen.HAND_EFFECTS).read_text(encoding="ascii")
        block = hand.split("woc_econ_default = {")[1].split("\n}\n")[0]
        self.assertIn("limit = { is_ai = no }", block)
        self.assertIn("country_event = { id = woc_econ.1 }", block)
        yml = gen.gen_yml()
        for key in ("woc_econ.1.t", "woc_econ.1.d", "woc_econ.1.a"):
            self.assertIn(f" {key}:0 ", yml)

    def test_war_multiplier_is_only_on_the_military_line(self):
        calc = gen.gen_calc_effects()
        self.assertEqual(calc.count("has_war = yes"), 2)          # calc_cur and calc_pv
        for law in gen.LAWS:
            self.assertEqual(bool(law.get("war")), law["id"] == "military")
        for name in ("woc_econ_exp_military", "woc_econ_pv_money_military"):
            self.assertIn(f"multiply_variable = {{ {name} = {gen.g(gen.WAR_COST)} }}", calc)

    def test_events_file_is_ascii_with_tabs(self):
        raw = (Path(gen.ROOT) / gen.HAND_EVENTS).read_bytes()
        raw.decode("ascii")
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        for line in raw.decode("ascii").splitlines():
            self.assertFalse(line.startswith(" "), line)


class ModelTest(unittest.TestCase):
    """Инварианты Python-зеркала скриптов (tools/woc_economy_sim.py); в игре не проверено."""

    @staticmethod
    def run_months(c, months, tweak=None):
        for m in range(months):
            if tweak:
                tweak(c, m)
            c.month()
        return c

    def test_default_budget_is_neutral(self):
        c = self.run_months(sim.C(4.1, ai=False), 120)
        self.assertAlmostEqual(c.growth_year, gen.GROWTH_BASE, places=2)
        self.assertGreater(c.balance, 0)
        self.assertEqual(c.debt, 0)
        self.assertEqual(c.m["stab"], 0)

    def test_ai_stays_solvent_and_growth_stays_positive(self):
        for infl, planned in ((4.1, False), (554.2, False), (3, True)):
            c = self.run_months(sim.C(infl, planned=planned), 240)
            self.assertLess(c.dr, 0.3)
            self.assertGreater(c.growth_year, 1)
            self.assertGreaterEqual(c.rate, 0)
            self.assertLessEqual(c.rate, gen.RATE_MAX)

    def test_deficit_spiral_ends_in_default_not_in_runaway_debt(self):
        def spend(c, m):
            if m == 0:
                c.goal_social = c.goal_military = c.goal_invest = 100
                c.goal_tax = c.goal_corp = 0
        c = sim.C(4.1, ai=False)
        worst, halved = 0.0, False
        for m in range(240):
            spend(c, m)
            before = c.debt
            defaults = c.defaults
            c.month()
            worst = max(worst, c.debt / c.gdp)
            if c.defaults > defaults and not halved:
                halved = True
                self.assertLess(c.debt, before * 0.6)     # about half of the debt is written off
        self.assertGreaterEqual(c.defaults, 1)
        self.assertTrue(halved)
        self.assertLess(worst, c.debt_cap + 0.25)         # a quarter of deficit can overshoot the ceiling a little
        self.assertLessEqual(c.dr, c.debt_cap + 0.25)

    def test_default_penalties_apply_and_expire_after_eight_quarters(self):
        c = sim.C(4.1, ai=False)
        base_ir, base_growth = c.ir, c.growth_year
        c.default()
        c.recalc()
        self.assertEqual(c.default_q, gen.DEFAULT_QUARTERS)
        self.assertEqual(c.m["stab"], gen.DEFAULT_PENALTY["stab"])
        self.assertEqual(c.m["build"], gen.DEFAULT_PENALTY["build"])
        self.assertAlmostEqual(c.ir, base_ir + gen.DEFAULT_INTEREST, places=2)
        self.assertAlmostEqual(c.growth_year, base_growth - gen.DEFAULT_GROWTH, places=2)
        self.run_months(c, 3 * gen.DEFAULT_QUARTERS)
        self.assertEqual(c.default_q, 0)
        self.assertEqual(c.m["stab"], 0)
        self.assertAlmostEqual(c.growth_year, gen.GROWTH_BASE, places=2)

    def test_no_default_below_the_ceiling_and_reserve_issuers_borrow_more(self):
        for cap, expected in ((gen.DEBT_CAP, 1), (gen.DEBT_CAP_RESERVE, 0)):
            c = sim.C(4.1, debt_cap=cap)
            c.debt = 200.0                      # twice the GDP of 100
            c.quarterly()
            self.assertEqual(c.defaults, expected, cap)
        c = sim.C(4.1)
        c.debt = 100.0
        c.quarterly()
        self.assertEqual(c.defaults, 0)

    def test_positive_treasury_repays_debt_and_they_never_coexist(self):
        c = sim.C(4.1, ai=False)
        c.debt = 5.0
        c.recalc()
        for _ in range(24):
            c.month()
            self.assertFalse(c.treasury > 0 and c.debt > 0)
        self.assertLess(c.debt, 4.5)

    def test_war_raises_only_the_military_cost(self):
        peace, war = sim.C(4.1, ai=False), sim.C(4.1, ai=False, war=True)
        self.assertEqual(war.sh["military"][1], sim.T(peace.sh["military"][1] * gen.WAR_COST))
        self.assertEqual(war.sh["military"][0], peace.sh["military"][0])
        for k in sim.LAWS:
            if k != "military":
                self.assertEqual(war.sh[k], peace.sh[k])
        self.assertLess(war.balance, peace.balance)

    def test_ai_at_war_raises_military_to_the_cap_and_stays_solvent(self):
        c = self.run_months(sim.C(4.1, war=True), 120)
        self.assertEqual(c.goal_military, gen.AI_WAR_MILITARY_MAX)
        self.assertLess(c.dr, 0.3)
        self.assertEqual(c.defaults, 0)

    def test_ai_returns_military_spending_to_normal_after_the_war(self):
        c = self.run_months(sim.C(4.1, war=True), 60)
        self.assertEqual(c.goal_military, gen.AI_WAR_MILITARY_MAX)
        c.war = False
        self.run_months(c, 3 * 6)
        self.assertEqual(c.goal_military, gen.AI_PEACE_MILITARY)
        self.run_months(c, 12)
        self.assertEqual(c.goal_military, gen.AI_PEACE_MILITARY)     # does not undershoot
        self.assertLess(c.dr, 0.3)

    def test_ai_relaxes_taxes_back_to_normal_in_a_surplus_then_invests(self):
        c = sim.C(4.1)
        c.goal_tax = c.pct_tax = 75.0
        c.recalc()
        self.assertGreater(c.balance, 0)
        for expected in (70, 65, 60, 55, 50):
            c.ai_quarter()
            self.assertEqual(c.goal_tax, expected)
        c.ai_quarter()
        self.assertEqual(c.goal_tax, 50)                 # does not undershoot, the surplus goes to investment
        self.assertEqual(c.goal_invest, 55)

    def test_ai_tax_goal_does_not_flip_every_quarter(self):
        c = sim.C(4.1)
        c.goal_tax = c.pct_tax = 50.0
        goals = []
        for m in range(1, 12 * 12 + 1):
            c.month()
            if m % 3 == 0:
                goals.append(c.goal_tax)
        changes = sum(1 for a, b in zip(goals, goals[1:]) if a != b)
        self.assertLessEqual(changes, 6)                  # a plain "surplus > 0" rule changed it 45 times in 48 quarters
        self.assertEqual(len(set(goals[-12:])), 1)        # the last three years are steady

    def test_ai_does_not_print_money_in_the_quarter_it_defaults(self):
        c = sim.C(4.1)
        c.debt = 200.0                                    # 200% of GDP, above the 150% ceiling
        c.pct_tax = c.pct_corp = 0.0
        c.recalc()
        self.assertLess(c.balance, 0)
        c.quarterly()
        self.assertEqual(c.defaults, 1)
        self.assertEqual(c.prints, 0)                     # the halved ratio (100%) is below 80% of the ceiling (120%)

    def test_print_money_adds_one_percent_of_gdp_and_inflation_and_has_a_cooldown(self):
        c = sim.C(4.1, ai=False)
        infl = c.infl
        self.assertTrue(c.print_click())
        self.assertEqual(c.treasury, sim.T(c.gdp * gen.PRINT_PCT_GDP / 100))
        self.assertAlmostEqual(c.infl, infl + gen.PRINT_INFL, places=2)
        self.assertFalse(c.print_click())
        self.run_months(c, gen.PRINT_LOCK - 1)
        self.assertFalse(c.print_click())
        self.run_months(c, 1)
        self.assertTrue(c.print_click())

    def test_print_money_repays_debt_first(self):
        c = sim.C(4.1, ai=False)
        c.debt = 10.0
        c.recalc()
        c.print_click()
        self.assertEqual(c.treasury, 0)
        self.assertAlmostEqual(c.debt, 10.0 - c.print_amt, places=2)

    def test_printing_money_all_the_time_costs_growth_stability_and_construction(self):
        base = sim.C(4.1, ai=False)
        c = sim.C(4.1, ai=False)
        for _ in range(72):
            c.print_click()
            c.month()
        self.assertLess(c.growth_year, base.growth_year - 0.5)
        self.assertLess(c.m["stab"], -0.3)
        self.assertLess(c.m["build"], -1)
        self.assertGreater(c.m["cg"], 0.5)

    def test_ai_prints_only_when_deep_in_debt_with_a_deficit_and_moderate_inflation(self):
        deep = sim.C(4.1)
        deep.debt = 130.0                       # 130% of GDP, above 80% of the ceiling
        deep.pct_tax = deep.pct_corp = 0.0
        deep.recalc()
        self.assertLess(deep.balance, 0)
        deep.ai_quarter()
        self.assertEqual(deep.prints, 1)
        shallow = sim.C(4.1)
        shallow.debt = 50.0
        shallow.pct_tax = shallow.pct_corp = 0.0
        shallow.recalc()
        shallow.ai_quarter()
        self.assertEqual(shallow.prints, 0)
        hot = sim.C(4.1)
        hot.debt = 130.0
        hot.infl = hot.infl_base + gen.AI_PRINT_EXCESS + 1
        hot.pct_tax = hot.pct_corp = 0.0
        hot.recalc()
        hot.ai_quarter()
        self.assertEqual(hot.prints, 0)

    def test_inflation_above_the_free_zone_hits_stability_construction_and_consumer_goods(self):
        c = sim.C(4.1, ai=False)
        c.infl = c.infl_base + gen.INFL_FREE + 10
        c.recalc()
        self.assertAlmostEqual(c.m["stab"], -10 * gen.INFL_STAB_PENALTY, places=2)
        self.assertAlmostEqual(c.m["build"], -10 * gen.INFL_BUILD_PENALTY, places=2)
        self.assertAlmostEqual(c.m["cg"], 10 * gen.INFL_CG, places=2)
        c.infl = c.infl_base + gen.INFL_FREE
        c.recalc()
        self.assertEqual((c.m["stab"], c.m["build"], c.m["cg"]), (0, 0, 0))

    def test_levels_move_by_the_inertia_step_only(self):
        c = sim.C(4.1, ai=False)
        c.goal_tax = 100
        c.month()
        self.assertEqual(c.pct_tax, 50 + gen.INERTIA)

    def test_modifier_values_are_within_a_sane_range(self):
        c = sim.C(4.1, ai=False)
        for k in sim.LAWS:
            setattr(c, "pct_" + k, 100.0)
        c.recalc()
        for key in c.m:
            self.assertLessEqual(abs(c.m[key]), 25)


if __name__ == "__main__":
    unittest.main()
