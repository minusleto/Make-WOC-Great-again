"""Уран в history/states совпадает с таблицей docs/energy-uranium-1988.md."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def table():
    rows = {}
    for line in (ROOT / "docs/energy-uranium-1988.md").read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) == 8 and re.match(r"\d+ ", cells[2]):
            rows[int(cells[2].split()[0])] = int(cells[4])
    return rows


def states():
    found = {}
    for path in (ROOT / "history/states").glob("*.txt"):
        text = re.sub(r"#[^\n]*", "", path.read_text(encoding="utf-8-sig"))
        state = int(re.search(r"\bid\s*=\s*(\d+)", text).group(1))
        values = re.findall(r"\buranium\s*=\s*(\d+)", text)
        if values:
            found[state] = sum(map(int, values))
    return found


class UraniumStatesTest(unittest.TestCase):
    def test_states_match_table(self):
        self.assertTrue(table())
        self.assertEqual(states(), table())


if __name__ == "__main__":
    unittest.main()
