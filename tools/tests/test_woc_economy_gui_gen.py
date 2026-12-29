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
        # значок тренда института несёт только подсказку (прозрачная кнопка без клика), остальные кнопки кликаются
        tips_only = {f"woc_econ_{law['id']}_trend_hit" for law in gen.inst_laws()}
        for b in buttons - tips_only:
            self.assertIn(b, clicks)
        self.assertLessEqual(tips_only, buttons)
        for c in clicks:
            self.assertIn(re.sub(r"_(shift|control)$", "", c), buttons)

    def test_columns_do_not_overlap(self):
        # версия 9: четыре колонки вместо шести (подпись, полоска со стрелками, уровень), долей и сумм в таблице нет
        self.assertLessEqual(gen.COL_NAME_X + gen.COL_NAME_W, gen.COL_ARL_X)
        self.assertLessEqual(gen.COL_ARL_X + gen.ARROW_W, gen.TRACK_X)
        self.assertLessEqual(gen.TRACK_X + gen.TRACK_W, gen.COL_ARR_X)
        self.assertLessEqual(gen.COL_ARR_X + gen.ARROW_W, gen.COL_LEVEL_X)
        self.assertLessEqual(gen.COL_LEVEL_X + gen.COL_LEVEL_W, gen.PANEL_W)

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
        guard = "has_variable = woc_econ_cap"
        for law in extra:
            for text in (lite_cur, lite_mods, inertia_q):
                if law.get("inst") and text is not inertia_q:
                    # институты есть в облегчённом расчёте только внутри блока «если у страны есть запас»
                    self.assertNotIn(law["id"], text.split(guard)[0])
                else:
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
                self.assertRegex(sg, rf"woc_econ_auto_{aid}_box = \{{\s*frame = woc_econ_autof_{aid}\s*\}}")
                for suffix in ("TEXT", "TOOLTIP"):
                    self.assertIn(f" WOC_ECON_AUTO_{aid.upper()}_{suffix}:0 ", yml)
        # the click flips the variable between 0 and 1 and refreshes the UI; nothing else (no immediate rule run)
        flip = sg.split("woc_econ_auto_tax_click = {")[1].split("woc_econ_auto_war_click")[0]
        self.assertIn("check_variable = { woc_econ_auto_tax = 0 }", flip)
        self.assertIn("set_variable = { var = woc_econ_auto_tax value = 1 }", flip)
        self.assertIn("set_variable = { var = woc_econ_auto_tax value = 0 }", flip)
        # версия 9: кадр галочки идёт парой с состоянием, 2s+1: выключено 1, включено 3
        self.assertIn(f"set_variable = {{ var = woc_econ_autof_tax value = {gen.frame_value(1)} }}", flip)
        self.assertIn(f"set_variable = {{ var = woc_econ_autof_tax value = {gen.frame_value(0)} }}", flip)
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
        self.assertRegex(gfx, rf'name = "GFX_woc_check"\s*texturefile = "gfx/interface/woc_economy/check.tga"\s*noOfFrames = {gen.CHECK_FRAMES}\n')
        self.assertEqual(tga_size("gfx/interface/woc_economy/check.tga"), (gen.CHECK_SIZE * gen.CHECK_FRAMES, gen.CHECK_SIZE))
        self.assertRegex(gfx, r'name = "GFX_woc_help"\s*texturefile = "gfx/interface/woc_economy/help.tga"')
        self.assertEqual(tga_size("gfx/interface/woc_economy/help.tga"), (gen.HELP_SIZE, gen.HELP_SIZE))
        self.assertEqual(tga_size("gfx/interface/woc_economy/hit.tga")[0], gen.ZONE_W)
        for rel in re.findall(r'texturefile = "([^"]+)"', gfx):
            with self.subTest(texture=rel):
                self.assertTrue((Path(gen.ROOT) / rel).exists(), rel)
        for law in gen.LAWS:
            self.assertRegex(gfx, rf'name = "GFX_woc_fill_{law["id"]}"')
            self.assertRegex(gfx, rf'fill_{law["id"]}.tga"\s*noOfFrames = {gen.FRAMES}\n')
            self.assertEqual(tga_size(f"gfx/interface/woc_economy/fill_{law['id']}.tga"), (gen.BLOCK_W * gen.FRAMES, gen.BAR_H - 2))

    def test_panel_rows_do_not_overlap_and_the_panel_height_matches_the_layout(self):
        L = gen.panel_layout()
        income = [law for law in gen.LAWS if law["kind"] == "income"]
        expense = [law for law in gen.LAWS if law["kind"] == "expense"]
        # версия 14: плитки, «Доходы» (строки и итог), «Расходы» (строки, администрация, проценты, итог), черновик, кнопки, автопилот
        self.assertGreaterEqual(L["income_head"], gen.TILE_Y + gen.TILE_H)
        self.assertGreaterEqual(L["tax_rows"], L["income_head"] + gen.SECTION_H)
        ys = ([gen.row_y(law) for law in income] + [L["income_total"], L["spend_head"]] + [gen.row_y(law) for law in expense]
              + [L["admin"], L["interest"], L["spend_total"], L["totals"], L["rate"], L["auto"]])
        self.assertEqual(ys, sorted(ys))
        for a, b in zip(ys, ys[1:]):
            self.assertGreaterEqual(b - a, 24)                                              # строки по 22-26 px не налезают
        self.assertGreaterEqual(L["exp_rows"], L["spend_head"] + gen.SECTION_H)
        self.assertGreaterEqual(gen.ROW_STEP, gen.BAR_H + 4)
        self.assertGreaterEqual(L["height"], L["auto"] + gen.AUTO_HIT_H)                   # автопилот целиком внутри окна
        self.assertLessEqual(L["height"] - (L["auto"] + gen.AUTO_HIT_H), 20)               # и без пустой полосы внизу
        self.assertLessEqual(L["rate"] + gen.BIG_BTN_H, L["auto"])                         # кнопки не налезают на автопилот
        self.assertEqual(gen.ROW_Y0, gen.HEAD_H + gen.COLHEAD_H)
        # окно целиком на экране 1280x720 там, где появляется (дальше его можно двигать)
        self.assertLessEqual(gen.HEAD_Y + L["height"], 720)
        self.assertLessEqual(gen.HEAD_X + gen.TOTAL_W, 1280)
        gui = gen.gen_gui()
        self.assertIn(f"height = {L['height']}", gui)
        for law in gen.LAWS:        # полоски и подписи стоят там, где говорит раскладка
            track = re.search(rf'name = "woc_econ_{law["id"]}_track"\s*spriteType = "\w+"\s*position = {{ x = (\d+) y = (\d+) }}', gui)
            self.assertEqual((int(track[1]), int(track[2])), (gen.TRACK_X, gen.row_y(law) + 3))

    def _rects(self):
        """Прямоугольники всех элементов окна бюджета: {имя: (вид, x, y, ширина, высота)}; размеры картинок из TGA."""
        gui, gfx = gen.gen_gui(), gen.gen_gfx()
        sizes = {}
        for block in re.findall(r"spriteType = \{(.*?)\n\t\}", gfx, re.S):
            name = re.search(r'name = "(\w+)"', block)[1]
            head = (Path(gen.ROOT) / re.search(r'texturefile = "([^"]+)"', block)[1]).read_bytes()[:18]
            w, h = struct.unpack("<HH", head[12:16])
            frames = re.search(r"noOfFrames = (\d+)", block)
            sizes[name] = (w // int(frames[1]) if frames else w, h)
        sizes[gen.SPR_TITLE] = (gen.TITLE_W, gen.TITLE_H)
        sizes[gen.SPR_BTN] = sizes[gen.SPR_BTN_GRAY] = (gen.VANILLA_BTN_W, gen.VANILLA_BTN_H)
        body = gui.split('name = "woc_economy_panel"')[1].split('name = "woc_economy_help_1"')[0]
        out = {}
        for kind, block in re.findall(r"(instantTextBoxType|buttonType|iconType) = \{(.*?)\n\t\t\}", body, re.S):
            name = re.search(r'name = "(\w+)"', block)[1]
            x, y = map(int, re.search(r"position = \{ x = (-?\d+) y = (-?\d+) \}", block).groups())
            if kind == "instantTextBoxType":
                w, h = int(re.search(r"maxWidth = (\d+)", block)[1]), int(re.search(r"maxHeight = (\d+)", block)[1])
            else:
                w, h = sizes[re.search(r'spriteType = "(\w+)"', block)[1]]
            self.assertNotIn(name, out)
            out[name] = (kind, x, y, w, h)
        return out

    def test_elements_stay_inside_the_window_and_do_not_cover_each_other(self):
        rects = self._rects()
        self.assertGreater(len(rects), 400)
        height = gen.panel_layout()["height"]
        for name, (_, x, y, w, h) in rects.items():
            with self.subTest(element=name):
                self.assertTrue(0 <= x and x + w <= gen.TOTAL_W and 0 <= y and y + h <= height, (x, y, w, h))

        def overlap(a, b):
            return a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]
        buttons = [(n, r) for n, r in rects.items() if r[0] == "buttonType"]
        for i, (n1, a) in enumerate(buttons):
            for n2, b in buttons[i + 1:]:
                self.assertFalse(overlap(a, b), (n1, n2))           # щелчок всегда попадает в одну кнопку
        texts = [(n, r) for n, r in rects.items() if r[0] == "instantTextBoxType"]
        for i, (n1, a) in enumerate(texts):
            for n2, b in texts[i + 1:]:
                # подписи строк 22 px на шаге 24 px: соседние строки касаются, но не налезают
                self.assertFalse(overlap(a, b), (n1, n2))
        # картинки (значок тренда, чекбоксы) не лежат под подписями; плашка заголовка это фон под своим названием
        icons = [(n, r) for n, r in rects.items() if r[0] == "iconType" and n != "woc_econ_title_bg"
                 and "_fill_" not in n and not n.endswith("_track")]
        self.assertEqual(len(icons), len(gen.inst_laws()) + len(gen.AUTOS))
        for name, icon in icons:
            for tname, text in texts:
                self.assertFalse(overlap(icon, text), (name, tname))

    def test_stock_sprites_exist_with_the_sizes_the_layout_uses(self):
        """Плашка и кнопки штатные: объявлены в interface/*.gfx, а размеры текстур совпадают с тем, что считает раскладка."""
        decl = "".join(f.read_text(encoding="utf-8-sig", errors="replace")
                       for f in (Path(gen.ROOT) / "interface").glob("*.gfx") if f.name != "woc_economy.gfx")
        gui = gen.gen_gui()
        for name in (gen.SPR_BG, gen.SPR_TITLE, gen.SPR_HEADER, gen.SPR_BOX, gen.SPR_BTN, gen.SPR_BTN_GRAY):
            with self.subTest(sprite=name):
                m = re.search(rf'name\s*=\s*"{name}"(.*?)\n\s*\}}', decl, re.S)
                self.assertIsNotNone(m)
                rel = re.search(r'texturefile\s*=\s*"([^"]+)"', m[1], re.I)[1].replace("//", "/")
                self.assertTrue((Path(gen.ROOT) / rel).exists(), rel)
                self.assertIn(f'"{name}"', gui)
        for rel, want in (("diplo_details_header.dds", (gen.TITLE_W, gen.TITLE_H)),
                          ("button_123x34.dds", (gen.VANILLA_BTN_W, gen.VANILLA_BTN_H)),
                          ("button_123x34_gray.dds", (gen.VANILLA_BTN_W, gen.VANILLA_BTN_H))):
            head = (Path(gen.ROOT) / "gfx/interface" / rel).read_bytes()[:20]
            h, w = struct.unpack("<II", head[12:20])          # заголовок DDS: сначала высота, потом ширина
            self.assertEqual((w, h), want, rel)

    def test_panels_hold_their_texts(self):
        gui = gen.gen_gui()
        boxes = {m[0]: tuple(map(int, m[1:5])) for m in re.findall(
            r'containerWindowType = \{\s*name = "(woc_econ_\w+)"\s*position = \{ x = (\d+) y = (\d+) \}\s*'
            r'size = \{ width = (\d+) height = (\d+) \}', gui)}
        self.assertEqual(len(boxes), len(gen.TILES) + 5)        # пять полей и пять полос разделов
        rects = self._rects()
        for tid, _ in gen.TILES:
            bx, by, bw, bh = boxes[f"woc_econ_tile_{tid}_bg"]
            _, x, y, w, h = rects[f"woc_econ_tile_{tid}_value"]
            self.assertTrue(bx <= x and x + w <= bx + bw and by <= y and y + h <= by + bh, tid)
            self.assertLess(gui.index(f'name = "woc_econ_tile_{tid}_bg"'), gui.index(f'name = "woc_econ_tile_{tid}_value"'))

    # ---- версия 8: связи с игрой, пресеты, программы, светофоры
    def test_v8_modifier_keys_are_wired_and_ai_lite_zeroes_the_program_keys(self):
        dm = gen.gen_dynamic_modifiers()
        for line in ("industrial_capacity_factory = woc_econ_m_out", "political_power_factor = woc_econ_m_pp",
                     "production_factory_efficiency_gain_factor = woc_econ_m_eff",
                     "local_resources_factor = woc_econ_m_loc", "conversion_cost_civ_to_mil_factor = woc_econ_m_conv"):
            self.assertIn(line + "\n", dm)
        calc = gen.gen_calc_effects()
        full = calc.split("woc_econ_calc_mods = {")[1].split("\n}\n")[0]
        lite = calc.split("woc_econ_calc_mods_lite = {")[1].split("\n}\n")[0]
        for key in gen.PROGRAM_KEYS:
            self.assertIn(f"var = woc_econ_m_{key}_pp value = 0", full)
            self.assertIn(f"var = woc_econ_m_{key} value = 0 }}", lite)       # одна операция вместо трёх
            self.assertNotIn(f"woc_econ_m_{key}_pp", lite)
        for key in ("out", "pp"):
            self.assertIn(f"woc_econ_m_{key}_pp", lite)
        for pr in gen.PROGRAMS:
            self.assertIn(f"woc_econ_prog_{pr['id']}_left > 0", full)
        self.assertNotIn("woc_econ_prog_", lite)
        for text in (full, lite):
            self.assertIn(f"clamp_variable = {{ var = woc_econ_m_out_pp min = -{gen.OUT_CAP} max = {gen.OUT_CAP} }}", text)
            self.assertIn("set_temp_variable = { t_c = woc_econ_growth_year }", text)
        self.assertEqual(gen.PROGRAM_KEYS, ("eff", "loc", "conv"))
        # ключи программ не заняты законами: программа не дешевле закона, а даёт другое
        law_keys = {k for law in gen.LAWS for k in law["mods"]}
        for pr in gen.PROGRAMS:
            for k in pr["mods"]:
                self.assertTrue(k in gen.PROGRAM_KEYS or k in ("out", "pp"), (pr["id"], k))
                self.assertNotIn(k, law_keys)

    def test_side_window_has_presets_programs_handlers_texts_and_light_frames(self):
        gui, sg, yml, quick = gen.gen_gui(), gen.gen_scripted_gui(), gen.gen_yml(), gen.gen_quick_effects()
        # версия 10: пресеты и программы живут в теле единого окна woc_economy_panel, отдельного бокового окна нет
        self.assertNotIn('name = "woc_economy_side"', gui)
        self.assertNotIn("woc_economy_side = {", sg)
        side_gui = gui.split('name = "woc_economy_panel"')[1].split('name = "woc_economy_help_1"')[0]
        side_sg = sg.split("woc_economy_panel = {")[1].split("woc_economy_help_1 = {")[0]
        self.assertIn("has_country_flag = woc_econ_panel_open", side_sg.split("properties")[0])
        for p in gen.PRESETS:
            pid, up = p["id"], p["id"].upper()
            self.assertIn(f'name = "woc_econ_preset_{pid}"', side_gui)
            self.assertIn(f"woc_econ_preset_{pid}_click = {{\n\t\t\t\tROOT = {{ woc_econ_preset_{pid} = yes }}", side_sg)
            body = quick.split(f"woc_econ_preset_{pid} = {{")[1].split("\n}\n")[0]
            for law in gen.LAWS:
                self.assertIn(f"set_variable = {{ var = woc_econ_tgt_{law['id']} value = {p['levels'][law['id']]} }}", body)
            for eff in ("woc_econ_fill_all = yes", "woc_econ_calc_pv = yes", "woc_econ_ui_dirty = yes"):
                self.assertIn(eff, body)
            self.assertNotIn("woc_econ_goal_", body)                      # пресет трогает только черновик
            for suffix in ("TEXT", "TOOLTIP"):
                self.assertIn(f" WOC_ECON_PRESET_{up}_{suffix}:0 ", yml)
            self.assertNotIn(f" WOC_ECON_PRESET_{up}_NOTE:0 ", yml)       # версия 10: пояснения только в подсказках
        for pr in gen.PROGRAMS:
            pid, up = pr["id"], pr["id"].upper()
            self.assertIn(f'name = "woc_econ_prog_{pid}"', side_gui)
            self.assertIn(f"woc_econ_prog_{pid}_click = {{\n\t\t\t\tROOT = {{ woc_econ_prog_buy_{pid} = yes }}", side_sg)
            self.assertNotIn(f"woc_econ_pl_{pid}_light", side_gui)        # статус словами, без кружков
            self.assertIn(f"multiply_variable = {{ woc_econ_prog_{pid}_cost = {gen.g(pr['cost'] / 100)} }}", quick)
            buy = quick.split(f"woc_econ_prog_buy_{pid} = {{")[1].split("\n}\n")[0]
            for cond in (f"woc_econ_prog_{pid}_left < 1", f"woc_econ_prog_{pid}_cd < 1",
                         f"NOT = {{ check_variable = {{ woc_econ_treasury < woc_econ_prog_{pid}_cost }} }}"):
                self.assertIn(cond, buy)
            self.assertIn(f"set_variable = {{ var = woc_econ_prog_{pid}_left value = {gen.PROGRAM_MONTHS} }}", buy)
            self.assertIn("woc_econ_modify_treasury = yes", buy)
            for suffix in ("TEXT", "INFO", "TOOLTIP"):
                self.assertIn(f" WOC_ECON_PROG_{up}_{suffix}:0 ", yml)
        # пороги задают цвет числа в поле: три варианта текста на порог, выбирает scripted localisation по woc_econ_lt_<id>
        loc = dict(gen.scripted_texts())
        for lid, _ in gen.LIGHTS:
            cases = loc[f"GetWocEconVal{lid.capitalize()}"]
            self.assertEqual([k for _, k in cases], [f"WOC_ECON_SL_VAL_{lid.upper()}_{c}" for c in "RYG"])
            self.assertIn(f"woc_econ_lt_{lid} > {gen.frame_value(1)}", cases[0][0][0])
            self.assertIn(f"woc_econ_lt_{lid} > {gen.frame_value(0)}", cases[1][0][0])
            for c in "RYG":
                self.assertRegex(yml, rf' WOC_ECON_SL_VAL_{lid.upper()}_{c}:0 "§{c}\[\?woc_econ_\w+\|')

    def test_side_column_and_tiles_fit_the_layout(self):
        S = gen.side_layout()
        order = [S[k] for k in ("head", "p0", "gh", "g0", "fx_head", "fx0", "height")]
        self.assertEqual(order, sorted(order))
        rows = -(-len(gen.PRESETS) // gen.SIDE_COLS)
        self.assertGreaterEqual(S["gh"], S["p0"] + gen.SIDE_ROW * rows)
        self.assertGreaterEqual(S["fx_head"], S["g0"] + gen.SIDE_PROG_ROW * len(gen.PROGRAMS))
        self.assertGreaterEqual(S["height"], S["fx0"] + gen.FX_ROW * len(gen.FX_LINES))
        self.assertGreaterEqual(gen.SIDE_ROW, gen.BTN_H + 2)           # штатная кнопка не налезает на соседнюю
        self.assertGreaterEqual(gen.SIDE_PROG_ROW, gen.PROG_BTN_H + 2)
        self.assertLessEqual(gen.SIDE_BTN_X + gen.PROG_BTN_W, gen.SIDE_PROG_INFO_X)
        last_x, _ = gen.preset_pos(gen.SIDE_COLS - 1)
        self.assertGreaterEqual(gen.preset_pos(0)[0], gen.SIDE_X0)       # блок правее таблицы, не поверх неё
        self.assertLessEqual(last_x + gen.BTN_W, gen.TOTAL_W)            # сетка пресетов внутри окна
        self.assertGreaterEqual(gen.SIDE_X0, gen.PANEL_W)               # блок справа от таблицы, не поверх неё
        self.assertGreaterEqual(S["head"], gen.TILE_Y + gen.TILE_H)     # и под плитками
        self.assertLessEqual(S["height"], gen.panel_layout()["height"])  # правый блок не выше таблицы: высота окна задаётся ею
        # пять полей в ряд по центру окна, каждый из четырёх порогов цвета на своём поле
        self.assertEqual(len(gen.TILES), 5)
        self.assertGreaterEqual(gen.tile_x(0), 0)
        self.assertLessEqual(gen.tile_x(4) + gen.TILE_W, gen.TOTAL_W)
        for i in range(4):
            self.assertLessEqual(gen.tile_x(i) + gen.TILE_W, gen.tile_x(i + 1))
        self.assertLessEqual(gen.TILE_Y + gen.TILE_H, gen.BODY_Y)
        self.assertEqual(sorted(light for _, light in gen.TILES if light), sorted(lid for lid, _ in gen.LIGHTS))
        # гайд: три окна одного размера по центру экрана, кнопки внутри окна
        self.assertEqual(gen.HELP_PAGES, 3)
        self.assertLessEqual(gen.HELP_BTN_Y + gen.BTN_H, gen.HELP_WIN_H)
        self.assertLessEqual(gen.HELP_WIN_W - gen.BTN_W - 12 + gen.BTN_W, gen.HELP_WIN_W)
        self.assertLessEqual(gen.HELP_WIN_W, 1000)                       # окно гайда помещается и на экране 1280 px
        self.assertLessEqual(gen.HELP_WIN_H, 700)                        # и на экране 768 px по высоте

    def test_quick_budget_is_refreshed_for_humans_only(self):
        hand = (Path(gen.ROOT) / gen.HAND_EFFECTS).read_text(encoding="ascii")
        recalc = hand.split("woc_econ_recalc = {")[1].split("\n}\n")[0]
        human = recalc.split("limit = { is_ai = no }")[1].split("else = {")[0]
        self.assertIn("woc_econ_calc_quick = yes", human)
        self.assertNotIn("woc_econ_calc_quick", recalc.split("else = {")[1])
        monthly = hand.split("woc_econ_monthly = {")[1].split("\n}\n")[0]
        self.assertEqual(monthly.count("woc_econ_progs_month"), 1)
        self.assertIn("woc_econ_progs_month = yes", monthly.split("limit = { is_ai = no }")[1].split("# quarter")[0])
        quick = gen.gen_quick_effects()
        self.assertIn("woc_econ_calc_progs = yes", quick.split("woc_econ_calc_quick = {")[1])
        self.assertIn("woc_econ_calc_lights = yes", quick.split("woc_econ_calc_quick = {")[1])
        init = hand.split("woc_econ_init = {")[1].split("\n}\n")[0]
        for pr in gen.PROGRAMS:                                         # переменные заданы до первого пересчёта
            for k in ("left", "cd"):
                seed = f"set_variable = {{ var = woc_econ_prog_{pr['id']}_{k} value = 0 }}"
                self.assertLess(init.index(seed), init.index("woc_econ_recalc = yes"))

    def test_preset_levels_cover_every_law_and_stay_in_range(self):
        ids = [p["id"] for p in gen.PRESETS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(gen.PRESETS[0]["levels"], {law["id"]: 50 for law in gen.LAWS})     # «Balanced» = все 50
        for p in gen.PRESETS:
            self.assertEqual(set(p["levels"]), {law["id"] for law in gen.LAWS})
            for v in p["levels"].values():
                self.assertTrue(0 <= v <= 100 and v % 5 == 0, (p["id"], v))
        bal = {p["id"]: gen.preset_stats(p["levels"]) for p in gen.PRESETS}
        self.assertGreaterEqual(min(b[0] for b in bal.values()), 0)                 # в мирное время ни один пресет не уходит в дефицит
        self.assertLess(gen.preset_stats(gen.PRESETS[-1]["levels"], war=True)[0], bal["war"][0])   # на войне военная строка дороже

    # ---- версия 9: двойные кадры, минималистичная панель, гайд
    def test_every_frame_variable_holds_an_odd_value_inside_its_texture(self):
        """Состояние s занимает два соседних кадра, переменная хранит 2s+1: тогда картинка верна и при нумерации с нуля, и с единицы."""
        self.assertEqual([gen.frame_value(s) for s in range(4)], [1, 3, 5, 7])
        quick, sg, eff = gen.gen_quick_effects(), gen.gen_scripted_gui(), gen.gen_law_effects()
        hand = (Path(gen.ROOT) / gen.HAND_EFFECTS).read_text(encoding="ascii")
        values = [int(v) for v in re.findall(r"var = woc_econ_(?:lt|pl)_\w+ value = (\d+) ", quick)]
        self.assertGreater(len(values), 20)
        for v in values:
            self.assertEqual(v % 2, 1, v)
            self.assertLess(v, gen.LIGHT_FRAMES)
        for aid, _ in gen.AUTOS:                                           # галочки: исходные значения и обработчик
            self.assertIn(f"var = woc_econ_autof_{aid} value = {gen.frame_value(0)} ", hand)
        for v in re.findall(r"var = woc_econ_autof_\w+ value = (\d+) ", sg + hand):
            self.assertIn(int(v), (gen.frame_value(0), gen.frame_value(1)))
        self.assertLess(gen.frame_value(1), gen.CHECK_FRAMES)
        # заливка: min/max клампа это первый и последний нечётный кадр текстуры
        self.assertEqual(gen.FRAMES, 2 * gen.FILL_STATES)
        self.assertIn(f"min = {gen.frame_value(0)} max = {gen.frame_value(gen.FILL_STATES - 1)} }}", eff)
        self.assertEqual(gen.frame_value(gen.FILL_STATES - 1), gen.FRAMES - 1)

    def test_fill_frame_script_equals_the_state_of_the_block(self):
        """Скрипт считает clamp(2*tgt + 1 - 10b, 1, 11); это то же, что frame_value(clamp(tgt - 5b, 0, 5)) при любом черновике."""
        eff = gen.gen_law_effects()
        for b in range(gen.BLOCKS):
            v = f"woc_econ_fr_tax_{b}"
            self.assertIn(f"multiply_variable = {{ {v} = 2 }}", eff)
            self.assertIn(f"add_to_variable = {{ {v} = 1 }}", eff)
            if b:
                self.assertIn(f"subtract_from_variable = {{ {v} = {2 * b * gen.BLOCK_PCT} }}", eff)
            else:
                self.assertNotIn(f"subtract_from_variable = {{ {v} =", eff)
            for tgt in range(0, 101):
                script = min(max(2 * tgt + 1 - 2 * b * gen.BLOCK_PCT, gen.frame_value(0)), gen.frame_value(gen.FILL_STATES - 1))
                state = min(max(tgt - b * gen.BLOCK_PCT, 0), gen.FILL_STATES - 1)
                self.assertEqual(script, gen.frame_value(state), (b, tgt))
        # сумма закрашенных процентов по двадцати блокам равна черновику
        for tgt in (0, 1, 17, 50, 99, 100):
            total = sum(min(max(tgt - b * gen.BLOCK_PCT, 0), gen.BLOCK_PCT) for b in range(gen.BLOCKS))
            self.assertEqual(total, tgt)

    def test_rows_show_real_numbers_share_of_gdp_and_money_per_month(self):
        gui, yml = gen.gen_gui(), gen.gen_yml()
        panel = gui.split('name = "woc_economy_help_1"')[0]
        for law in gen.LAWS:
            lid = law["id"]
            for col in ("level", "money"):
                self.assertIn(f'name = "woc_econ_{lid}_{col}"', panel)
            self.assertNotIn(f'name = "woc_econ_{lid}_share"', panel)
            level = yml.split(f" WOC_ECON_{lid.upper()}_LEVEL_TEXT:0 ")[1].split("\n")[0]
            money = yml.split(f" WOC_ECON_{lid.upper()}_MONEY_TEXT:0 ")[1].split("\n")[0]
            self.assertIn(f"[?woc_econ_pv_share_{lid}|1]%", level)          # доля ВВП при черновике, а не абстрактный уровень 0..100
            self.assertIn(f"[?woc_econ_pv_money_{lid}|2]", money)
            self.assertNotIn("woc_econ_tgt_", level)
        # колонки не налезают друг на друга и лежат внутри таблицы
        self.assertLessEqual(gen.COL_LEVEL_X + gen.COL_LEVEL_W, gen.COL_MONEY_X)
        self.assertLessEqual(gen.COL_MONEY_X + gen.COL_MONEY_W, gen.COL_INST_X)
        self.assertLessEqual(gen.COL_INST_X + gen.COL_INST_W, gen.COL_TREND_X)
        self.assertLessEqual(gen.COL_TREND_X + gen.LIGHT_SIZE, gen.PANEL_W)
        self.assertGreaterEqual(gen.COL_LEVEL_X, gen.COL_ARR_X + 24)
        tip = yml.split(" WOC_ECON_TAX_TOOLTIP:0 ")[1].split("\n")[0]
        for needle in ("[?woc_econ_pv_money_tax|2]", "[?woc_econ_pv_share_tax|1]", "[?woc_econ_share_tax|1]", "[?woc_econ_inc_tax|2]",
                       "[?woc_econ_pct_tax|0]"):
            self.assertIn(needle, tip)
        # итог при черновике: доходы, расходы с администрацией и процентами, баланс = доходы - расходы
        calc = gen.gen_calc_effects().split("woc_econ_calc_pv = {")[1].split("\n}\n")[0]
        self.assertIn("var = woc_econ_pv_inc ", calc)
        self.assertIn("var = woc_econ_pv_exp value = woc_econ_exp_admin", calc)
        self.assertIn("woc_econ_pv_exp = woc_econ_interest", calc)
        self.assertIn("subtract_from_variable = { woc_econ_pv_balance = woc_econ_pv_exp }", calc)
        for key in ("WOC_ECON_TOTALS_TEXT", "WOC_ECON_TOTALS_TOOLTIP", "WOC_ECON_COL_SHARE", "WOC_ECON_COL_MONEY"):
            self.assertIn(f" {key}:0 ", yml)
        # ВВП страны на плитке и в подсказке открывашки
        self.assertIn('name = "woc_econ_tile_gdp_value"', panel)
        self.assertIn('text = "WOC_ECON_TILE_GDP_VALUE"', panel)
        self.assertIn("[?woc_econ_gdp|1]", yml.split(" WOC_ECON_TILE_GDP_VALUE:0 ")[1].split("\n")[0])
        self.assertIn("[?woc_econ_gdp|1]", yml.split(" WOC_ECON_OPEN_TOOLTIP:0 ")[1].split("\n")[0])
        # четыре светофора с подписью и подсказкой
        for lid, _ in gen.LIGHTS:
            for suffix in ("TEXT", "TOOLTIP"):
                self.assertIn(f" WOC_ECON_LIGHT_{lid.upper()}_{suffix}:0 ", yml)
        # у пресетов в строке нет чисел, числа в подсказке
        for p in gen.PRESETS:
            self.assertNotIn("[?", gen.preset_text(p))
            self.assertNotIn("Balance", gen.preset_text(p))
            self.assertIn("balance", gen.preset_tip(p))

    def test_color_codes_are_the_ones_found_in_the_base(self):
        """В базе есть §Y §H §R §G (и §T §g §L); §B, §C, §O в базе нет ни разу, поэтому мод их не использует."""
        yml = gen.gen_yml()
        self.assertEqual(set(re.findall(r"§(.)", yml)) - {"!"}, {"Y", "H", "R", "G"} & set(re.findall(r"§(.)", yml)))
        self.assertTrue(set(re.findall(r"§(.)", yml)) <= {"Y", "H", "R", "G", "!"})
        for law in gen.LAWS:        # названия и числа строк без радуги: один цвет текста
            for suffix in ("TEXT", "LEVEL_TEXT", "MONEY_TEXT"):
                self.assertNotIn("§", yml.split(f" WOC_ECON_{law['id'].upper()}_{suffix}:0 ")[1].split("\n")[0])

    def test_every_localisation_key_used_by_the_gui_exists(self):
        gui, yml = gen.gen_gui(), gen.gen_yml()
        keys = set(re.findall(r"^ (\S+?):0 ", yml, re.M))
        used = set(re.findall(r'"(WOC_ECON_\w+)"', gui))
        self.assertGreater(len(used), 100)
        self.assertEqual(sorted(used - keys), [])
        self.assertEqual(len(keys), len(re.findall(r"^ \S+?:0 ", yml, re.M)))        # ключи без повторов

    def test_guide_has_three_pages_with_flags_buttons_and_texts(self):
        gui, sg, yml = gen.gen_gui(), gen.gen_scripted_gui(), gen.gen_yml()
        self.assertIn('name = "woc_econ_help"', gui)
        self.assertIn("GFX_woc_help", gui)
        self.assertIn("woc_econ_help_click = {", sg)
        for n in range(1, gen.HELP_PAGES + 1):
            self.assertIn(f'name = "woc_economy_help_{n}"', gui)
            win = gui.split(f'name = "woc_economy_help_{n}"')[1].split("\n\tcontainerWindowType")[0]
            self.assertIn(f"size = {{ width = {gen.HELP_WIN_W} height = {gen.HELP_WIN_H} }}", win)
            for btn, present in (("back", n > 1), ("next", n < gen.HELP_PAGES), ("close", True)):
                self.assertEqual(f'name = "woc_econ_help_{n}_{btn}"' in gui, present, (n, btn))
                self.assertEqual(f"woc_econ_help_{n}_{btn}_click = {{" in sg, present, (n, btn))
            for suffix in ("TITLE", "TEXT"):
                self.assertIn(f" WOC_ECON_HELP_{n}_{suffix}:0 ", yml)
            block = sg.split(f"woc_economy_help_{n} = {{")[1].split("\n\t}\n")[0]
            self.assertIn(f"has_country_flag = woc_econ_help_{n}", block.split("effects")[0])
            if n > 1:       # назад: снять свой флаг, поставить флаг предыдущей страницы
                back = block.split(f"woc_econ_help_{n}_back_click")[1].split("\t\t\t}\n")[0]
                self.assertIn(f"clr_country_flag = woc_econ_help_{n}", back)
                self.assertIn(f"set_country_flag = woc_econ_help_{n - 1}", back)
            if n < gen.HELP_PAGES:
                nxt = block.split(f"woc_econ_help_{n}_next_click")[1].split("\t\t\t}\n")[0]
                self.assertIn(f"clr_country_flag = woc_econ_help_{n}", nxt)
                self.assertIn(f"set_country_flag = woc_econ_help_{n + 1}", nxt)
            close = block.split(f"woc_econ_help_{n}_close_click")[1]
            for m in range(1, gen.HELP_PAGES + 1):
                self.assertIn(f"clr_country_flag = woc_econ_help_{m}", close)
        for suffix in ("BACK", "NEXT", "CLOSE"):
            self.assertIn(f" WOC_ECON_HELP_{suffix}:0 ", yml)
        # «?» открывает страницу 1, а при открытом гайде закрывает его
        click = sg.split("woc_econ_help_click = {")[1].split("\n\t\t\t}\n")[0]
        self.assertIn("set_country_flag = woc_econ_help_1", click)
        for m in range(1, gen.HELP_PAGES + 1):
            self.assertIn(f"has_country_flag = woc_econ_help_{m}", click)
            self.assertIn(f"clr_country_flag = woc_econ_help_{m}", click)
        # «?» стоит в шапке окна бюджета, окна гайда отдельные и не скрывают таблицу
        self.assertIn("woc_econ_help_click = {", sg.split("woc_economy_panel = {")[1])
        self.assertNotIn("NOT = { has_country_flag = woc_econ_help_", sg)

    def test_guide_text_quotes_the_constants_of_the_generator(self):
        pages = gen.help_pages()
        self.assertEqual(len(pages), gen.HELP_PAGES)
        text = " ".join(t for _, t in pages)
        for needle in (f"{gen.INERTIA} points a month", f"{gen.LOCK_MONTHS} months", f"{gen.BUDGET_MONTHS} months",
                       f"{int(gen.DEBT_CAP * 100)}% of GDP", f"{int(gen.DEBT_CAP_RESERVE * 100)}%",
                       f"{gen.PRINT_LOCK} months", f"{gen.PROGRAM_MONTHS} months", f"{gen.PROGRAM_COOLDOWN}"):
            self.assertIn(needle, text)
        for title, body in pages:
            self.assertNotIn('"', title + body)                  # кавычка оборвала бы строку локализации
            self.assertLess(len(body), 2000)                     # страница в окне гайда при шрифте hoi_16mbs
        self.assertNotIn("§B", text)

    def test_guide_page_fits_the_window_by_a_conservative_estimate(self):
        """Оценка, не замер: ~9 px на знак и 18 px на строку шрифта hoi_16mbs (Гипотеза, в игре не проверено); английский и русский."""
        box = gen.HELP_BTN_Y - 46
        ru = dict(re.findall(r'^ (WOC_ECON_HELP_\d_TEXT):0 "(.*)"$', gen.gen_yml_ru(), re.M))
        self.assertEqual(len(ru), gen.HELP_PAGES)
        bodies = [("en", n, body) for n, (_, body) in enumerate(gen.help_pages(), 1)] + [("ru", n, ru[f"WOC_ECON_HELP_{n}_TEXT"]) for n in range(1, gen.HELP_PAGES + 1)]
        for lang, n, body in bodies:
            self.assertLessEqual(gen.help_lines(body) * gen.HELP_LINE_H, box, (lang, n, gen.help_lines(body), box))

    def test_events_file_is_ascii_with_tabs(self):
        raw = (Path(gen.ROOT) / gen.HAND_EVENTS).read_bytes()
        raw.decode("ascii")
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        for line in raw.decode("ascii").splitlines():
            self.assertFalse(line.startswith(" "), line)


    # ---- версия 14: тексты по состоянию и значки в тексте
    def test_scripted_texts_are_defined_used_and_localised_in_both_languages(self):
        loc = gen.gen_scripted_loc()
        defined = re.findall(r"^\tname = (\w+)$", loc, re.M)
        self.assertEqual(len(defined), len(set(defined)))
        en, ru = gen.gen_yml(), gen.gen_yml_ru()
        for yml in (en, ru):
            used = set(re.findall(r"\[(GetWocEcon\w+)\]", yml))
            self.assertEqual(used, set(defined))                      # нет ни вызова без определения, ни лишнего определения
        keys = set(re.findall(r"localization_key = (\w+)", loc))
        for yml in (en, ru):
            for key in keys:
                self.assertIn(f" {key}:0 ", yml)
        for name, cases in gen.scripted_texts():
            self.assertIsNone(cases[-1][0], name)                     # последняя запись без триггера: текст есть всегда
            self.assertTrue(all(trigger for trigger, _ in cases[:-1]), name)

    def test_text_icons_are_stock_ones_and_loaded_eagerly(self):
        gfx = (Path(gen.ROOT) / "interface/texticons.gfx").read_text(encoding="utf-8-sig", errors="replace")
        blocks = {}
        for block in re.findall(r"spriteType\s*=\s*\{(.*?)\}", gfx, re.S | re.I):
            name = re.search(r'name\s*=\s*"(\w+)"', block)
            if name:
                blocks[name[1]] = block
        for yml in (gen.gen_yml(), gen.gen_yml_ru()):
            used = set(re.findall(r"£(\w+)", yml))
            self.assertGreater(len(used), 5)
            for icon in used:
                with self.subTest(icon=icon):
                    self.assertIn(f"GFX_{icon}", blocks)          # своих значков в тексте нет
                    self.assertRegex(blocks[f"GFX_{icon}"], r"legacy_lazy_load\s*=\s*no")

    def test_program_status_text_follows_the_status_variable(self):
        """Эффект считает woc_econ_pl_<id>, текст читает его же: порядок значений готова < мало казны < работает < пауза."""
        self.assertLess(gen.frame_value(gen.PL_READY), gen.frame_value(gen.PL_SHORT))
        self.assertLess(gen.frame_value(gen.PL_SHORT), gen.frame_value(gen.PL_WORKING))
        self.assertLess(gen.frame_value(gen.PL_WORKING), gen.frame_value(gen.PL_PAUSE))
        texts = dict(gen.scripted_texts())
        for pr in gen.PROGRAMS:
            pid, up = pr["id"], pr["id"].upper()
            cases = texts[f"GetWocEconProg{pid.capitalize()}Status"]
            self.assertEqual([k for _, k in cases], [f"WOC_ECON_SL_{up}_{k}" for k in ("PAUSE", "WORKING", "SHORT", "READY")])
            limits = [int(t[0].split("> ")[1].split()[0]) for t, _ in cases[:-1]]
            self.assertEqual(limits, [gen.frame_value(s) for s in (gen.PL_WORKING, gen.PL_SHORT, gen.PL_READY)])

    def test_buttons_highlight_and_click(self):
        gfx = gen.gen_gfx()
        for name, _, _, button in gen.sprites():
            block = gfx.split(f'name = "{name}"')[1].split("\n\t}")[0]
            self.assertEqual(f'effectFile = "{gen.BUTTON_FX}"' in block, button, name)
        # сам .lua лежит в ванильных файлах (в gfx/FX репозитория его нет): тем же эффектом пользуются другие кнопки мода
        others = [f for f in (Path(gen.ROOT) / "interface").glob("*.gfx") if f.name != "woc_economy.gfx"]
        self.assertTrue(any(gen.BUTTON_FX in f.read_text(encoding="utf-8-sig", errors="replace") for f in others))
        gui = gen.gen_gui()
        for block in re.findall(r"buttonType = \{(.*?)\n\t\t\}", gui, re.S):
            name = re.search(r'name = "(\w+)"', block)[1]
            if "_z_" not in name and not name.endswith("_trend_hit"):
                self.assertIn("clicksound = ", block, name)

    # ---- версия 10: институты и упрощённый интерфейс
    def test_institutions_are_the_four_budget_lines_and_use_the_effect_level(self):
        self.assertEqual([law["id"] for law in gen.inst_laws()], ["social", "health", "edu", "police"])
        self.assertEqual(gen.INST_MAX // gen.INST_LEVEL, 5)                  # пять уровней, как институты Victoria 3 (Внешнее)
        self.assertLess(gen.INST_DOWN, gen.INST_UP)                          # падает медленнее, чем растёт
        calc = gen.gen_calc_effects()
        cur = calc.split("woc_econ_calc_cur = {")[1].split("\n}\n")[0]
        pv = calc.split("woc_econ_calc_pv = {")[1].split("\n}\n")[0]
        mods = calc.split("woc_econ_calc_mods = {")[1].split("\n}\n")[0]
        for law in gen.inst_laws():
            lid = law["id"]
            if law["growth"]:
                self.assertIn(f"t_g_{lid} = woc_econ_eff_{lid} }}", cur)
                self.assertIn(f"t_g_{lid} = woc_econ_effp_{lid} }}", pv)
                self.assertNotIn(f"t_g_{lid} = woc_econ_pct_{lid} }}", cur)
            for key in law["mods"]:
                self.assertIn(f"= woc_econ_eff_{lid} }}", mods)
            self.assertNotIn(f"woc_econ_pct_{lid} }}", mods)              # модификаторы не читают процент бюджета
            self.assertIn(f"woc_econ_{lid}_trend = {{\n\t\t\t\tframe = woc_econ_tr_{lid}\n", gen.gen_scripted_gui())
        # деньги (доля ВВП) по-прежнему считаются по проценту бюджета, это поток
        self.assertIn("var = woc_econ_share_social value = woc_econ_pct_social", cur)

    def test_institution_effects_define_init_step_add_cap_and_derived_values(self):
        inst = gen.gen_inst_effects()
        for name in ("woc_econ_inst_init", "woc_econ_inst_month", "woc_econ_inst_preview", "woc_econ_inst_refresh", "woc_econ_cap_add"):
            self.assertIn(f"{name} = {{", inst)
        for law in gen.inst_laws():
            lid = law["id"]
            for name in ("derive", "preview", "step", "add"):
                self.assertIn(f"woc_econ_inst_{name}_{lid} = {{", inst)
            step = inst.split(f"woc_econ_inst_step_{lid} = {{")[1].split("\n}\n")[0]
            self.assertIn(f"clamp_temp_variable = {{ var = t_d min = -{gen.INST_DOWN} max = {gen.INST_UP} }}", step)
            self.assertIn("check_variable = { t_T > woc_econ_cap }", step)             # цель не выше потолка
            add = inst.split(f"woc_econ_inst_add_{lid} = {{")[1].split("\n}\n")[0]
            self.assertIn(f"clamp_variable = {{ var = woc_econ_stk_{lid} min = 0 max = {gen.INST_MAX} }}", add)
            self.assertIn(f"check_variable = {{ woc_econ_stk_{lid} > woc_econ_cap }}", add)
            self.assertIn("woc_econ_init = yes", add)                                  # ИИ получает переменные при первом вызове
            derive = inst.split(f"woc_econ_inst_derive_{lid} = {{")[1].split("\n}\n")[0]
            for v in ("tstk", "eff", "il", "tr"):
                self.assertIn(f"var = woc_econ_{v}_{lid} value", derive)
            # уровень 0..5 задаётся пятью порогами, значок тренда нечётным кадром
            self.assertEqual(derive.count(f"set_variable = {{ var = woc_econ_il_{lid} value = "), 1 + gen.INST_MAX // gen.INST_LEVEL)
            for st in (gen.TREND_FLAT, gen.TREND_UP, gen.TREND_DOWN):
                self.assertIn(f"var = woc_econ_tr_{lid} value = {gen.frame_value(st)} }}", derive)
        cap_add = inst.split("woc_econ_cap_add = {")[1].split("\n}\n")[0]
        self.assertIn(f"clamp_variable = {{ var = woc_econ_cap min = 0 max = {gen.INST_MAX} }}", cap_add)
        # рукописный файл: запас двигается только у игрока, инициализация только у игрока
        hand = (Path(gen.ROOT) / gen.HAND_EFFECTS).read_text(encoding="ascii")
        self.assertIn("woc_econ_inst_month = yes", hand.split("woc_econ_monthly = {")[1].split("# quarter")[0])
        monthly_human = hand.split("woc_econ_monthly = {")[1].split("# quarter")[0].split("limit = { is_ai = no }")[1]
        self.assertIn("woc_econ_inst_month = yes", monthly_human)
        init = hand.split("woc_econ_init = {")[1].split("\n}\n")[0]
        self.assertIn("limit = { is_ai = no }\n\t\t\twoc_econ_inst_init = yes", init)

    def test_tier_tags_exist_are_unique_and_the_stock_fits_the_cap(self):
        seen = {}
        files = {f.split(" - ")[0] for f in __import__("os").listdir(Path(gen.ROOT) / "history" / "countries")}
        for tier in gen.INST_TIERS + [gen.INST_DEFAULT]:
            self.assertLessEqual(tier["e"], tier["cap"])
            self.assertLessEqual(tier["cap"], gen.INST_MAX)
            for tag in tier["tags"]:
                with self.subTest(tag=tag):
                    self.assertIn(tag, files)                       # теги ярусов есть в history/countries
                    self.assertNotIn(tag, seen)
                    seen[tag] = tier["id"]
        # ярусы упорядочены: богаче, значит выше ожидаемый запас и потолок
        order = [t for t in gen.INST_TIERS] + [gen.INST_DEFAULT]
        self.assertEqual(sorted(order, key=lambda t: -t["e"]), [order[0], order[1], gen.INST_DEFAULT, order[2]])

    def test_interface_uses_stock_buttons_and_every_element_has_a_tooltip_or_a_label(self):
        gui, gfx, yml = gen.gen_gui(), gen.gen_gfx(), gen.gen_yml()
        self.assertNotIn("GFX_button_148x34", gui)
        for sprite in ("GFX_woc_hit_wide", "GFX_woc_hit_small", "GFX_woc_trend"):
            self.assertIn(f'name = "{sprite}"', gfx)
        for gone in ("GFX_woc_btn", "GFX_woc_ico", "GFX_woc_tile", "GFX_woc_sec", "GFX_woc_light"):
            self.assertNotIn(gone, gui + gfx)
        self.assertRegex(gfx, rf'name = "GFX_woc_trend"\s*texturefile = "[^"]+"\s*noOfFrames = {gen.TREND_FRAMES}\n')
        def tga_size(rel):
            head = (Path(gen.ROOT) / rel).read_bytes()[:18]
            return struct.unpack("<HH", head[12:16])
        self.assertEqual(tga_size("gfx/interface/woc_economy/trend.tga"), (gen.LIGHT_SIZE * gen.TREND_FRAMES, gen.LIGHT_SIZE))
        self.assertEqual(tga_size("gfx/interface/woc_economy/hit_wide.tga"), (gen.AUTO_HIT_W, gen.AUTO_HIT_H))
        # у каждой кнопки панели есть подсказка (кнопки окна гайда и «Back/Next/Close» подписаны текстом)
        for m in re.finditer(r'buttonType = \{(.*?)\n\t\t\}', gui, re.S):
            body = m.group(1)
            name = re.search(r'name = "(\w+)"', body).group(1)
            if "_help_" in name and name != "woc_econ_help":
                continue
            with self.subTest(button=name):
                self.assertIn("pdx_tooltip", body)
        for key in re.findall(r'pdx_tooltip = "(\w+)"', gui):
            self.assertIn(f" {key}:0 ", yml)
        # у институтов в строке уровень «L» и значок тренда, текст и подсказка есть
        for law in gen.inst_laws():
            up = law["id"].upper()
            for suffix in ("INST_TEXT", "INST_TOOLTIP"):
                self.assertIn(f" WOC_ECON_{up}_{suffix}:0 ", yml)
            self.assertIn(f'name = "woc_econ_{law["id"]}_trend"', gui)
        # автопилот: чекбокс, подпись и прозрачная кнопка лежат в одной ячейке, кнопка последней (сверху)
        for aid, _ in gen.AUTOS:
            at = [gui.index(f'name = "woc_econ_auto_{aid}{suf}"') for suf in ("_box", "_label", "")]
            self.assertEqual(at, sorted(at))
        # колонка института не выходит за панель и не налезает на процент
        self.assertLessEqual(gen.COL_LEVEL_X + gen.COL_LEVEL_W, gen.COL_INST_X)
        self.assertLessEqual(gen.COL_INST_X + gen.COL_INST_W, gen.COL_TREND_X)
        self.assertLessEqual(gen.COL_TREND_X + gen.LIGHT_SIZE, gen.PANEL_W)
        # кнопки Apply/Reset/Print и ставка ЦБ в одной строке, по порядку и внутри панели
        self.assertLessEqual(gen.APPLY_X + gen.APPLY_W, gen.RESET_X)
        self.assertLessEqual(gen.RESET_X + gen.RESET_W, gen.PRINT_X)
        self.assertLessEqual(gen.PRINT_X + gen.PRINT_W, gen.RATE_X0)
        x = {n: int(re.search(rf'name = "woc_econ_{n}"\s*(?:spriteType = "\w+"\s*)?position = {{ x = (\d+)', gui)[1])
             for n in ("rate_label", "rate_minus", "rate_value", "rate_plus")}
        self.assertLessEqual(x["rate_label"] + 90, x["rate_minus"])
        self.assertLessEqual(x["rate_minus"] + gen.ARROW_W, x["rate_value"])
        self.assertLessEqual(x["rate_value"] + 56, x["rate_plus"])
        self.assertLessEqual(x["rate_plus"] + gen.ARROW_W, gen.PANEL_W)

    def test_guide_mentions_the_institutions_with_the_generator_numbers(self):
        page1 = gen.help_pages()[0][1]
        self.assertIn("institutions", page1)
        self.assertIn(str(gen.INST_UP), page1)
        self.assertIn(str(gen.INST_DOWN), page1)
        self.assertIn(str(gen.INST_MAX), page1)


    # ---- версия 10: одно окно и русская локализация
    def test_one_movable_window_with_an_opener_button_and_movable_guide_windows(self):
        gui, sg = gen.gen_gui(), gen.gen_scripted_gui()
        windows = re.findall(r'^\tcontainerWindowType = \{\s*name = "(\w+)"', gui, re.M)   # вложенные панели не окна
        self.assertEqual(windows, ["woc_economy_open", "woc_economy_panel"] + [f"woc_economy_help_{n}" for n in range(1, gen.HELP_PAGES + 1)])
        opener = gui.split('name = "woc_economy_open"')[1].split('name = "woc_economy_panel"')[0]
        body = gui.split('name = "woc_economy_panel"')[1].split('name = "woc_economy_help_1"')[0]
        self.assertIn("orientation = lower_right", opener)
        self.assertIn(f"position = {{ x = {gen.OPEN_X} y = {gen.OPEN_Y} }}", opener)
        self.assertNotIn("moveable", opener)
        self.assertLess(gen.OPEN_X, 0)
        self.assertLess(gen.OPEN_Y, 0)
        self.assertIn(f"position = {{ x = {gen.HEAD_X} y = {gen.HEAD_Y} }}", body)
        self.assertIn(f"size = {{ width = {gen.TOTAL_W} height = {gen.panel_layout()['height']} }}", body)
        self.assertIn("moveable = yes", body)                              # одно окно перетаскивается целиком
        for n in range(1, gen.HELP_PAGES + 1):
            page = gui.split(f'name = "woc_economy_help_{n}"')[1].split("containerWindowType")[0]
            self.assertIn("moveable = yes", page)
            self.assertIn("orientation = center", page)
        # шапка, таблица, итог, правый блок и закрытие лежат в одном окне
        for name in ("woc_econ_bar_text", "woc_econ_effects", "woc_econ_help", "woc_econ_status", "woc_econ_close",
                     "woc_econ_totals", "woc_econ_preset_bal", "woc_econ_prog_ind", "woc_econ_apply", "woc_econ_auto_tax",
                     "woc_econ_side_title"):
            self.assertIn(f'name = "{name}"', body)
        self.assertNotIn("woc_econ_toggle", gui)
        # скобки сбалансированы, окна закрываются на нулевом уровне вложенности
        self.assertEqual(gui.count("{"), gui.count("}"))
        depth = 0
        for line in gui.split("\n"):
            depth += line.count("{") - line.count("}")
            self.assertGreaterEqual(depth, 1 if line.startswith("\t") else 0)
            if line == "\t}":
                self.assertEqual(depth, 1)
        self.assertEqual(depth, 0)
        # открывашка видна всегда и переключает флаг; окно видно по флагу; закрытие снимает флаг панели и страниц гайда
        opener_sg = sg.split("woc_economy_open = {")[1].split("woc_economy_panel = {")[0]
        self.assertIn("always = yes", opener_sg)
        self.assertIn("woc_econ_open_click = {", opener_sg)
        self.assertIn("set_country_flag = woc_econ_panel_open", opener_sg)
        panel_sg = sg.split("woc_economy_panel = {")[1]
        self.assertIn("has_country_flag = woc_econ_panel_open", panel_sg.split("properties")[0])
        close = panel_sg.split("woc_econ_close_click = {")[1].split("\n\t\t\t}\n")[0]
        self.assertIn("clr_country_flag = woc_econ_panel_open", close)
        for m in range(1, gen.HELP_PAGES + 1):
            self.assertIn(f"clr_country_flag = woc_econ_help_{m}", close)

    # ---- версия 11: ВВП по странам
    def test_gdp_table_tags_exist_in_the_mod_and_match_the_country_file_names(self):
        d = gen._load_gdp_data()
        names = {f[:3]: f[6:-4] for f in (p.name for p in (Path(gen.ROOT) / "history" / "countries").iterdir())}
        aliases = {"CHI": "China", "COG": "Congo", "DAH": "Dahomey", "ENG": "Britain", "HOL": "Holland", "KOR": "Korea",
                   "PER": "Persia", "SIA": "Siam", "TAH": "Tahiti", "USA": "USA", "VOL": "Upper Volta"}
        for tag, (value, src, country) in d.GDP_1988.items():
            with self.subTest(tag=tag):
                self.assertIn(tag, names, "тега нет в history/countries")
                self.assertIn(src, ("imf", "cia", "wb"))
                self.assertGreater(value, 0)
                expect = aliases.get(tag, country).lower().split()[0][:4]
                self.assertIn(expect, names[tag].lower(), (tag, country, names[tag]))
        for tag in d.GDP_MISSING:
            self.assertIn(tag, names)
            self.assertNotIn(tag, d.GDP_1988)
        # здравый смысл порядка величин на 1988 год
        v = {t: x[0] for t, x in d.GDP_1988.items()}
        self.assertGreater(v["USA"], v["SOV"])
        self.assertGreater(v["SOV"], v["JAP"])
        self.assertGreater(v["JAP"], v["PRC"])
        self.assertGreater(v["JAP"], v["GER"])
        self.assertGreater(v["GER"], v["FRA"])
        self.assertGreater(v["ENG"], v["SPR"])

    def test_gdp_seed_effect_sets_every_tag_once_and_keeps_the_floor(self):
        d = gen._load_gdp_data()
        text = gen.gen_gdp_effects().split("# GDP and buildings")[0]
        for tag, (value, _, _) in d.GDP_1988.items():
            self.assertEqual(text.count(f"original_tag = {tag} }}"), 1, tag)
            self.assertIn(f"original_tag = {tag} }} set_variable = {{ var = woc_econ_gdp value = {gen.g(max(value, d.GDP_FLOOR))} }}", text)
        self.assertEqual(text.count("else_if = {"), len(d.GDP_1988) - 1)
        self.assertEqual(text.count("\n\tif = {"), 1)
        self.assertGreaterEqual(min(float(m) for m in re.findall(r"value = ([\d.]+) }", text)), d.GDP_FLOOR)
        hand = (Path(gen.ROOT) / gen.HAND_EFFECTS).read_text(encoding="ascii")
        init = hand.split("woc_econ_init = {")[1]
        self.assertLess(init.index("var = woc_econ_gdp value = 100"), init.index("woc_econ_seed_gdp = yes"))

    def test_gdp_follows_factories_by_their_change_and_not_by_their_count(self):
        """Версия 13: ВВП двигает изменение числа фабрик за месяц; число на старте ни на что не влияет."""
        c = sim.C(4.1, ai=False)
        c.gdp, c.fac = 1000.0, 100.0
        c.fcap = c.fac
        c.gdp_buildings()
        self.assertEqual(c.gdp, 1000.0)                       # ничего не менялось
        c.fac = 110.0                              # +10% фабрик
        c.gdp_buildings()
        self.assertAlmostEqual(c.gdp, 1000 * (1 + 0.3 * 10 / 110), delta=0.01)   # около +2,7%
        c.fac = 100.0                              # потеряли обратно
        before = c.gdp
        c.gdp_buildings()
        self.assertLess(c.gdp, before)
        self.assertAlmostEqual(c.gdp, 1000, delta=15)
        # малая страна: одна фабрика не даёт десятков процентов
        t = sim.C(4.1, ai=False)
        t.gdp, t.fac = 20.0, 2.0
        t.fcap = t.fac
        t.fac = 3.0
        t.gdp_buildings()
        self.assertLess(t.gdp / 20.0, 1.03)
        # захват огромной промышленности и потеря всей: не больше FAC_MAX_SHARE ВВП в месяц, значения в диапазоне переменной
        peak = [0.0]
        real_t = sim.T

        def watching(x):
            peak[0] = max(peak[0], abs(x))
            return real_t(x)

        big = sim.C(4.1, ai=False)
        big.gdp, big.fac = 5236.0, 400.0
        big.fcap = big.fac
        sim.T = watching
        try:
            big.fac = 4000.0
            big.gdp_buildings()
            gain = big.gdp / 5236.0
            big.fac = 0.0
            big.gdp_buildings()
        finally:
            sim.T = real_t
        self.assertLessEqual(gain, 1 + gen.FAC_MAX_SHARE + 1e-9)
        self.assertLess(peak[0], 2_000_000)

    def test_factory_effects_match_the_model_and_have_no_state_loops(self):
        eff = gen.gen_gdp_effects().split("# GDP and buildings")[1]
        for needle in ("set_temp_variable = { t_cd = num_of_controlled_factories }",
                       f"multiply_temp_variable = {{ t_cd = {gen.g(gen.FAC_ELASTICITY)} }}",
                       f"add_to_temp_variable = {{ t_cn = {gen.g(gen.FAC_SMOOTH)} }}",
                       f"multiply_temp_variable = {{ t_cl = {gen.g(gen.FAC_MAX_SHARE)} }}",
                       f"min = -{gen.g(gen.FAC_MAX_DELTA)} max = {gen.g(gen.FAC_MAX_DELTA)}",
                       "set_variable = { var = woc_econ_fac value = num_of_controlled_factories }"):
            self.assertIn(needle, eff)
        self.assertNotIn("every_owned_state", eff)
        self.assertNotIn("every_state", eff)
        self.assertNotIn("num_of_civilian_factories", eff)   # он, вероятно, зависит от торговли
        hand = (Path(gen.ROOT) / gen.HAND_EFFECTS).read_text(encoding="ascii")
        init = hand.split("woc_econ_init = {")[1].split("\n}\n")[0]
        self.assertIn("set_variable = { var = woc_econ_fac value = num_of_controlled_factories }", init)
        monthly = hand.split("woc_econ_monthly = {")[1].split("\n}\n")[0]
        self.assertLess(monthly.index("woc_econ_gdp = t_d"), monthly.index("woc_econ_gdp_buildings = yes"))
        self.assertLess(monthly.index("woc_econ_gdp_buildings = yes"), monthly.index("woc_econ_settle = yes"))
        for key in ("woc_econ_fac", "woc_econ_bld_gain"):
            self.assertIn(key, gen.gen_yml())
            self.assertIn(key, gen.gen_yml_ru())

    def test_institution_cap_is_written_only_by_the_institutions(self):
        """v12 писала в woc_econ_cap число фабрик: институты считали себя уже заведёнными, а число фабрик становилось потолком."""
        writes = re.compile(r"(?:(?:set|clamp)_variable = \{ var =|add_to_variable = \{) woc_econ_cap\b")
        folder = Path(gen.ROOT) / "common/scripted_effects"
        owners = {p.name for p in folder.glob("woc_economy_*.txt") if writes.search(p.read_text(encoding="utf-8-sig"))}
        self.assertEqual(owners, {"woc_economy_inst_effects.txt"})

    def test_ai_majors_get_the_lite_modifiers_from_the_first_day(self):
        hand = (Path(gen.ROOT) / gen.HAND_EFFECTS).read_text(encoding="ascii")
        setup = hand.split("woc_econ_mod_setup = {")[1].split("\n}\n")[0]
        self.assertRegex(setup, r"limit = \{ is_ai = no \}\s*woc_econ_calc_mods = yes\s*\}\s*else = \{\s*woc_econ_calc_mods_lite = yes")

    def test_budget_ratios_do_not_depend_on_the_size_of_gdp(self):
        """Бюджет считается долями ВВП: у страны с ВВП 5236 млрд и с ВВП 100 млрд доли и динамика долга те же (с точностью округления)."""
        small, big = sim.C(4.1, ai=False), sim.C(4.1, ai=False)
        big.gdp = 5236.0
        big.recalc()
        peak = [0.0]
        real_t = sim.T

        def watching(x):
            peak[0] = max(peak[0], abs(x))
            return real_t(x)

        sim.T = watching
        try:
            for c in (small, big):
                for _ in range(120):
                    c.month()
        finally:
            sim.T = real_t
        self.assertAlmostEqual(small.balance / small.gdp, big.balance / big.gdp, delta=0.0005)
        self.assertAlmostEqual(small.dr, big.dr, delta=0.02)
        self.assertAlmostEqual(small.growth_year, big.growth_year, delta=0.05)
        # промежуточные значения (в модели каждое проходит через T) помещаются в диапазон переменной около 2,1 млн
        self.assertLess(peak[0], 2_000_000)

    def test_russian_localisation_has_the_same_keys_placeholders_and_colours(self):
        def load(text):
            return dict(re.findall(r'^ (\S+?):0 "(.*)"$', text, re.M))
        en, ru = load(gen.gen_yml()), load(gen.gen_yml_ru())
        self.assertEqual(set(en), set(ru))
        self.assertTrue(gen.gen_yml_ru().startswith("l_russian:\n"))
        for k in en:
            with self.subTest(key=k):
                self.assertEqual(sorted(re.findall(r"\[\?[^\]]+\]", en[k])), sorted(re.findall(r"\[\?[^\]]+\]", ru[k])))
                for rx in (r"\[Get\w+\]", r"£\w+"):              # те же тексты по состоянию и те же значки
                    self.assertEqual(sorted(re.findall(rx, en[k])), sorted(re.findall(rx, ru[k])))
                self.assertEqual(en[k].count("§"), ru[k].count("§"))
                self.assertEqual(en[k].count("\\n"), ru[k].count("\\n"))
                self.assertEqual(re.findall(r"§(.)", en[k]), re.findall(r"§(.)", ru[k]))
                self.assertNotIn('"', ru[k])
        # текст действительно русский
        for k in ("WOC_ECON_APPLY_TEXT", "WOC_ECON_HELP_1_TEXT", "WOC_ECON_TAX_TOOLTIP", "woc_econ.1.d"):
            self.assertRegex(ru[k], "[А-Яа-я]{4}")
        # подписи кнопок и чекбоксов короткие: кнопка 90 px, подпись чекбокса около 114 px (Гипотеза: ~8 px на знак)
        for p in gen.PRESETS:
            self.assertLessEqual(len(re.sub(r"§.", "", ru[f"WOC_ECON_PRESET_{p['id'].upper()}_TEXT"])), 11)
        for aid, _ in gen.AUTOS:
            self.assertLessEqual(len(ru[f"WOC_ECON_AUTO_{aid.upper()}_TEXT"]), 15)
        for pr in gen.PROGRAMS:
            self.assertLessEqual(len(ru[f"WOC_ECON_PROG_{pr['id'].upper()}_TEXT"]), 11)
        for key in ("APPLY", "RESET", "PRINT"):
            self.assertLessEqual(len(ru[f"WOC_ECON_{key}_TEXT"]), 10)

    def test_russian_file_follows_the_format_rules(self):
        raw = (Path(gen.ROOT) / "localisation/russian/woc_economy_l_russian.yml").read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbfl_russian:\n"))      # BOM и первая строка
        self.assertNotIn(b"\r", raw)
        text = raw.decode("utf-8")
        for line in text.split("\n")[1:]:
            if line:
                self.assertRegex(line, r'^ \S+:0 ".*"$')
        # числа и склонения: единицы, 2-4 и 5+, дробные
        ru = __import__("importlib").util.spec_from_file_location("woc_economy_ru", Path(gen.ROOT) / "tools" / "woc_economy_ru.py")
        mod = __import__("importlib").util.module_from_spec(ru)
        ru.loader.exec_module(mod)
        self.assertEqual([mod.pl(n, "пункт", "пункта", "пунктов") for n in (1, 2, 5, 11, 12, 21, 22, 25)],
                         ["пункт", "пункта", "пунктов", "пунктов", "пунктов", "пункт", "пункта", "пунктов"])
        self.assertEqual(mod.pl(0.5, "пункт", "пункта", "пунктов"), "пункта")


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
                    if law.get("inst"):
                        # версия 10: рост и модификаторы идут от запаса: ставим запас, дающий уровень эффектов level
                        c.stk[law["id"]] = c.E[law["id"]] + (level - 50) * gen.INST_SLOPE
                    c.recalc()
                    sign = 1 if law["kind"] == "income" else -1
                    money = sign * (level - 50) * law["span"] / 100 * (c.gdp / 12) / 100
                    self.assertAlmostEqual(c.balance - base.balance, money, delta=0.01)       # деньги всегда по проценту бюджета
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


    # ---- версия 8: связи с игрой, программы, пресеты, светофоры
    def test_factory_output_follows_gdp_growth_and_is_capped(self):
        c = sim.C(4.1, ai=False)
        self.assertEqual(c.m["out"], 0)                              # все уровни 50: рост равен базовому
        c.pct_invest = 100.0
        c.recalc()
        grow = c.growth_year - gen.GROWTH_BASE
        self.assertGreater(grow, 1.4)
        self.assertAlmostEqual(c.m["out"], grow * gen.OUT_PER_GROWTH, delta=0.01)
        c.cycle = -40.0                                              # немыслимый спад: вклад ограничен
        c.recalc()
        self.assertEqual(c.m["out"], -gen.OUT_CAP)
        c.cycle = 40.0
        c.recalc()
        self.assertEqual(c.m["out"], gen.OUT_CAP)

    def test_deficit_spending_and_inflation_cost_factory_output_too(self):
        c = sim.C(4.1, ai=False)
        c.infl = c.infl_base + gen.INFL_FREE + 10
        c.recalc()
        self.assertAlmostEqual(c.m["out"], -10 * gen.INFL_GROWTH_PENALTY * gen.OUT_PER_GROWTH, delta=0.01)

    def test_inflation_and_default_cut_political_power(self):
        c = sim.C(4.1, ai=False)
        c.infl = c.infl_base + gen.INFL_FREE + 10
        c.recalc()
        self.assertAlmostEqual(c.m["pp"], -10 * gen.PP_INFL, places=2)
        c.infl = c.infl_base
        c.default_q = 3
        c.recalc()
        self.assertEqual(c.m["pp"], gen.DEFAULT_PENALTY["pp"])

    def test_program_costs_the_treasury_works_twelve_months_then_pauses(self):
        c = sim.C(4.1, ai=False)
        c.treasury = 10.0
        c.recalc()
        cost = c.prog_cost["ind"]
        self.assertAlmostEqual(cost, c.gdp * 0.015, places=2)
        self.assertEqual(c.pl["ind"], 0)
        self.assertEqual(c.m["eff"], 0)
        self.assertTrue(c.buy("ind"))
        self.assertAlmostEqual(c.treasury, 10.0 - cost, places=2)
        self.assertEqual((c.pl["ind"], c.m["eff"]), (3, 10))
        self.assertAlmostEqual(c.m["out"], 2.0, places=2)
        self.assertFalse(c.buy("ind"))                               # уже работает: второй раз не списывает
        self.assertAlmostEqual(c.treasury, 10.0 - cost, places=2)
        for _ in range(gen.PROGRAM_MONTHS - 1):
            c.month()
            self.assertEqual(c.m["eff"], 10)                         # действует все PROGRAM_MONTHS месяцев
        c.month()
        self.assertEqual((c.m["eff"], c.prog_left["ind"], c.prog_cd["ind"], c.pl["ind"]), (0, 0, gen.PROGRAM_COOLDOWN, 4))
        self.assertFalse(c.buy("ind"))                               # пауза
        for _ in range(gen.PROGRAM_COOLDOWN - 1):
            c.month()
            self.assertEqual(c.pl["ind"], 4)
        c.month()
        self.assertEqual((c.prog_cd["ind"], c.pl["ind"]), (0, 0))
        self.assertTrue(c.buy("ind"))                                # после паузы можно снова

    def test_every_program_gives_exactly_its_modifiers(self):
        for pr in gen.PROGRAMS:
            with self.subTest(program=pr["id"]):
                c = sim.C(4.1, ai=False)
                c.treasury = 50.0
                c.recalc()
                before = dict(c.m)
                self.assertTrue(c.buy(pr["id"]))
                for key in c.m:
                    self.assertAlmostEqual(c.m[key] - before[key], pr["mods"].get(key, 0), places=2, msg=key)

    def test_a_country_in_debt_cannot_buy_a_program(self):
        c = sim.C(4.1, ai=False)
        c.debt, c.treasury = 2.0, 0.0
        c.recalc()
        self.assertEqual(c.pl["ind"], 1)
        self.assertFalse(c.buy("ind"))
        for _ in range(60):
            c.month()
            if c.debt > 0:
                self.assertNotEqual(c.pl["ind"], 0)                   # пока есть долг, казна пуста: программа не готова
        self.assertEqual(c.debt, 0)
        self.assertEqual(c.pl["ind"], 0)
        self.assertTrue(c.buy("ind"))

    def test_the_status_light_shows_poor_ready_working_and_pause(self):
        c = sim.C(4.1, ai=False)
        c.recalc()
        self.assertEqual({k: v for k, v in c.pl.items()}, {pr["id"]: 1 for pr in gen.PROGRAMS})     # казна пуста
        c.treasury = c.prog_cost["rsc"]                                # ровно цена: хватает (не «меньше»)
        c.recalc()
        self.assertEqual(c.pl["rsc"], 0)
        self.assertTrue(c.buy("rsc"))
        self.assertEqual(c.treasury, 0)
        self.assertEqual(c.pl["rsc"], 3)

    def test_programs_do_nothing_for_ai_and_ai_program_keys_stay_zero(self):
        ai = sim.C(4.1)
        self.assertEqual([ai.m[k] for k in gen.PROGRAM_KEYS], [0, 0, 0])
        ai.prog_left["ind"] = 5                                      # даже устаревшее значение не попадает в модификатор ИИ
        ai.recalc()
        self.assertEqual([ai.m[k] for k in gen.PROGRAM_KEYS], [0, 0, 0])
        self.assertEqual(ai.m["out"], 0)

    def test_ai_light_modifiers_match_the_full_ones_for_the_new_hooks(self):
        class FullAI(sim.C):
            def laws(self):
                return sim.LAWS
        light = self.run_months(sim.C(4.1, debt_cap=gen.DEBT_CAP_RESERVE), 240)
        full = self.run_months(FullAI(4.1, debt_cap=gen.DEBT_CAP_RESERVE), 240)
        for key in ("out", "pp"):
            self.assertLess(abs(light.m[key] - full.m[key]), 0.3, key)

    def test_modifier_values_stay_sane_with_every_program_running(self):
        for level in (0.0, 100.0):
            c = sim.C(4.1, ai=False)
            for k in sim.LAWS:
                setattr(c, "pct_" + k, level)
            for pid in sim.PROGS:
                c.prog_left[pid] = gen.PROGRAM_MONTHS
            c.recalc()
            for key in c.m:
                self.assertLessEqual(abs(c.m[key]), 25, (key, level))

    def test_presets_fill_only_the_draft_apply_makes_them_the_goal_and_the_tooltip_numbers_match(self):
        for p in gen.PRESETS:
            with self.subTest(preset=p["id"]):
                c = sim.C(4.1, ai=False)
                before = {k: c.lvl("goal_", k) for k in sim.LAWS}
                c.preset(p["id"])
                for k, v in p["levels"].items():
                    self.assertEqual(c.lvl("tgt_", k), v)
                    self.assertEqual(c.lvl("goal_", k), before[k])    # только черновик
                c.apply()
                for k, v in p["levels"].items():
                    self.assertEqual(c.lvl("goal_", k), v)
                same = all(v == 50 for v in p["levels"].values())     # «Balanced» при уровнях 50 ничего не меняет
                self.assertEqual(c.apply_cd, 0 if same else gen.LOCK_MONTHS)         # замок как после ручного «Применить»
                self.run_months(c, 8)                                 # уровни в силе дошли до цели
                # институты идут годами: в подсказке пресета числа «когда институты догнали». Страна с E=2500 и потолком 5000,
                # где цель не упирается ни в потолок, ни в 0/5000: eff = уровень бюджета
                for k in sim.INSTS:
                    c.cap, c.E[k] = 5000.0, 2500.0
                    c.stk[k] = c.target(k, c.lvl("pct_", k))
                c.recalc()
                bal, growth, mods = gen.preset_stats(p["levels"])
                self.assertAlmostEqual(c.balance * 1200 / c.gdp, bal, delta=0.15)
                self.assertAlmostEqual(c.growth_year, growth, delta=0.1)
                for key, v in mods.items():
                    if key != "out":
                        self.assertAlmostEqual(c.m[key], v, delta=0.15, msg=key)

    # ---- версия 10: институты
    def human(self, tier="mid", **kw):
        return sim.C(3.0, ai=False, tier=tier, **kw)

    def test_institutions_start_at_the_expected_stock_with_no_bonus_and_no_penalty(self):
        for tier in ("rich", "adv", "mid", "poor"):
            with self.subTest(tier=tier):
                c = self.human(tier)
                for k in sim.INSTS:
                    self.assertEqual(c.stk[k], c.E[k])
                    self.assertEqual(c.eff(k), 50)
                self.run_months(c, 120)                                   # бюджет 50% держит запас на месте
                for k in sim.INSTS:
                    self.assertEqual(c.stk[k], c.E[k])
                self.assertEqual(c.m["stab"], 0)
                self.assertEqual(c.m["res"], 0)

    def test_stock_moves_slowly_stays_within_zero_and_cap_and_never_jumps(self):
        c = self.human("poor")
        for k in sim.INSTS:
            setattr(c, "goal_" + k, 100)
        prev = dict(c.stk)
        for m in range(240):
            c.month()
            for k in sim.INSTS:
                step = c.stk[k] - prev[k]
                self.assertLessEqual(step, gen.INST_UP)
                self.assertGreaterEqual(step, -gen.INST_DOWN)
                self.assertLessEqual(c.stk[k], c.cap)
                self.assertGreaterEqual(c.stk[k], 0)
            prev = dict(c.stk)
        self.assertEqual(c.stk["health"], c.cap)                          # дошла до потолка: poor, 2000
        self.assertEqual(c.il("health"), 2)
        # максимум бюджета не даёт эффекта сразу: за первый год уровень эффектов вырос меньше, чем на 10 пунктов
        c = self.human("poor")
        for k in sim.INSTS:
            setattr(c, "goal_" + k, 100)
        self.run_months(c, 12)
        self.assertLess(c.eff("edu"), 60)
        self.assertLess(c.m["res"], 1.5)

    def test_the_cap_limits_growth_and_a_focus_can_raise_it(self):
        c = self.human("poor")
        for k in sim.INSTS:
            setattr(c, "goal_" + k, 100)
        self.run_months(c, 240)
        self.assertEqual(c.stk["edu"], 2000)
        c.cap_add(gen.INST_CAP_STEP)
        self.assertEqual(c.cap, 2500)
        self.run_months(c, 60)
        self.assertEqual(c.stk["edu"], 2500)
        c.cap_add(-10000)                                                 # потолок не уходит ниже нуля, запас режется до него
        self.assertEqual(c.cap, 0)
        self.assertEqual(c.stk["edu"], 0)
        c.cap_add(10000)
        self.assertEqual(c.cap, gen.INST_MAX)

    def test_focus_points_add_to_the_stock_directly_and_stay_below_the_cap(self):
        c = self.human("mid")
        c.inst_add("health", gen.INST_FOCUS_POINTS)
        self.assertEqual(c.stk["health"], c.E["health"] + gen.INST_FOCUS_POINTS)
        self.assertGreater(c.eff("health"), 50)
        self.assertGreater(c.m["stab"], 0)                                 # эффект сразу, без апгрейда уровня 3 на 4
        c.inst_add("health", 100000)
        self.assertEqual(c.stk["health"], c.cap)
        c.inst_add("health", -100000)
        self.assertEqual(c.stk["health"], 0)

    def test_the_budget_pulls_the_stock_down_more_slowly_than_up(self):
        up, down = self.human("rich"), self.human("rich")
        up.goal_edu, down.goal_edu = 100, 0
        months_up = months_down = 0
        while up.il("edu") < 4 and months_up < 1000:
            up.month()
            months_up += 1
        while down.il("edu") > 2 and months_down < 1000:
            down.month()
            months_down += 1
        self.assertGreater(months_down, months_up)
        self.assertGreater(months_down, 60)                                # потерять уровень быстрее чем за пять лет нельзя

    def test_ai_keeps_the_stock_until_a_focus_and_then_gets_the_modifier_in_the_light_calculation(self):
        ai = sim.C(4.1, tier="rich")
        self.assertFalse(ai.has_inst)
        base = dict(ai.m)
        ai.inst_add("edu", 500)
        self.assertTrue(ai.has_inst)
        self.assertAlmostEqual(ai.m["res"] - base["res"], (ai.eff("edu") - 50) * sim.INSTS["edu"]["mods"]["res"], delta=0.01)
        full = sim.C(4.1, ai=False, tier="rich")
        full.inst_add("edu", 500)
        self.assertAlmostEqual(ai.m["res"], full.m["res"], delta=0.01)
        self.assertAlmostEqual(ai.growth_year, full.growth_year, delta=0.01)
        before = ai.stk["edu"]
        self.run_months(ai, 60)
        self.assertEqual(ai.stk["edu"], before)                            # у ИИ запас сам не двигается

    def test_preview_shows_the_long_run_effect_of_the_draft_limited_by_the_cap(self):
        c = self.human("poor")                                              # cap 2000, E 700
        c.tgt_edu = 100.0
        self.assertEqual(c.effp("edu"), 50 + (2000 - 700) / gen.INST_SLOPE)
        c.tgt_edu = 50.0
        self.assertEqual(c.effp("edu"), 50)

    def test_austerity_hurts_but_slowly(self):
        c = self.human("rich")
        for k in sim.INSTS:
            setattr(c, "goal_" + k, 0)
        self.run_months(c, 12)
        self.assertLess(c.m["stab"], 0)
        self.assertGreater(c.m["stab"], -1)                                 # за первый год стабильность падает меньше, чем на пункт
        self.run_months(c, 120)
        self.assertLess(c.m["stab"], -2)

    def test_a_preset_that_changes_nothing_does_not_burn_the_lock(self):
        c = sim.C(4.1, ai=False)
        c.preset("bal")
        c.apply()
        self.assertEqual(c.apply_cd, 0)

    def test_traffic_lights_follow_their_thresholds(self):
        c = sim.C(4.1, ai=False)
        self.assertEqual(c.lt, {"debt": 0, "infl": 0, "bal": 0, "grw": 0})
        for debt, want in ((59.0, 0), (61.0, 1), (89.0, 1), (91.0, 2)):
            c.debt = debt
            c.recalc()
            self.assertEqual(c.lt["debt"], want, debt)
        c.debt = 0.0
        for excess, want in ((gen.INFL_FREE, 0), (gen.INFL_FREE + 1, 1), (gen.LIGHT_INFL_RED, 1), (gen.LIGHT_INFL_RED + 1, 2)):
            c.infl = c.infl_base + excess
            c.recalc()
            self.assertEqual(c.lt["infl"], want, excess)
        c.infl = c.infl_base
        for social, want in ((50, 0), (60, 0), (70, 1), (80, 2)):
            c.pct_social = float(social)
            c.recalc()
            self.assertEqual(c.lt["bal"], want, social)
        c.pct_social = 50.0
        for invest, want in ((50, 0), (30, 1), (0, 2)):
            c.pct_invest = float(invest)
            c.recalc()
            self.assertEqual(c.lt["grw"], want, invest)

    def test_ai_has_no_lights_or_program_costs(self):
        ai = sim.C(4.1)
        self.assertEqual(ai.lt, {})
        self.assertEqual(set(ai.prog_cost.values()), {0.0})


if __name__ == "__main__":
    unittest.main()
