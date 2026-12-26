"""Уран, АЭС и обогатительные заводы в history/states совпадают с таблицами docs/."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def table(doc):
    """state id -> значения числовых колонок после колонки «Тег»."""
    rows = {}
    for line in (ROOT / "docs" / doc).read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.split("|")][1:-1]
        if len(cells) >= 4 and re.match(r"\d+ ", cells[1]):
            rows[int(cells[1].split()[0])] = cells[3:]
    return rows


def states(key):
    found = {}
    for path in (ROOT / "history/states").glob("*.txt"):
        text = re.sub(r"#[^\n]*", "", path.read_text(encoding="utf-8-sig"))
        state = int(re.search(r"\bid\s*=\s*(\d+)", text).group(1))
        values = re.findall(rf"\b{key}\s*=\s*(\d+)", text)
        if values:
            found[state] = sum(map(int, values))
    return found


class EnergyStatesTest(unittest.TestCase):
    def check(self, key, doc, column):
        expected = {s: int(v[column]) for s, v in table(doc).items() if int(v[column])}
        self.assertTrue(expected)
        self.assertEqual(states(key), expected)

    def test_uranium(self):
        self.check("uranium", "energy-uranium-1988.md", 0)

    def test_nuclear_plants(self):
        self.check("woc_pp_nuclear", "energy-nuclear-1988.md", 0)

    def test_enrichment_plants(self):
        self.check("woc_pp_enrichment", "energy-nuclear-1988.md", 1)


if __name__ == "__main__":
    unittest.main()
