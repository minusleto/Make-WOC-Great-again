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

    def test_columns_do_not_overlap(self):
        self.assertLess(gen.COL_ARR_X + gen.ARROW_W, gen.COL_SHARE_X)
        self.assertLessEqual(gen.COL_SHARE_X + gen.COL_SHARE_W, gen.COL_MONEY_X)
        self.assertLessEqual(gen.COL_MONEY_X + gen.COL_MONEY_W, gen.PANEL_W)


if __name__ == "__main__":
    unittest.main()
