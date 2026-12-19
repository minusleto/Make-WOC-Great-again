"""Тесты tools/tdf_tech_skeleton.py: разбор блоков, раскладка веток и проверка перенесённых файлов.

Запуск из корня репозитория: python3 -I -m unittest discover -s tools/tests
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "tdf_tech_skeleton.py"
_spec = importlib.util.spec_from_file_location("tdf_tech_skeleton", MODULE_PATH)
sk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sk)

SAMPLE = (
    "technologies = {\n"
    "\t@col = 9\n"
    "\t@1985 = -2\n"
    "\n"
    "\t#comment { with brace\n"
    "\talpha = {\n"
    "\t\tproductivity_growth_modifier = 0.1\n"
    "\t\tresearch_cost = 1.5\n"
    "\t\tstart_year = 1985\n"
    "\t\tpath = {\n\t\t\tleads_to_tech = beta-2\n\t\t\tresearch_cost_coeff = 2\n\t\t}\n"
    "\t\tpath = {\n\t\t\tresearch_cost_coeff = 1\n\t\t}\n"
    "\t\tfolder = {\n\t\t\tname = civilian_folder\n\t\t\tposition = { x = @col y = @1985 }\n\t\t}\n"
    "\t\tcategories = {\n\t\t\tCAT_a\n\t\t\tCAT_b\n\t\t}\n"
    "\t\tai_will_do = {\n\t\t\tbase = 1\n\t\t}\n"
    "\t}\n"
    "\tbeta-2 = {\n\t\tresearch_cost = 2\n\t\tstart_year = 1990\n"
    "\t\tfolder = { name = civilian_folder position = { x = 9 y = 0 } }\n"
    "\t\tcategories = { CAT_a }\n\t}\n"
    "}\n"
)


class ParseTests(unittest.TestCase):
    def test_find_blocks_ignores_constants_and_comments(self):
        self.assertEqual(list(sk.find_blocks(SAMPLE)), ["alpha", "beta-2"])

    def test_parse_tech_keeps_skeleton_and_counts_dropped(self):
        consts = sk.constants(SAMPLE)
        tech = sk.parse_tech(sk.find_blocks(SAMPLE)["alpha"][2], consts)
        self.assertEqual(tech["research_cost"], "1.5")
        self.assertEqual(tech["start_year"], "1985")
        self.assertEqual(tech["pos"], (9, -2))
        self.assertEqual(tech["categories"], ["CAT_a", "CAT_b"])
        self.assertEqual(tech["paths"], [("beta-2", "2")])  # пустая заглушка path отброшена
        self.assertEqual(dict(tech["dropped"]), {"productivity_growth_modifier": 1, "ai_will_do": 1})

    def test_dependencies_not_supported_yet(self):
        block = "\tx = {\n\t\tresearch_cost = 1\n\t\tdependencies = {\n\t\t\ty = 1\n\t\t}\n\t}"
        with self.assertRaises(NotImplementedError):
            sk.parse_tech(block, {})

    def test_render_has_only_skeleton_keys(self):
        consts = sk.constants(SAMPLE)
        tech = sk.parse_tech(sk.find_blocks(SAMPLE)["alpha"][2], consts)
        text = "\n".join(sk.render("alpha", tech, (17, -2)))
        self.assertIn("name = industry_folder", text)
        self.assertIn("position = { x = 17 y = -2 }", text)
        self.assertNotIn("ai_will_do", text)
        self.assertNotIn("productivity", text)
        reparsed = sk.parse_tech(text, {})
        self.assertEqual(set(reparsed["dropped"]), set())
        self.assertEqual(reparsed["pos"], (17, -2))
        self.assertEqual(reparsed["paths"], [("beta-2", "2")])
        self.assertEqual(reparsed["categories"], ["CAT_a", "CAT_b"])


class LayoutTests(unittest.TestCase):
    def make(self, pos, paths=()):
        return {"pos": pos, "paths": list(paths)}

    def test_components_follow_path_edges(self):
        tdf = {"a": self.make((0, 0), [("b", "1")]), "b": self.make((0, 2)), "c": self.make((0, 0))}
        self.assertEqual(sk.components(["a", "b", "c"], tdf), [["a", "b"], ["c"]])

    def test_colliding_branch_moves_whole_right(self):
        tdf = {
            "a1": self.make((9, 0), [("a2", "1")]), "a2": self.make((9, 2)),
            "b1": self.make((9, 0)),
        }
        placed = sk.layout(["a1", "a2", "b1"], tdf, 0, set())
        self.assertEqual(placed["a1"], (9, 0))  # крупная ветка остаётся
        self.assertEqual(placed["a2"], (9, 2))
        self.assertEqual(placed["b1"], (10, 0))  # малая уезжает на свободную клетку

    def test_respects_occupied_cells_of_existing_techs(self):
        tdf = {"a": self.make((0, 0)), "b": self.make((0, 2))}
        placed = sk.layout(["a", "b"], tdf, 3, {(3, 0.0)})
        self.assertEqual(len(set(placed.values())), 2)
        self.assertNotIn((3, 0), placed.values())


class RepoCheckTests(unittest.TestCase):
    def test_transferred_files_pass_check(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = sk.check()
        self.assertEqual(code, 0, out.getvalue())


if __name__ == "__main__":
    unittest.main()
