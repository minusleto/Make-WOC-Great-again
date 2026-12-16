"""Тесты tools/woc_economy_gui_gen.py: файлы в репозитории совпадают с выводом генератора.

Запуск из корня репозитория: python3 -I -m unittest discover -s tools/tests
"""
from __future__ import annotations

import importlib.util
import re
import struct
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
        self.assertEqual(gen.ZONES, 51)
        self.assertEqual(gen.ZONE_PCT * (gen.ZONES - 1), 100)
        self.assertEqual(xs[0], gen.TRACK_X - gen.STEP_PX)
        self.assertEqual(xs[1], gen.TRACK_X + gen.TRACK_PAD)
        for a, b in zip(xs[1:], xs[2:]):
            self.assertEqual(b - a, gen.ZONE_W)                  # зоны вплотную, без щелей
        self.assertEqual(xs[-1] + gen.ZONE_W, gen.TRACK_X + gen.TRACK_W - 2)     # последняя зона кончается у правой рамки
        sg = gen.gen_scripted_gui()
        self.assertIn("woc_econ_value = 100 }", sg)
        self.assertIn("woc_econ_value = 2 }", sg)
        self.assertNotIn("woc_econ_value = 1 }", sg.split("woc_econ_tax_minus_click")[0])   # зоны дают только чётные уровни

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
        self.assertEqual(calc.count("has_war = yes"), 3)          # calc_cur, calc_cur_lite and calc_pv
        for law in gen.LAWS:
            self.assertEqual(bool(law.get("war")), law["id"] == "military")
        for name in ("woc_econ_exp_military", "woc_econ_pv_money_military"):
            self.assertIn(f"multiply_variable = {{ {name} = {gen.g(gen.WAR_COST)} }}", calc)

    def test_player_only_lines_net_to_zero_at_50_and_ai_skips_them(self):
        extra = [law for law in gen.LAWS if not law.get("core", True)]
        self.assertEqual({law["id"] for law in extra}, {"vat", "health", "edu", "police"})
        mid = lambda kind: sum(l["base"] + l["span"] / 2 for l in extra if l["kind"] == kind)
        self.assertAlmostEqual(mid("income"), mid("expense"), places=6)     # на 50% ИИ ничего не теряет, пропуская их
        calc = gen.gen_calc_effects()
        lite_cur = calc.split("woc_econ_calc_cur_lite = {")[1].split("\n}\n")[0]
        lite_mods = calc.split("woc_econ_calc_mods_lite = {")[1].split("\n}\n")[0]
        inertia_q = gen.gen_law_effects().split("woc_econ_inertia_q = {")[1].split("\n}\n")[0]
        for law in extra:
            for text in (lite_cur, lite_mods, inertia_q):
                self.assertNotIn(law["id"], text)
        for law in gen.core_laws():
            self.assertIn(f"woc_econ_pct_{law['id']}", inertia_q)
        full_inertia = gen.gen_law_effects().split("woc_econ_inertia = {")[1].split("\n}\n")[0]
        for law in gen.LAWS:
            self.assertIn(f"woc_econ_pct_{law['id']}", full_inertia)           # игрок двигает все девять

    def test_autopilot_row_has_buttons_boxes_handlers_and_texts(self):
        gui, sg = gen.gen_gui(), gen.gen_scripted_gui()
        yml = gen.OUTPUTS["localisation/english/woc_economy_l_english.yml"][0]()
        self.assertEqual([a for a, _ in gen.AUTOS], ["tax", "war", "rate", "apply"])
        for aid, _ in gen.AUTOS:
            with self.subTest(auto=aid):
                self.assertIn(f'name = "woc_econ_auto_{aid}"', gui)
                self.assertIn(f'name = "woc_econ_auto_{aid}_box"', gui)
                self.assertIn("GFX_woc_check", gui)
                self.assertIn(f"woc_econ_auto_{aid}_click = {{", sg)
                self.assertRegex(sg, rf"woc_econ_auto_{aid}_box = \{{\s*frame = woc_econ_auto_{aid}\s*\}}")
                for suffix in ("TEXT", "TOOLTIP"):
                    self.assertIn(f" WOC_ECON_AUTO_{aid.upper()}_{suffix}:0 ", yml)
        # the click flips the variable between 0 and 1 and refreshes the UI; nothing else (no immediate rule run)
        flip = sg.split("woc_econ_auto_tax_click = {")[1].split("woc_econ_auto_war_click")[0]
        self.assertIn("check_variable = { woc_econ_auto_tax = 0 }", flip)
        self.assertIn("set_variable = { var = woc_econ_auto_tax value = 1 }", flip)
        self.assertIn("set_variable = { var = woc_econ_auto_tax value = 0 }", flip)
        self.assertIn("woc_econ_ui_dirty = yes", flip)
        self.assertNotIn("woc_econ_rule_", flip)
        self.assertNotIn("woc_econ_auto_quarter", flip)

    def test_autopilot_runs_once_per_quarter_for_humans_only(self):
        hand = (Path(gen.ROOT) / gen.HAND_EFFECTS).read_text(encoding="ascii")
        quarterly = hand.split("woc_econ_quarterly = {")[1].split("\n}\n")[0]
        tail = quarterly.split("limit = { is_ai = yes }")[1]
        self.assertIn("woc_econ_ai_quarter = yes", tail)
        self.assertIn("else = {", tail)
        self.assertIn("woc_econ_auto_quarter = yes", tail.split("else = {")[1])
        auto = hand.split("woc_econ_auto_quarter = {")[1].split("\n}\n")[0]
        for aid, rule in (("war", "woc_econ_rule_war"), ("tax", "woc_econ_rule_tax"), ("rate", "woc_econ_rule_rate")):
            self.assertIn(f"limit = {{ check_variable = {{ woc_econ_auto_{aid} = 1 }} }}", auto)
            self.assertIn(f"{rule} = yes", auto)
        # the draft follows the goal for the two lines whose goal a rule moves; the rate has no draft
        self.assertIn("set_variable = { var = woc_econ_tgt_military value = woc_econ_goal_military }", auto)
        self.assertIn("set_variable = { var = woc_econ_tgt_tax value = woc_econ_goal_tax }", auto)
        self.assertNotIn("woc_econ_apply = yes", auto)

    def test_check_sprite_texture_and_every_texture_file_exist_with_the_expected_size(self):
        def tga_size(rel):
            head = (Path(gen.ROOT) / rel).read_bytes()[:18]
            return struct.unpack("<HH", head[12:16])
        gfx = gen.gen_gfx()
        self.assertRegex(gfx, r'name = "GFX_woc_check"\s*texturefile = "gfx/interface/woc_economy/check.tga"\s*noOfFrames = 2')
        self.assertEqual(tga_size("gfx/interface/woc_economy/check.tga"), (gen.CHECK_SIZE * 2, gen.CHECK_SIZE))
        self.assertEqual(tga_size("gfx/interface/woc_economy/hit.tga")[0], gen.ZONE_W)
        for rel in re.findall(r'texturefile = "([^"]+)"', gfx):
            with self.subTest(texture=rel):
                self.assertTrue((Path(gen.ROOT) / rel).exists(), rel)
        for law in gen.LAWS:
            self.assertRegex(gfx, rf'name = "GFX_woc_fill_{law["id"]}"')
            self.assertEqual(tga_size(f"gfx/interface/woc_economy/fill_{law['id']}.tga")[0] % 6, 0)

    def test_panel_rows_do_not_overlap_and_the_panel_height_matches_the_layout(self):
        L = gen.panel_layout()
        order = ["adm", "int", "inf", "rate", "bal", "grw", "eff", "auto", "btn1", "sum"]
        ys = [L[k] for k in order]
        self.assertEqual(ys, sorted(ys))
        self.assertGreater(L["adm"], gen.ROW_Y0 + gen.ROW_STEP * (len(gen.LAWS) - 1))     # below the last law row
        self.assertLess(L["height"], 760)                                                   # the panel is movable; 768 px screens still fit it by dragging
        gui = gen.gen_gui()
        self.assertIn(f"height = {L['height']}", gui)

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
        for level in (0.0, 100.0):
            c = sim.C(4.1, ai=False)
            for k in sim.LAWS:
                setattr(c, "pct_" + k, level)
            c.recalc()
            for key in c.m:
                self.assertLessEqual(abs(c.m[key]), 25, (key, level))

    # ---- четыре статьи только для игрока и облегчённый расчёт ИИ
    def test_extra_lines_money_growth_and_modifiers_match_the_table(self):
        base = sim.C(4.1, ai=False)
        extra = [law for law in gen.LAWS if not law.get("core", True)]
        self.assertEqual(len(extra), 4)
        for law in extra:
            for level in (0.0, 100.0):
                with self.subTest(law=law["id"], level=level):
                    c = sim.C(4.1, ai=False)
                    setattr(c, "pct_" + law["id"], level)
                    c.recalc()
                    sign = 1 if law["kind"] == "income" else -1
                    money = sign * (level - 50) * law["span"] / 100 * (c.gdp / 12) / 100
                    self.assertAlmostEqual(c.balance - base.balance, money, delta=0.01)
                    g = c.growth_year - base.growth_year
                    self.assertAlmostEqual(g, (level - 50) * law["growth"], delta=0.01)
                    for key, k in law["mods"].items():
                        self.assertAlmostEqual(c.m[key] - base.m[key], (level - 50) * k, delta=0.01)

    def test_ai_ignores_the_player_only_lines_and_counts_the_rest_like_a_human(self):
        core = {law["id"] for law in gen.core_laws()}
        ai, human = sim.C(4.1), sim.C(4.1, ai=False)
        self.assertEqual(set(ai.sh), core)
        self.assertEqual(set(human.sh), set(sim.LAWS))
        self.assertEqual(len(core), 5)
        self.assertLess(abs(ai.balance - human.balance), 0.01)           # на 50% статьи сходятся в ноль
        self.assertLess(abs(ai.growth_year - human.growth_year), 0.01)
        for k in set(sim.LAWS) - core:                                    # что бы ни лежало в этих переменных у ИИ, на счёт оно не влияет
            setattr(ai, "pct_" + k, 100.0)
        before = (ai.balance, ai.growth_year)
        ai.recalc()
        self.assertEqual((ai.balance, ai.growth_year), before)

    def test_ai_light_calculation_gives_the_same_economy_as_the_full_one(self):
        class FullAI(sim.C):                       # тот же ИИ, но считает все девять статей
            def laws(self):
                return sim.LAWS
        for infl, planned, cap in ((4.1, False, gen.DEBT_CAP_RESERVE), (554.2, False, gen.DEBT_CAP), (3, True, gen.DEBT_CAP)):
            with self.subTest(infl=infl, planned=planned):
                light = self.run_months(sim.C(infl, planned=planned, debt_cap=cap), 240)
                full = self.run_months(FullAI(infl, planned=planned, debt_cap=cap), 240)
                self.assertLess(abs(light.growth_year - full.growth_year), 0.05)
                self.assertLess(abs(light.dr - full.dr), 0.02)
                self.assertLess(abs(light.gdp - full.gdp) / full.gdp, 0.01)
                self.assertEqual(light.defaults, full.defaults)

    # ---- автопилот игрока (галочки)
    def test_autopilot_taxes_stop_a_deficit_the_player_left_open(self):
        def spend(c, m):
            if m == 0:
                c.goal_social = c.tgt_social = 80
                c.goal_military = c.tgt_military = 70
        manual = self.run_months(sim.C(4.1, ai=False), 120, spend)
        auto = sim.C(4.1, ai=False)
        auto.auto_tax = 1
        self.run_months(auto, 120, spend)
        self.assertGreater(manual.debt, 10)                       # без галочки долг копится
        self.assertLess(auto.debt, 1)
        self.assertEqual(auto.defaults, 0)
        self.assertGreater(auto.goal_tax, 50)
        self.assertEqual(auto.tgt_tax, auto.goal_tax)             # черновик идёт за целью, «Сбросить» ничего не откатит
        self.assertEqual((auto.goal_social, auto.goal_military), (80, 70))   # чужие статьи автопилот не трогает
        self.assertEqual(manual.goal_tax, 50)

    def test_autopilot_taxes_come_back_down_when_the_surplus_is_large(self):
        c = sim.C(4.1, ai=False)
        c.auto_tax = 1
        c.goal_tax = c.tgt_tax = 70
        self.run_months(c, 120)
        self.assertEqual(c.goal_tax, 50)
        self.assertEqual(c.defaults, 0)

    def test_autopilot_war_footing_follows_war_and_peace_and_overwrites_the_line_while_ticked(self):
        c = sim.C(4.1, ai=False, war=True)
        c.auto_war = 1
        self.run_months(c, 24)
        self.assertEqual((c.goal_military, c.tgt_military), (gen.AI_WAR_MILITARY_MAX,) * 2)
        self.assertEqual(c.pct_military, gen.AI_WAR_MILITARY_MAX)
        c.war = False
        c.goal_social = c.tgt_social = 70
        self.run_months(c, 30)
        self.assertEqual((c.goal_military, c.tgt_military), (gen.AI_PEACE_MILITARY,) * 2)
        self.assertEqual(c.goal_social, 70)                       # другие статьи на месте
        d = sim.C(4.1, ai=False, war=True)                        # без галочки на войне ничего не двигается
        self.run_months(d, 24)
        self.assertEqual(d.goal_military, 50)

    def test_autopilot_rate_follows_inflation_and_planned_economies_have_no_rate(self):
        manual, auto = sim.C(4.1, ai=False), sim.C(4.1, ai=False)
        auto.auto_rate = 1
        for c in (manual, auto):
            c.infl = c.infl_base + 10
            c.recalc()
        peak = 0.0
        for _ in range(24):
            manual.month()
            auto.month()
            peak = max(peak, auto.rate)
        self.assertGreater(peak, auto.rate_n + 1)                 # ставка поднялась на шоке
        self.assertLess(auto.infl, manual.infl)                   # и инфляция вернулась быстрее
        self.assertEqual(manual.rate, manual.rate_n)              # без галочки ставка сама не двигается
        self.assertLessEqual(max(auto.rate, peak), gen.RATE_MAX)
        plan = sim.C(3, ai=False, planned=True)
        plan.auto_rate = 1
        self.run_months(plan, 60)
        self.assertEqual(plan.rate, 4.0)

    def test_autopilot_apply_puts_the_draft_in_force_on_budget_day_only(self):
        manual, auto, idle = sim.C(4.1, ai=False), sim.C(4.1, ai=False), sim.C(4.1, ai=False)
        auto.auto_apply = idle.auto_apply = 1
        for c in (manual, auto):
            c.tgt_social = 70                                      # черновик есть, «Применить» не нажимали
        self.run_months(manual, 11)
        self.run_months(auto, 11)
        self.assertEqual((manual.goal_social, auto.goal_social), (50, 50))     # до дня бюджета ничего не меняется
        self.run_months(manual, 2)
        self.run_months(auto, 2)
        self.assertEqual((manual.goal_social, auto.goal_social), (50, 70))
        self.assertEqual(auto.apply_cd, gen.LOCK_MONTHS - 1)       # как после ручного «Применить»: замок на три месяца
        self.run_months(idle, 14)                                  # черновик равен цели: замок не тратится зря
        self.assertEqual(idle.apply_cd, 0)

    def test_nothing_happens_without_ticks(self):
        c = sim.C(4.1, ai=False, war=True)
        self.assertEqual((c.auto_tax, c.auto_war, c.auto_rate, c.auto_apply), (0, 0, 0, 0))
        goals = {k: c.lvl("goal_", k) for k in sim.LAWS}
        self.run_months(c, 60)
        self.assertEqual({k: c.lvl("goal_", k) for k in sim.LAWS}, goals)
        self.assertEqual(c.rate, c.rate_n)


if __name__ == "__main__":
    unittest.main()
