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

    def test_deficit_spiral_hurts(self):
        def spend(c, m):
            if m == 0:
                c.goal_social = c.goal_military = c.goal_invest = 100
                c.goal_tax = c.goal_corp = 0
        c = self.run_months(sim.C(4.1, ai=False), 120, spend)
        self.assertEqual(c.dr, 1.5)
        self.assertLess(c.m["stab"], -4)
        self.assertLess(c.growth_year, 1.5)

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
