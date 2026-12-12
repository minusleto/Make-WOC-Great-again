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

    def test_every_segment_has_click_and_fill(self):
        gui = gen.gen_gui()
        sg = gen.gen_scripted_gui()
        for law in gen.LAWS:
            for k in range(gen.SEGMENTS):
                self.assertIn(f'name = "woc_econ_{law["id"]}_seg_{k}"', gui)
                self.assertIn(f"woc_econ_{law['id']}_seg_{k}_click = {{", sg)
            for k in range(1, gen.SEGMENTS):
                self.assertIn(f'name = "woc_econ_{law["id"]}_fill_{k}"', gui)
                self.assertIn(f"woc_econ_{law['id']}_fill_{k}_visible = {{", sg)


if __name__ == "__main__":
    unittest.main()
