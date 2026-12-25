"""Тесты tools/tdf_tech_skeleton.py: разбор блоков, раскладка по тегам/GUI и проверка перенесённых файлов.

Запуск из корня репозитория: python3 -I -m unittest discover -s tools/tests
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import re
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

    def test_xor_and_dlc_allow_branch_are_part_of_skeleton(self):
        block = ("\tlte = {\n\t\tresearch_cost = 1\n\t\tstart_year = 2015\n\t\tXOR = {\n\t\t\twimax\n\t\t}\n"
                 "\t\tallow_branch = {\n\t\t\tNOT = { has_dlc = \"La Resistance\" }\n\t\t}\n"
                 "\t\tfolder = {\n\t\t\tname = electronics_folder\n\t\t\tposition = { x = 0 y = 22 }\n\t\t}\n\t}")
        tech = sk.parse_tech(block, {})
        self.assertEqual(tech["xor"], ["wimax"])
        self.assertEqual(set(tech["dropped"]), set())
        text = "\n".join(sk.render("lte", tech, "electronics_folder"))
        self.assertIn("\t\tXOR = {\n\t\t\twimax\n\t\t}", text)
        self.assertIn('\t\tallow_branch = {\n\t\t\tNOT = { has_dlc = "La Resistance" }\n\t\t}', text)
        back = sk.parse_tech(text, {})
        self.assertEqual((back["xor"], back["allow_branch"]), (tech["xor"], tech["allow_branch"]))

    def test_allow_branch_with_unknown_trigger_is_not_guessed(self):
        block = "\tx = {\n\t\tallow_branch = {\n\t\t\thas_country_flag = tdf_only\n\t\t}\n\t}"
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


@contextlib.contextmanager
def patched_repo(root: Path):
    """Подменить пути модуля на временный репозиторий (тесты не зависят от реальных файлов WOC)."""
    names = ("TECH_DIR", "TAGS_FILE", "GUI_FILE", "IFACE_DIR", "LOC_DIR", "ROOT")
    saved = {n: getattr(sk, n) for n in names}
    sk.TECH_DIR, sk.TAGS_FILE = root / "common" / "technologies", root / "common" / "technology_tags" / "00_technology.txt"
    sk.GUI_FILE, sk.IFACE_DIR = root / "interface" / "countrytechtreeview.gui", root / "interface"
    sk.LOC_DIR, sk.ROOT = root / "localisation" / "english", root
    try:
        yield
    finally:
        for n, v in saved.items():
            setattr(sk, n, v)


NAME_BOX = '\t\tinstantTextBoxType = {\n\t\t\tname = "Name"\n\t\t\tposition = { x = 3 y = -3 }\n\t\t\tfont = "hoi_20bs"\n\t\t\ttext = "Happy-Go-Lucky-Tank"\n\t\t\tmaxWidth = 160\n\t\t\tformat = left\n\t\t}\n'


def items(big_x=-58, small_name=True, small_x=-58):
    return (
        '\tcontainerWindowType = {\n\t\tname = "techtree_civilian_folder_item"\n\t\tposition = { x=%d y=5 }\n\t\tsize = { width = 183 height = 84 }\n' % big_x
        + '\t\ticonType = {\n\t\t\tname = "Icon"\n\t\t\tspriteType = "GFX_known"\n\t\t}\n' + NAME_BOX + '\t}\n'
        + '\tcontainerWindowType = {\n\t\tname = "techtree_civilian_folder_small_item"\n\t\tposition = { x=%d y=5 }\n\t\tsize = { width = 204 height = 72 }\n' % small_x
        + '\t\ticonType = {\n\t\t\tname = "Icon"\n\t\t\tposition = { x=34 y=35 }\n\t\t\tspriteType = "GFX_known"\n\t\t}\n'
        + (NAME_BOX if small_name else "") + '\t}\n'
    )


LINE_ITEM = '\tcontainerWindowType = {\n\t\tname = "techtree_line_item"\n\t\tsize = { width = 70 height = 70 }\n\t}\n'
ITEMS = items() + LINE_ITEM
TAB = '\t\tbuttonType = {\n\t\t\tname = "civilian_folder_tab"\n\t\t\tquadTextureSprite = "GFX_known"\n\t\t}\n'


def tech(tid, x, y, paths=(), folder="civilian_folder"):
    out = "\t%s = {\n\t\tresearch_cost = 1\n\t\tstart_year = 1990\n" % tid
    out += "\t\tfolder = {\n\t\t\tname = %s\n\t\t\tposition = { x = %d y = %d }\n\t\t}\n" % (folder, x, y)
    for tg in paths:
        out += "\t\tpath = {\n\t\t\tleads_to_tech = %s\n\t\t\tresearch_cost_coeff = 1\n\t\t}\n" % tg
    return out + "\t\tcategories = {\n\t\t\tCAT_a\n\t\t}\n\t}\n"


def gridbox(name, x, y=225, slot=70):
    return ('\t\t\tgridboxtype = {\n\t\t\t\tname = "%s"\n\t\t\t\tposition = { x = %d y = %d }\n'
            '\t\t\t\tsize = { width = 35 height = 800 }\n'
            '\t\t\t\tslotsize = { width = %d height = 60 }\n\t\t\t\tformat = "UP"\n\t\t\t}\n' % (name, x, y, slot))


def title(name, x, text="CIV_T"):
    return ('\t\t\tinstantTextBoxType = {\n\t\t\t\tname = "%s"\n\t\t\t\tposition = { x = %d y = 5 }\n'
            '\t\t\t\ttext = "%s"\n\t\t\t\tmaxWidth = 250\n\t\t\t\tformat = center\n\t\t\t}\n' % (name, x, text))


class SyntheticRepoTests(unittest.TestCase):
    """check() и раскладка на минимальном синтетическом репозитории."""

    def build(self, root: Path, gridbox_for_b=True, bom=False, gx_b=1500, tags=TAGS, with_key=True, item_blocks=None):
        (root / "common" / "technologies").mkdir(parents=True)
        (root / "common" / "technology_tags").mkdir(parents=True)
        (root / "interface").mkdir()
        (root / "localisation" / "english").mkdir(parents=True)
        # ветка a: колонки 0..1 (корень a, потомок a2 в колонке 1), ветка b: одна колонка
        body = tech("a", 0, 0, ["a2"]) + tech("a2", 3, 2) + tech("b", 0, 0)
        text = "technologies = {\n" + body + "}\n"
        (root / "common" / "technologies" / "tdf_t_1.txt").write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))
        (root / "common" / "technology_tags" / "00_technology.txt").write_text(tags, encoding="utf-8")
        boxes = gridbox("a_tree", 400) + (gridbox("b_tree", gx_b) if gridbox_for_b else "")
        gui = ('guiTypes = {\n\tcontainerWindowType = {\n\t\tname = "civilian_folder"\n' + boxes
               + title("FWtech_subtitle_a", 100) + title("FWtech_subtitle_b", 1000) + "\t}\n" + (item_blocks or ITEMS)
               + '\tcontainerWindowType = {\n\t\tname = "folder_tabs"\n' + TAB + "\t}\n}\n")
        (root / "interface" / "countrytechtreeview.gui").write_text(gui, encoding="utf-8")
        sprites = "".join('SpriteType = {\n name = "%s"\n texturefile = "x.dds"\n}\n' % n
                          for n in ("GFX_known", "GFX_a_medium", "GFX_a2_medium", "GFX_b_medium")
                          + tuple("GFX_technology_civilian_folder_small_%s_item_bg" % st for st in sk.BG_STATES))
        (root / "interface" / "s.gfx").write_text("spriteTypes = {\n" + sprites + "}\n", encoding="utf-8")
        keys = "".join(' %s:0 "x"\n' % k for k in (("civilian_folder", "CIV_T", "a", "a_desc", "a2", "a2_desc", "b", "b_desc") if with_key else ()))
        (root / "localisation" / "english" / "w_l_english.yml").write_text("\ufeffl_english:\n" + keys, encoding="utf-8")

    def run_check(self, **kw):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root, **kw)
            out = io.StringIO()
            with patched_repo(root), contextlib.redirect_stdout(out):
                code = sk.check()
            return code, out.getvalue()

    def test_passes_when_every_root_has_a_gridbox_and_bands_do_not_overlap(self):
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_fails_when_root_has_no_gridbox(self):
        code, out = self.run_check(gridbox_for_b=False)
        self.assertEqual(code, 1)
        self.assertIn("у корня b нет грид-бокса b_tree", out)

    def test_fails_on_horizontal_overlap_of_branches(self):
        code, out = self.run_check(gx_b=600)  # ветка a занимает ~225..640 (колонки 0 и 3, клетка 70), ветка b начинается раньше конца
        self.assertEqual(code, 1)
        self.assertIn("перекрываются по горизонтали", out)

    def test_fails_on_bom_in_generated_tech_file(self):
        code, out = self.run_check(bom=True)
        self.assertEqual(code, 1)
        self.assertIn("BOM или не-ASCII", out)

    def test_fails_when_folder_has_no_localisation_key(self):
        code, out = self.run_check(with_key=False)
        self.assertEqual(code, 1)
        self.assertIn("нет ключа локализации", out)

    def test_fails_when_registered_folder_has_no_gui(self):
        tags = TAGS.replace("\tcivilian_folder = {", "\tsupport_folder = {\n\t\tledger = army\n\t}\n\tcivilian_folder = {")
        code, out = self.run_check(tags=tags)
        self.assertEqual(code, 1)
        self.assertIn("папка support_folder: нет контейнера", out)
        self.assertIn("нет кнопки support_folder_tab", out)

    def test_fails_when_slot_differs_from_line_cell(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root)
            gui = (root / "interface" / "countrytechtreeview.gui").read_text(encoding="utf-8").replace("slotsize = { width = 70 height = 60 }", "slotsize = { width = 220 height = 60 }")
            (root / "interface" / "countrytechtreeview.gui").write_text(gui, encoding="utf-8")
            out = io.StringIO()
            with patched_repo(root), contextlib.redirect_stdout(out):
                code = sk.check()
        self.assertEqual(code, 1)
        self.assertIn("линии рвутся", out.getvalue())

    def test_fails_when_columns_are_closer_than_frame_width(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root)
            path = root / "common" / "technologies" / "tdf_t_1.txt"
            path.write_text(path.read_text(encoding="utf-8").replace("position = { x = 3 y = 2 }", "position = { x = 1 y = 0 }"), encoding="utf-8")
            out = io.StringIO()
            with patched_repo(root), contextlib.redirect_stdout(out):
                code = sk.check()
        self.assertEqual(code, 1)
        self.assertIn("колонки ближе ширины рамки", out.getvalue())

    def test_layout_inserts_missing_size_and_box_attr_is_strict(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root)
            gui = (root / "interface" / "countrytechtreeview.gui").read_text(encoding="utf-8").replace("\t\t\t\tsize = { width = 35 height = 800 }\n", "")
            (root / "interface" / "countrytechtreeview.gui").write_text(gui, encoding="utf-8")
            with patched_repo(root):
                lines = sk.read(sk.GUI_FILE).split("\n")
                span = sk.named_block(lines, "containerWindowType", "civilian_folder")
                a, e, _ = sk.gridboxes_in(lines, span)[0]
                self.assertIsNone(sk.box_attr(lines, a, e, "size", "width"))  # slotsize не принимается за size
                self.assertEqual(sk.box_width(lines, a, e), 70)  # без size ширина берётся из slotsize
                sk.layout_gridboxes(lines, "civilian_folder")
                span = sk.named_block(lines, "containerWindowType", "civilian_folder")
                for a, e, name in sk.gridboxes_in(lines, span):
                    self.assertEqual(sk.box_attr(lines, a, e, "size", "width"), 35)  # половина клетки 70

    def test_fails_when_box_width_makes_position_model_dependent(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root)
            path = root / "interface" / "countrytechtreeview.gui"
            path.write_text(path.read_text(encoding="utf-8").replace("width = 35 height = 800", "width = 220 height = 800"), encoding="utf-8")
            out = io.StringIO()
            with patched_repo(root), contextlib.redirect_stdout(out):
                code = sk.check()
        self.assertEqual(code, 1)
        self.assertIn("зависит от модели", out.getvalue())

    def test_fails_when_xor_is_one_sided_or_undefined(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root)
            path = root / "common" / "technologies" / "tdf_t_1.txt"
            path.write_text(path.read_text(encoding="utf-8").replace(
                "\talpha_marker", "").replace("\tb = {\n", "\tb = {\n\t\tXOR = {\n\t\t\ta\n\t\t\tghost\n\t\t}\n"), encoding="utf-8")
            out = io.StringIO()
            with patched_repo(root), contextlib.redirect_stdout(out):
                code = sk.check()
        self.assertEqual(code, 1)
        self.assertIn("b: XOR с a не взаимный", out.getvalue())
        self.assertIn("b: XOR -> ghost не определён", out.getvalue())

    def test_fails_when_small_item_has_no_square_backgrounds(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root)
            path = root / "interface" / "s.gfx"
            path.write_text(path.read_text(encoding="utf-8").replace("_folder_small_", "_folder_other_"), encoding="utf-8")
            out = io.StringIO()
            with patched_repo(root), contextlib.redirect_stdout(out):
                sk.check()
        self.assertIn("нет квадратных фонов малой рамки", out.getvalue())

    def test_fails_when_branch_overlaps_year_labels(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root)
            gui = (root / "interface" / "countrytechtreeview.gui").read_text(encoding="utf-8").replace("position = { x = 400 y = 225 }", "position = { x = 100 y = 225 }")
            (root / "interface" / "countrytechtreeview.gui").write_text(gui, encoding="utf-8")
            out = io.StringIO()
            with patched_repo(root), contextlib.redirect_stdout(out):
                code = sk.check()
        self.assertEqual(code, 1)
        self.assertIn("заходит на подписи годов", out.getvalue())

    def test_layout_places_bands_with_gap_sets_slot_and_centers_titles(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root, gx_b=1500)  # у каждой ветки свой заголовок (x=100 и x=1000)
            with patched_repo(root):
                lines = sk.read(sk.GUI_FILE).split("\n")
                placed = sk.layout_gridboxes(lines, "civilian_folder")
                self.assertEqual(len(placed), 2)
                (n1, lo1, hi1), (n2, lo2, hi2) = sorted(placed, key=lambda p: p[1])
                self.assertLessEqual(hi1 + sk.BAND_GAP, lo2)  # полосы не пересекаются, между ними зазор
                self.assertGreaterEqual(lo1 + sk.BAND_PAD, sk.GRID_START_X)  # первая рамка правее подписей годов
                span = sk.named_block(lines, "containerWindowType", "civilian_folder")
                for a, e, name in sk.gridboxes_in(lines, span):
                    self.assertEqual(sk.box_attr(lines, a, e, "slotsize", "width"), 70)  # клетка = ширина клетки линий
                    self.assertEqual(sk.box_attr(lines, a, e, "size", "width"), 35)
                    self.assertGreaterEqual(sk.box_attr(lines, a, e, "position", "x"), 0)
                # заголовки стоят по центру полос своих веток (maxWidth 250)
                text = "\n".join(lines)
                for tname, lo, hi in (("a", lo1, hi1), ("b", lo2, hi2)):
                    m = re.search(r'FWtech_subtitle_%s"\n\t+position = \{ x = (-?\d+)' % tname, text)
                    self.assertEqual(int(m.group(1)), int((lo + hi) / 2 - 125))

    def test_layout_keeps_native_titles_when_asked(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root, gx_b=1500)
            with patched_repo(root):
                lines = sk.read(sk.GUI_FILE).split("\n")
                sk.layout_gridboxes(lines, "civilian_folder", move_titles=False)
                text = "\n".join(lines)
                self.assertIn('FWtech_subtitle_b"\n\t\t\t\tposition = { x = 1000 y = 5 }', text)

    def test_stub_gui_adds_hidden_tab_and_container_idempotently(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.build(root)
            args = type("A", (), {"folder": "support_folder", "tab_x": 111, "tab_sprite": "GFX_known"})()
            with patched_repo(root), contextlib.redirect_stdout(io.StringIO()):
                sk.stub_gui(args)
                first = sk.read(sk.GUI_FILE)
                sk.stub_gui(args)
                self.assertEqual(first, sk.read(sk.GUI_FILE))
            lines = first.split("\n")
            self.assertIsNotNone(sk.named_block(lines, "containerWindowType", "support_folder"))
            span = sk.named_block(lines, "buttonType", "support_folder_tab")
            self.assertIn("hide = yes", "\n".join(lines[span[0]:span[1] + 1]))
            tabs = sk.named_block(lines, "containerWindowType", "folder_tabs")
            self.assertTrue(tabs[0] < span[0] < tabs[1])  # кнопка внутри folder_tabs


def textbox(name, x, y, text, font, extra=""):
    return ('\t\t\tinstantTextBoxType = {\n\t\t\t\tname = "%s"\n\t\t\t\tposition = { x = %d y = %d }\n\t\t\t\tfont = "%s"\n'
            '\t\t\t\ttext = "%s"\n\t\t\t\tmaxWidth = 300\n%s\t\t\t}\n' % (name, x, y, font, text, extra))


class MergeLabelsTests(unittest.TestCase):
    """gui --merge: ветки TDF в родной вкладке получают свою колонку годов и заголовки."""

    def build(self, root: Path):
        woc, tdf = root / "woc", root / "tdf"
        for d in (woc / "common" / "technologies", woc / "interface", woc / "localisation" / "english",
                  tdf / "common" / "technologies", tdf / "interface", tdf / "localisation" / "english"):
            d.mkdir(parents=True)
        techs = tech("comp", 0, 2, folder="electronics_folder") + tech("net", 0, 2, folder="electronics_folder")
        (woc / "common" / "technologies" / "tdf_engineering_1.txt").write_text("technologies = {\n" + techs + "}\n", encoding="utf-8")
        (tdf / "common" / "technologies" / "engineering.txt").write_text("technologies = {\n" + techs + "}\n", encoding="utf-8")
        item = ('\tcontainerWindowType = {\n\t\tname = "techtree_electronics_folder_item"\n\t\tposition = { x=0 y=5 }\n'
                '\t\tsize = { width = 204 height = 72 }\n\t}\n')
        native = textbox("native_subtitle", 190, 100, "TITLE_SHARED", "native_font") + gridbox("native_tree", 0, 172)
        (woc / "interface" / "countrytechtreeview.gui").write_text(
            'guiTypes = {\n\t\tcontainerWindowType = {\n\t\t\tname = "electronics_folder"\n' + native + "\t\t}\n" + item + LINE_ITEM + "}\n",
            encoding="utf-8")
        years = ('\t\t\tcontainerWindowType = {\n\t\t\t\tname = "years_right"\n\t\t\t\tposition = { x=100 y=40 }\n'
                 '\t\t\t\tsize = { width = 130 height = 100%% }\n'
                 + textbox("y1", 0, 100, "1945", "f") + "\t\t\t}\n")
        titles = (textbox("comp_subtitle", 0, 50, "TITLE_SHARED", "tdf_font")
                  + textbox("net_subtitle", 700, 50, "TITLE_NET", "tdf_font", '\t\t\t\tpdx_tooltip = "TITLE_NET_DESC"\n'))
        (tdf / "interface" / "countrytechtreeview.gui").write_text(
            'guiTypes = {\n\t\tcontainerWindowType = {\n\t\t\tname = "electronics_folder"\n' + years + titles
            + gridbox("comp_tree", 100, 10, 60) + gridbox("net_tree", 800, 10, 60) + "\t\t}\n}\n", encoding="utf-8")
        (tdf / "localisation" / "english" / "t_l_english.yml").write_text(
            '\ufeffl_english:\n TITLE_SHARED: "COMPUTING"\n TITLE_NET: "INTERNET"\n TITLE_NET_DESC: "Networks"\n', encoding="utf-8")
        return woc, tdf

    def test_adds_year_column_and_titles_without_touching_native_ones(self):
        with tempfile.TemporaryDirectory() as d:
            woc, tdf = self.build(Path(d))
            args = type("A", (), {"tdf_root": str(tdf), "folder": "electronics_folder", "grid_x": 1800, "grid_y": 172})()
            with patched_repo(woc), contextlib.redirect_stdout(io.StringIO()):
                sk.merge_gridboxes(args)
                first = sk.read(sk.GUI_FILE)
                sk.merge_gridboxes(args)
                self.assertEqual(first, sk.read(sk.GUI_FILE))  # повторный запуск ничего не меняет
                loc = sk.load_loc([sk.LOC_DIR / "tdf_electronics_folder_gui_l_english.yml"])
            lines = first.split("\n")

            def block(kind, name):
                a, e = sk.named_block(lines, kind, name)
                return lines[a:e + 1]

            # колонка годов: сдвинута по вертикали вместе с боксами (172 - 10) и стоит левее первой рамки
            years = block("containerWindowType", "tdf_years_right")
            x, y = sk.position_of(years)
            self.assertEqual(y, 40 + 162)
            box = block("gridboxtype", "comp_tree")
            left = sk.frame_edges(sk.position_of(box)[0], 35, 0, 0, 70, 0, 0)[0]
            self.assertEqual(x, left - 130 - sk.YEAR_COL_MARGIN)
            # заголовки: по центру своих веток, шрифт родных, занятый ключ получает префикс TDF_
            comp = block("instantTextBoxType", "tdf_comp_subtitle")
            self.assertEqual(sk.position_of(comp), (left + 35 - 150, 50 + 162))
            self.assertIn('\t\t\t\ttext = "TDF_TITLE_SHARED"', comp)
            self.assertIn('\t\t\t\tfont = "native_font"', comp)
            net = "\n".join(block("instantTextBoxType", "tdf_net_subtitle"))
            self.assertIn('pdx_tooltip = "TITLE_NET_DESC"', net)
            self.assertIn('text = "TITLE_SHARED"', "\n".join(block("instantTextBoxType", "native_subtitle")))
            self.assertEqual(loc, {"TDF_TITLE_SHARED": "COMPUTING", "TITLE_NET": "INTERNET", "TITLE_NET_DESC": "Networks"})


class ItemAdaptTests(unittest.TestCase):
    def test_small_item_is_the_donor_square_and_big_item_is_untouched(self):
        donor = ('\tcontainerWindowType = {\n\t\tname = "techtree_infantry_folder_small_item"\n\t\tposition = { x=0 y=0 }\n'
                 '\t\tsize = { width = 72 height = 72 }\n\t\ticonType = {\n\t\t\tname = "Icon"\n\t\t\tposition = { x=3 y=3 }\n\t\t}\n\t}').split("\n")
        parts = {"item": ["big"], "small_item": ["old"], "small_name": "techtree_civilian_folder_small_item"}
        sk.adapt_item_blocks(parts, donor)
        small = "\n".join(parts["small_item"])
        self.assertIn('name = "techtree_civilian_folder_small_item"', small)
        self.assertIn("size = { width = 72 height = 72 }", small)
        self.assertIn("position = { x=36 y=36 }", small)
        self.assertIn("centerposition = yes", small)
        self.assertEqual(parts["item"], ["big"])

    def test_equipment_is_kept_only_on_request(self):
        block = ("\tloco = {\n\t\tresearch_cost = 2\n\t\tstart_year = 1995\n\t\tenable_equipments = {\n\t\t\ttrain_equipment_1\n\t\t}\n"
                 "\t\tfolder = {\n\t\t\tname = civilian_folder\n\t\t\tposition = { x = 0 y = 0 }\n\t\t}\n\t}")
        tech_ = sk.parse_tech(block, {})
        self.assertNotIn("enable_equipments", "\n".join(sk.render("loco", tech_, "civilian_folder")))
        tech_["keep_equipment"] = True
        self.assertIn("enable_equipments = {\n\t\t\ttrain_equipment_1", "\n".join(sk.render("loco", tech_, "civilian_folder")))


class AsTdfTests(unittest.TestCase):
    def test_child_of_moved_technology_gets_its_own_gridbox(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "common" / "technologies").mkdir(parents=True)
            (root / "common" / "technology_tags").mkdir(parents=True)
            body = tech("silo", 0, 0, ["oil"]) + tech("oil", 1, 1, folder="industry_folder")
            (root / "common" / "technologies" / "industry.txt").write_text("technologies = {\n" + body + "}\n", encoding="utf-8")
            (root / "common" / "technology_tags" / "00_technology.txt").write_text(
                "technology_folders = {\n\tindustry_folder = {\n\t}\n\tcivilian_folder = {\n\t}\n}\n", encoding="utf-8")
            gui = ('guiTypes = {\n\tcontainerWindowType = {\n\t\tname = "industry_folder"\n' + gridbox("silo_tree", 1150) + "\t}\n}").split("\n")
            with patched_repo(root):
                self.assertEqual(sk.adopt_orphans(gui, "civilian_folder"), ["oil"])
                self.assertEqual(sk.adopt_orphans(gui, "civilian_folder"), [])  # повторно не добавляет
        text = "\n".join(gui)
        self.assertIn('name = "oil_tree"', text)
        self.assertEqual(text.count("position = { x = 1150"), 2)

    def test_layout_rules_are_skipped_for_tabs_copied_from_tdf(self):
        repo = SyntheticRepoTests()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            repo.build(root, gx_b=600)  # ветки перекрываются: для своей раскладки это ошибка
            (root / "interface" / "tdf_civilian_folder_frames.gfx").write_text(sk.VERBATIM_MARK + "\nspriteTypes = {\n}\n", encoding="utf-8")
            out = io.StringIO()
            with patched_repo(root), contextlib.redirect_stdout(out):
                code = sk.check()
        self.assertEqual(code, 0, out.getvalue())


class AdaptTableTests(unittest.TestCase):
    """Таблица 1960-2020 вкладки civilian."""

    def test_years_match_rows_and_every_technology_has_texts(self):
        data = sk.load_adapt(Path(__file__).resolve().parents[1] / "data" / "civilian_1960_2020.txt")
        self.assertEqual(len(data["techs"]), 140)
        self.assertEqual(sorted(data["labels"].values()), [str(y) for y in range(1960, 2025, 5)])
        for tid, row in data["techs"].items():
            self.assertTrue(row["name"] and row["desc"], tid)
            self.assertLessEqual(abs(int(row["year"]) - (1960 + (row["y"] + 2) * 2.5)), 3, tid)  # год у своей строки


class StartingTechTests(unittest.TestCase):
    def test_soviet_union_starts_with_civilian_technologies_up_to_1987(self):
        root = Path(__file__).resolve().parents[2]
        data = sk.load_adapt(root / "tools" / "data" / "civilian_1960_2020.txt")
        history = sk.read(root / "history" / "countries" / "SOV - Soviet union.txt")
        granted = set(re.findall(r"^\t(\w+) = 1$", history, re.M)) & set(data["techs"])
        self.assertEqual(granted, {tid for tid, row in data["techs"].items() if int(row["year"]) <= 1987})


class LocTests(unittest.TestCase):
    def test_write_and_load_roundtrip_with_bom(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x_l_english.yml"
            sk.write_loc(p, {"b_key": "B \u2014 text", "a_key": 'A "quoted"'.replace('"', '\\"')})
            raw = p.read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            self.assertNotIn(b"\r", raw)
            self.assertEqual(raw[3:].split(b"\n")[0], b"l_english:")
            self.assertEqual(sk.load_loc([p]), {"a_key": 'A \\"quoted\\"', "b_key": "B \u2014 text"})

    def test_gui_loc_keys_skip_placeholders_and_numbers(self):
        gui = ('guiTypes = {\n\tcontainerWindowType = {\n\t\tname = "techtree_civilian_folder_item"\n'
               '\t\ttext = "Happy-Go-Lucky-Tank"\n\t\ttext = "1985"\n\t\ttext = "CIVILIAN_TITLE_X"\n\t\tpdx_tooltip = "CIVILIAN_TITLE_X_DESC"\n\t}\n}\n')
        self.assertEqual(sk.gui_loc_keys(gui.split("\n"), "civilian_folder"), {"CIVILIAN_TITLE_X", "CIVILIAN_TITLE_X_DESC"})


class RepoCheckTests(unittest.TestCase):
    def test_transferred_files_pass_check(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = sk.check()
        self.assertEqual(code, 0, out.getvalue())


if __name__ == "__main__":
    unittest.main()
