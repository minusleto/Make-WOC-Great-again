"""Тесты tools/base_map.py на синтетическом дереве.

Запуск из корня репозитория: python3 -I -m unittest discover -s tools/tests
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from typing import Union

MODULE_PATH = Path(__file__).resolve().parents[1] / "base_map.py"
_spec = importlib.util.spec_from_file_location("base_map", MODULE_PATH)
base_map = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base_map)


def write(root: Path, rel: str, content: Union[str, bytes] = "", bom: bool = False) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    data = content.encode("utf-8") if isinstance(content, str) else content
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + data)


def make_tree(root: Path) -> None:
    write(root, "descriptor.mod", 'name="T"\nreplace_path="events"\nreplace_path="common/decisions"\n'
          'replace_path="common/decisions/"\nreplace_path="common/decisions/categories"\n'
          'replace_path="common/ideas"\nreplace_path="common/ai_strategy_plan"\nreplace_path="common/ai_strategy_plans"\n'
          'replace_path="gfx/interface"\n')
    write(root, "common/ideas/a.txt", "x = 1\n")
    write(root, "common/ideas/crlf.txt", b"a = 1\r\nb = 2\r\n")
    write(root, "common/ai_strategy_plans/p.txt", "")
    write(root, "common/defines/00_defines.lua", 'NGame = {\n\tSTART_DATE = "1988.1.1.12",\n\tTENSION_TIME_SCALE_START_DATE = "1936.1.1.12",\n}\n')
    write(root, "common/technologies/t.txt", "a = {\n\tstart_year = 1936\n}\nb = {\n\tstart_year = 1960\n}\nc = {\n\tstart_year = 1990\n}\n#\tstart_year = 1936\n")
    write(root, "common/units/equipment/e.txt", "equipment = {\n\tyear = 1936\n}\n")
    write(root, "common/country_tags/00_countries.txt", 'AAA = "countries/A.txt"\nCCC = "countries/C.txt"\n')
    write(root, "common/bookmarks/b.txt", 'bookmarks = {\n\tbookmark = {\n\t\tname = "GATHERING_STORM_NAME"\n\t\tdate = 1988.1.1.12\n'
          '\t\tpicture = "GFX_select_date_1936"\n\t\tdefault_country = "SOV"\n\t\t"AAA"={\n\t\t}\n\t}\n}\n')
    write(root, "history/countries/AAA - Alpha.txt", 'capital = 1\nlast_election = "1936.1.1"\n#set_#oob = "AAA_1936"\nset_oob = "AAA_1988"\n', bom=True)
    write(root, "history/countries/AAA - Alpha two.txt", "capital = 2\n")
    write(root, "history/countries/BBB - Beta.txt", "capital = 3\n")
    write(root, "history/states/1-One.txt", "state = {\n\thistory = {\n\t\towner = AAA\n\t}\n}\n")
    write(root, "history/states/1-Dup.txt", "state = {\n\thistory = {\n\t\towner = BBB\n\t}\n}\n")
    write(root, "localisation/english/x_l_english.yml", 'l_english:\n k:0 "text"\n k2:0 "text2"\n', bom=True)
    write(root, "localisation/english/bad_l_english.yml", ' k:0 "no header"\n')
    write(root, "localisation/loose_l_english.yml", "l_english:\n", bom=True)
    write(root, "README.md", "не часть мода")
    write(root, "tools/skip.txt", "не часть мода")


def row(report: str, first_cell: str) -> str:
    for line in report.splitlines():
        if line.startswith(f"| {first_cell} |"):
            return line
    raise AssertionError(f"в отчёте нет строки {first_cell}")


class BaseMapTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        make_tree(self.root)
        self.report = base_map.build_report(self.root)

    def test_service_files_are_not_part_of_the_map(self) -> None:
        self.assertIn("17 файлов", self.report)
        self.assertNotIn("skip.txt", self.report)

    def test_replace_path_notes(self) -> None:
        self.assertIn("каталога `events` нет в репозитории", row(self.report, "`events`"))
        self.assertIn("каталога `gfx` нет в репозитории", row(self.report, "`gfx/interface`"))
        self.assertIn("указан 2 раза", row(self.report, "`common/decisions`"))
        self.assertIn("внутри `common/decisions`", row(self.report, "`common/decisions/categories`"))
        self.assertIn("возможно опечатка", row(self.report, "`common/ai_strategy_plan`"))
        self.assertIn("| 2 |", row(self.report, "`common/ideas`"))

    def test_empty_files_are_counted(self) -> None:
        self.assertIn("Файлов-заглушек (0 байт) во всей базе: 1", self.report)
        self.assertIn("все файлы пустые", self.report)

    def test_start_dates_and_bookmarks(self) -> None:
        self.assertIn("`START_DATE` = 1988.1.1.12", self.report)
        self.assertIn("`TENSION_TIME_SCALE_START_DATE` = 1936.1.1.12 (старше старта)", self.report)
        self.assertIn("`GATHERING_STORM_NAME` | 1988.1.1.12 | SOV | `GFX_select_date_1936` | 1 |", self.report)

    def test_traces_of_1936(self) -> None:
        self.assertIn("Строк с датами 1930–1949 в скриптах: 2", self.report)
        self.assertIn("Технологии, `start_year`: всего 3: до 1946 — 1; 1947–1987 — 1; с 1988 — 1", self.report)
        self.assertIn("Техника, записи `year`: всего 1: до 1946 — 1; 1947–1987 — 0; с 1988 — 0", self.report)
        self.assertIn("активных `set_*oob` — 1, закомментированных — 1", self.report)
        self.assertIn("Закладки с ванильными ключами или картинками 1936/1939: 1 из 1", self.report)

    def test_countries_and_states(self) -> None:
        self.assertIn("Дубли тегов в `history/countries`: AAA", self.report)
        self.assertIn("Теги в списке без файла истории: CCC; файлы истории без тега в списке: BBB", self.report)
        self.assertIn("Штатов: 2; тегов-владельцев: 2", self.report)
        self.assertIn("Дубли номеров штатов: 1", self.report)

    def test_format_checks(self) -> None:
        self.assertIn("CRLF в 1 из 17 текстовых файлов", self.report)
        self.assertIn("у yml 2 из 3", self.report)
        self.assertIn("без заголовка `l_<язык>:` первой строкой: localisation/english/bad_l_english.yml", self.report)

    def test_localisation_table(self) -> None:
        self.assertIn("Языки: english. Файлов: 3, ключей: 3", self.report)
        self.assertIn("файлы прямо в папке: loose_l_english.yml", row(self.report, "`localisation`"))

    def test_report_is_deterministic(self) -> None:
        self.assertEqual(self.report, base_map.build_report(self.root))

    def test_write_and_check_cycle(self) -> None:
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            self.assertEqual(base_map.main(["--root", str(self.root), "--check"]), 1)
            self.assertEqual(base_map.main(["--root", str(self.root), "--write"]), 0)
            self.assertEqual(base_map.main(["--root", str(self.root), "--check"]), 0)
            write(self.root, "common/ideas/new.txt", "y = 2\n")
            self.assertEqual(base_map.main(["--root", str(self.root), "--check"]), 1)
        written = (self.root / "docs" / "base-map.md").read_bytes()
        self.assertNotIn(b"\r\n", written)


if __name__ == "__main__":
    unittest.main()
