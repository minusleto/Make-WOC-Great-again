"""Тесты tools/tdf_tech_skeleton.py: разбор блоков, раскладка по тегам/GUI и проверка перенесённых файлов.

Запуск из корня репозитория: python3 -I -m unittest discover -s tools/tests
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import tempfile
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
    "\t\tfolder = {\n\t\t\tname = support_folder\n\t\t\tposition = { x = 1 y = 2 }\n\t\t}\n"
    "\t\tcategories = {\n\t\t\tCAT_a\n\t\t\tCAT_b\n\t\t}\n"
    "\t\tai_will_do = {\n\t\t\tbase = 1\n\t\t}\n"
    "\t}\n"
    "\tbeta-2 = {\n\t\tresearch_cost = 2\n\t\tstart_year = 1990\n"
    "\t\tfolder = { name = civilian_folder position = { x = 9 y = 0 } }\n"
    "\t\tcategories = { CAT_a }\n\t}\n"
    "}\n"
)

TAGS = (
    "technology_categories = {\n\tinfantry\n\tCAT_a\n}\n\n"
    "technology_folders = {\n\tcivilian_folder = {\n\t\tledger = civilian\n\t}\n}\n"
)


class ParseTests(unittest.TestCase):
    def test_find_blocks_ignores_constants_and_comments(self):
        self.assertEqual(list(sk.find_blocks(SAMPLE)), ["alpha", "beta-2"])

    def test_parse_tech_keeps_skeleton_and_counts_dropped(self):
        tech = sk.parse_tech(sk.find_blocks(SAMPLE)["alpha"][2], sk.constants(SAMPLE))
        self.assertEqual(tech["research_cost"], "1.5")
        self.assertEqual(tech["start_year"], "1985")
        self.assertEqual(tech["folders"], [("civilian_folder", (9, -2)), ("support_folder", (1, 2))])
        self.assertEqual(tech["categories"], ["CAT_a", "CAT_b"])
        self.assertEqual(tech["paths"], [("beta-2", "2")])  # пустая заглушка path отброшена
        self.assertEqual(dict(tech["dropped"]), {"productivity_growth_modifier": 1, "ai_will_do": 1})

    def test_one_line_folder_block(self):
        tech = sk.parse_tech(sk.find_blocks(SAMPLE)["beta-2"][2], {})
        self.assertEqual(tech["folders"], [("civilian_folder", (9, 0))])

    def test_dependencies_not_supported_yet(self):
        block = "\tx = {\n\t\tresearch_cost = 1\n\t\tdependencies = {\n\t\t\ty = 1\n\t\t}\n\t}"
        with self.assertRaises(NotImplementedError):
            sk.parse_tech(block, {})

    def test_render_roundtrip_keeps_only_skeleton_keys(self):
        tech = sk.parse_tech(sk.find_blocks(SAMPLE)["alpha"][2], sk.constants(SAMPLE))
        text = "\n".join(sk.render("alpha", tech, "civilian_folder"))
        self.assertNotIn("ai_will_do", text)
        self.assertNotIn("productivity", text)
        self.assertNotIn("support_folder", text)  # в сгенерированный блок идёт только целевая папка
        back = sk.parse_tech(text, {})
        self.assertEqual(set(back["dropped"]), set())
        self.assertEqual(back["folders"], [("civilian_folder", (9, -2))])
        self.assertEqual(back["paths"], [("beta-2", "2")])
        self.assertEqual(back["categories"], ["CAT_a", "CAT_b"])


class TagsTests(unittest.TestCase):
    def test_block_names(self):
        self.assertEqual(sk.block_names(TAGS, "technology_categories"), ["infantry", "CAT_a"])
        self.assertEqual(sk.block_names(TAGS, "technology_folders"), ["civilian_folder"])

    def test_category_inside_folders_block_is_not_a_category(self):
        broken = TAGS.replace("\tcivilian_folder = {", "\tCAT_b\n\tcivilian_folder = {")
        self.assertNotIn("CAT_b", sk.block_names(broken, "technology_categories"))


class GuiTests(unittest.TestCase):
    GUI = (
        "guiTypes = {\n"
        "\tcontainerWindowType = {\n\t\tname = \"outer\"\n"
        "\t\tcontainerWindowType = {\n\t\t\tposition = { x=0 y=0 }\n\t\t\tname = \"civilian_folder\"\n"
        "\t\t\tgridboxtype = {\n\t\t\t\tname = \"alpha_tree\"\n\t\t\t}\n\t\t}\n"
        "\t}\n}\n"
    )

    def test_named_block_finds_name_not_first_and_ignores_nested(self):
        lines = self.GUI.split("\n")
        self.assertEqual(sk.named_block(lines, "containerWindowType", "civilian_folder"), (3, 9))
        self.assertIsNone(sk.named_block(lines, "containerWindowType", "alpha_tree"))
        self.assertEqual(sk.named_block(lines, "gridboxtype", "alpha_tree"), (6, 8))


class SpriteTests(unittest.TestCase):
    def test_sprite_blocks_are_reindented(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.gfx"
            p.write_text('spriteTypes = {\n\t\tSpriteType = {\n\t\t\tname = "GFX_a_medium"\n\t\t\ttexturefile = "t.dds"\n\t\t}\n}\n', encoding="utf-8")
            blocks = sk.sprite_blocks(p)
        self.assertEqual(blocks["GFX_a_medium"], '\tSpriteType = {\n\t\tname = "GFX_a_medium"\n\t\ttexturefile = "t.dds"\n\t}')

    def test_sprite_name_regex(self):
        self.assertEqual(sk.SPRITE_NAME_RE.findall('spriteType = {\n name = "GFX_x"\n}\nframeAnimatedSpriteType = { name = "GFX_y" }'), ["GFX_x", "GFX_y"])


class SyntheticRepoTests(unittest.TestCase):
    """check() на минимальном синтетическом репозитории: главный инвариант: у каждого корня есть грид-бокс."""

    def build(self, root: Path, gridbox_for_b: bool, bom: bool = False):
        (root / "common" / "technologies").mkdir(parents=True)
        (root / "common" / "technology_tags").mkdir(parents=True)
        (root / "interface").mkdir()
        tech = (
            "technologies = {\n"
            "\ta = {\n\t\tresearch_cost = 1\n\t\tstart_year = 1990\n"
            "\t\tfolder = {\n\t\t\tname = civilian_folder\n\t\t\tposition = { x = 0 y = 0 }\n\t\t}\n"
            "\t\tpath = {\n\t\t\tleads_to_tech = a2\n\t\t\tresearch_cost_coeff = 1\n\t\t}\n"
            "\t\tcategories = {\n\t\t\tCAT_a\n\t\t}\n\t}\n"
            "\ta2 = {\n\t\tresearch_cost = 1\n\t\tstart_year = 1990\n"
            "\t\tfolder = {\n\t\t\tname = civilian_folder\n\t\t\tposition = { x = 0 y = 2 }\n\t\t}\n"
            "\t\tcategories = {\n\t\t\tCAT_a\n\t\t}\n\t}\n"
            "\tb = {\n\t\tresearch_cost = 1\n\t\tstart_year = 1990\n"
            "\t\tfolder = {\n\t\t\tname = civilian_folder\n\t\t\tposition = { x = 3 y = 0 }\n\t\t}\n"
            "\t\tcategories = {\n\t\t\tCAT_a\n\t\t}\n\t}\n}\n"
        )
        (root / "common" / "technologies" / "tdf_t_1.txt").write_bytes((b"\xef\xbb\xbf" if bom else b"") + tech.encode("utf-8"))
        (root / "common" / "technology_tags" / "00_technology.txt").write_text(TAGS, encoding="utf-8")
        boxes = '\t\t\tgridboxtype = {\n\t\t\t\tname = "a_tree"\n\t\t\t}\n'
        if gridbox_for_b:
            boxes += '\t\t\tgridboxtype = {\n\t\t\t\tname = "b_tree"\n\t\t\t}\n'
        item = '\tcontainerWindowType = {\n\t\tname = "techtree_civilian_folder_item"\n\t\ticonType = {\n\t\t\tname = "Icon"\n\t\t\tspriteType = "GFX_known"\n\t\t}\n\t}\n'
        tab = '\t\tbuttonType = {\n\t\t\tname = "civilian_folder_tab"\n\t\t\tquadTextureSprite = "GFX_known"\n\t\t}\n'
        gui = ('guiTypes = {\n\tcontainerWindowType = {\n\t\tname = "civilian_folder"\n' + boxes + "\t}\n" + item + tab + "}\n")
        (root / "interface" / "countrytechtreeview.gui").write_text(gui, encoding="utf-8")
        sprites = "".join('SpriteType = {\n name = "%s"\n texturefile = "x.dds"\n}\n' % n
                          for n in ("GFX_known", "GFX_a_medium", "GFX_a2_medium", "GFX_b_medium"))
        (root / "interface" / "s.gfx").write_text("spriteTypes = {\n" + sprites + "}\n", encoding="utf-8")

    def run_check(self, gridbox_for_b, bom=False):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root, gridbox_for_b, bom)
            saved = (sk.TECH_DIR, sk.TAGS_FILE, sk.GUI_FILE, sk.IFACE_DIR, sk.ROOT)
            sk.TECH_DIR, sk.TAGS_FILE = root / "common" / "technologies", root / "common" / "technology_tags" / "00_technology.txt"
            sk.GUI_FILE, sk.IFACE_DIR, sk.ROOT = root / "interface" / "countrytechtreeview.gui", root / "interface", root
            out = io.StringIO()
            try:
                with contextlib.redirect_stdout(out):
                    code = sk.check()
            finally:
                sk.TECH_DIR, sk.TAGS_FILE, sk.GUI_FILE, sk.IFACE_DIR, sk.ROOT = saved
            return code, out.getvalue()

    def test_passes_when_every_root_has_a_gridbox(self):
        code, out = self.run_check(gridbox_for_b=True)
        self.assertEqual(code, 0, out)

    def test_fails_when_root_has_no_gridbox(self):
        code, out = self.run_check(gridbox_for_b=False)
        self.assertEqual(code, 1)
        self.assertIn("у корня b нет грид-бокса b_tree", out)
        self.assertNotIn("корня a ", out)  # a покрыт, a2 не корень


    def test_fails_on_bom_in_generated_tech_file(self):
        code, out = self.run_check(gridbox_for_b=True, bom=True)
        self.assertEqual(code, 1)
        self.assertIn("BOM или не-ASCII", out)


class RepoCheckTests(unittest.TestCase):
    def test_transferred_files_pass_check(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = sk.check()
        self.assertEqual(code, 0, out.getvalue())


if __name__ == "__main__":
    unittest.main()
