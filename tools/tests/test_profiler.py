"""Тесты tools/profiler/* на синтетических дампах профайлера.

Формат дампа взят из документации TDF (docs/guides/profiling.md), реального дампа WOC нет. Ожидаемые числа
не берутся у разборщиков: они посчитаны заранее руками (sample) или независимо по дереву, из
которого записан дамп (оракул).

Запуск из корня репозитория: python3 -I -m unittest discover -s tools/tests
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import random
import re
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

PROFILER_DIR = Path(__file__).resolve().parents[1] / "profiler"


def load(name):
    spec = importlib.util.spec_from_file_location(name, PROFILER_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


profiler_decode = load("profiler_decode")
who_calls = load("who_calls")
subtree_breakdown = load("subtree_breakdown")


class N:
    """Узел дерева: метка, длительность в тиках по 100 нс, число входов, дети."""

    def __init__(self, label, ticks, entry=1, kids=()):
        self.label, self.ticks, self.entry, self.kids = label, ticks, entry, list(kids)


def dump(roots, header_ms=None, threads=None):
    """Записывает дерево в формате дампа: JSON с отступом в 4 пробела, ключ узла «<id>_<метка>»."""
    counter = [0]

    def put(parent, node, num_threads=None):
        key = f"{counter[0]}_{node.label}"
        counter[0] += 1
        body = {"duration": node.ticks, "entry": node.entry, "profiled": 1}
        if num_threads is not None:
            body["num_threads"] = num_threads
        parent[key] = body
        for kid in node.kids:
            put(body, kid)

    doc = {}
    if header_ms is not None:
        doc["duration_in_ms"] = header_ms
    for index, root in enumerate(roots):
        put(doc, root, threads if index == 0 else None)
    return json.dumps(doc, indent=4, separators=(",", " : ")) + "\n"


def sample():
    """Дерево, числа по которому посчитаны руками (тики по 100 нс, 10 000 тиков = 1 мс)."""
    return [
        N("non_assigned", 10_000_000, 1, [
            N("gamestate.daily", 4_000_000, 365, [
                N("common/on_actions/a.txt:10", 1_500_000, 365, [
                    N("and", 1_000_000, 365, [N("any_other_country", 800_000, 3650)]),
                    N("or", 200_000, 365),
                ]),
                N("common/on_actions/a.txt:10", 500_000, 100, [
                    N("and", 300_000, 100, [N("any_other_country", 300_000, 400)]),
                ]),
            ]),
            N("gamestate.hourly", 2_900_000, 8760),
        ]),
        N("scripted_gui.window", 500_000, 10, [
            N("not", 400_000, 10, [N("any_other_country", 100_000, 10)]),
        ]),
    ]


def walk(roots):
    """Узлы в прямом порядке вместе со списком предков от корня до родителя."""
    def rec(node, ancestors):
        yield node, ancestors
        for kid in node.kids:
            yield from rec(kid, ancestors + [node])
    for root in roots:
        yield from rec(root, [])


def own_ticks(node):
    return max(node.ticks - sum(kid.ticks for kid in node.kids), 0)


def expected_aggregate(roots):
    total, own, nodes, entries, edges = (defaultdict(int) for _ in range(5))
    for node, ancestors in walk(roots):
        total[node.label] += node.ticks
        own[node.label] += own_ticks(node)
        nodes[node.label] += 1
        entries[node.label] += node.entry
        if ancestors:
            edges[(ancestors[-1].label, node.label)] += node.ticks
    return total, own, nodes, entries, edges


def expected_chains(roots, subtree):
    total, own = defaultdict(int), defaultdict(int)
    for node, ancestors in walk(roots):
        index = next((i for i, a in enumerate(ancestors) if a.label == subtree), None)
        if index is None:
            continue
        chain = " > ".join(a.label for a in ancestors[index + 1:]) or "(direct)"
        total[chain] += node.ticks
        own[chain] += own_ticks(node)
    return total, own


def expected_callers(roots, label):
    result = {}
    for node, ancestors in walk(roots):
        if node.label != label:
            continue
        parent = "(root)"
        for ancestor in reversed(ancestors):
            if ancestor.label not in who_calls.PRIMITIVES:
                parent = ancestor.label
                break
        record = result.setdefault(parent, [0, 0, 0])
        record[0] += node.ticks
        record[1] += 1
        record[2] += node.entry
    return result


def expected_under(roots, target):
    rows = {}
    target_nodes = target_ticks = 0
    for node, ancestors in walk(roots):
        if node.label == target:
            target_nodes += 1
            target_ticks += node.ticks
        elif any(a.label == target for a in ancestors):
            row = rows.setdefault(node.label, [0, 0, 0, 0])
            row[0] += node.ticks
            row[1] += own_ticks(node)
            row[2] += 1
            row[3] += node.entry
    return rows, target_nodes, target_ticks


LABELS = ["and", "or", "not", "if", "limit", "any_other_country", "check_variable", "has_idea",
          "common/on_actions/a.txt:10", "common/on_actions/b.txt:20", "gamestate.daily", "CAIPoliticalMinister"]


def random_forest(rng, roots=3, depth=5):
    """Родитель всегда не короче суммы детей, как в настоящем дампе."""
    def make(level):
        kids = [make(level + 1) for _ in range(rng.randint(0, 3 if level < depth else 0))]
        ticks = sum(kid.ticks for kid in kids) + rng.randint(1, 5000)
        return N(rng.choice(LABELS), ticks, rng.randint(1, 100), kids)
    return [make(0) for _ in range(roots)]


NUM = r"[\d,]+(?:\.\d+)?"


def num(text):
    return float(text.replace(",", ""))


def rows_after(output, header_pattern, row_pattern):
    """Строки таблицы после заголовка, совпавшего с header_pattern, до пустой строки."""
    lines = output.splitlines()
    start = next(i for i, line in enumerate(lines) if re.search(header_pattern, line))
    rows = []
    for line in lines[start + 1:]:
        if not line.strip():
            break
        match = re.match(row_pattern, line)
        if match:
            rows.append(match.groups())
    return rows


def run(tool, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = tool.main(argv)
    return code, out.getvalue(), err.getvalue()


class DumpCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def write(self, name, text, newline="\n"):
        path = self.dir / name
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text.replace("\n", newline))
        return str(path)


class FixtureTests(DumpCase):
    def test_dump_is_valid_json_with_unique_node_keys(self):
        text = dump(sample(), header_ms=1000, threads=2)
        doc = json.loads(text)
        self.assertEqual(doc["duration_in_ms"], 1000)
        self.assertIn('    "0_non_assigned" : {', text)
        keys = re.findall(r'^\s*"(\d+)_[^"]+" : \{$', text, re.M)
        self.assertEqual(len(keys), 13)
        self.assertEqual(len(set(keys)), 13)


class ProfilerDecodeTests(DumpCase):
    def setUp(self):
        super().setUp()
        self.log = self.write("profiler.log", dump(sample(), header_ms=1000, threads=2))

    def test_self_and_total_tables(self):
        code, out, _ = run(profiler_decode, [self.log, "--top", "20", "--quiet"])
        self.assertEqual(code, 0)
        row = r"^\s*(%s)\s+(%s)%%\s+(%s)\s+(%s)\s+(.+)$" % (NUM, NUM, NUM, NUM)
        own = {m[4]: (num(m[0]), num(m[1]), int(num(m[2])), int(num(m[3])))
               for m in rows_after(out, r"^=== self time", row)}
        total = {m[4]: (num(m[0]), num(m[1]), int(num(m[2])), int(num(m[3])))
                 for m in rows_after(out, r"^=== total time", row)}
        # метка: (мс, % прогона, узлов, входов)
        self.assertEqual(own["non_assigned"], (310.0, 31.0, 1, 1))
        self.assertEqual(own["gamestate.hourly"], (290.0, 29.0, 1, 8760))
        self.assertEqual(own["gamestate.daily"], (200.0, 20.0, 1, 365))
        self.assertEqual(own["any_other_country"], (120.0, 12.0, 3, 4060))
        self.assertEqual(own["common/on_actions/a.txt:10"], (50.0, 5.0, 2, 465))
        self.assertEqual(own["not"], (30.0, 3.0, 1, 10))
        self.assertEqual(own["and"], (20.0, 2.0, 2, 465))
        self.assertEqual(own["scripted_gui.window"], (10.0, 1.0, 1, 10))
        self.assertEqual(total["non_assigned"], (1000.0, 100.0, 1, 1))
        self.assertEqual(total["gamestate.daily"], (400.0, 40.0, 1, 365))
        self.assertEqual(total["common/on_actions/a.txt:10"], (200.0, 20.0, 2, 465))
        self.assertEqual(total["and"], (130.0, 13.0, 2, 465))
        self.assertEqual(total["not"], (40.0, 4.0, 1, 10))
        # метки без разрывов: id отброшен, две «a.txt:10» слились в одну строку
        self.assertEqual(len(own), 9)
        order = list(own)
        self.assertLess(order.index("gamestate.daily"), order.index("any_other_country"))

    def test_header_lines(self):
        _, out, _ = run(profiler_decode, [self.log, "--quiet"])
        self.assertIn("profiler dump: non_assigned  run 1.0 s (1,000 ms)", out)
        self.assertIn("threads 2, root trees in file 2", out)
        self.assertIn("9 distinct labels after stripping node ids", out)

    def test_who_lists_direct_parents(self):
        _, out, _ = run(profiler_decode, [self.log, "--who", "any_other_country", "--quiet"])
        rows = rows_after(out, r"^\s*ms under it", r"^\s*(%s)\s+(%s)\s+(.+)$" % (NUM, NUM))
        self.assertEqual([(num(a), int(num(b)), c) for a, b, c in rows], [(110.0, 465, "and"), (10.0, 10, "not")])

    def test_who_unknown_label_hints(self):
        _, out, _ = run(profiler_decode, [self.log, "--who", "nope", "--quiet"])
        self.assertIn("(no edges; check the label spelling)", out)

    def test_subtree_paths(self):
        _, out, _ = run(profiler_decode, [self.log, "--subtree", "gamestate.daily", "--quiet"])
        rows = rows_after(out, r"^=== under gamestate.daily", r"^\s*(%s)\s+(%s)\s+(.+)$" % (NUM, NUM))
        # путь это цепочка предков между корнем поддерева и узлом; в строке суммируются дети цепочки
        self.assertEqual([(num(a), num(b), c) for a, b, c in rows], [
            (200.0, 50.0, "(direct)"),
            (150.0, 40.0, "common/on_actions/a.txt:10"),
            (110.0, 110.0, "common/on_actions/a.txt:10 > and"),
        ])

    def test_folded_stacks_and_min_ms_unit(self):
        everything = self.dir / "all.folded"
        run(profiler_decode, [self.log, "--folded", str(everything), "--quiet"])
        lines = everything.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 13)
        self.assertIn("non_assigned;gamestate.daily;common/on_actions/a.txt:10;and;any_other_country 800000", lines)
        # 25 мс это 250 000 тиков: проходят узлы с собственным временем от 250 000 тиков
        pruned = self.dir / "pruned.folded"
        _, out, _ = run(profiler_decode, [self.log, "--folded", str(pruned), "--min-ms", "25", "--quiet"])
        kept = pruned.read_text(encoding="utf-8").splitlines()
        self.assertEqual(sorted(int(line.rsplit(" ", 1)[1]) for line in kept),
                         [300000, 300000, 300000, 800000, 2000000, 2900000, 3100000])
        self.assertIn("folded stacks written: 7", out)

    def test_json_output(self):
        target = self.dir / "out.json"
        run(profiler_decode, [self.log, "--json", str(target), "--quiet"])
        payload = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(payload["stats"]["duration_ms"], 1000)
        self.assertEqual(payload["stats"]["num_threads"], 2)
        self.assertEqual(payload["stats"]["roots"], 2)
        self.assertEqual(payload["stats"]["root_label"], "non_assigned")
        self.assertEqual(payload["labels"][0]["label"], "non_assigned")
        self.assertAlmostEqual(payload["labels"][0]["self_ms"], 310.0)
        edge = next(e for e in payload["edges"] if (e["parent"], e["child"]) == ("and", "any_other_country"))
        self.assertAlmostEqual(edge["total_ms"], 110.0)

    def test_run_length_falls_back_to_first_root_without_header(self):
        path = self.write("noheader.log", dump(sample()))
        _, run_ms, stats = profiler_decode.decode(path, progress=False)
        self.assertEqual(run_ms, 1000.0)
        self.assertIsNone(stats["duration_ms"])

    def test_crlf_dump_gives_same_numbers(self):
        crlf = self.write("crlf.log", dump(sample(), header_ms=1000), newline="\r\n")
        self.assertEqual(profiler_decode.decode(crlf, progress=False)[0]["self"],
                         profiler_decode.decode(self.log, progress=False)[0]["self"])

    def test_child_longer_than_parent_does_not_go_negative(self):
        path = self.write("odd.log", dump([N("p", 100, 1, [N("c", 150, 1)])]))
        agg = profiler_decode.decode(path, progress=False)[0]
        self.assertEqual(agg["self"]["p"], 0)
        self.assertEqual(agg["self"]["c"], 150)


class WhoCallsTests(DumpCase):
    def setUp(self):
        super().setUp()
        self.log = self.write("profiler.log", dump(sample(), header_ms=1000))

    def test_callers_skip_boolean_connectives(self):
        code, out, _ = run(who_calls, [self.log, "--label", "any_other_country"])
        self.assertEqual(code, 0)
        self.assertIn("wall-clock run: 1.0 s | occurrences: 3 | 0.1 s of CPU", out)
        rows = rows_after(out, r"calling label$", r"^\s*(%s)\s+(\d+)\s+(\d+)\s+(.+)$" % NUM)
        self.assertEqual([(num(a), int(b), int(c), d) for a, b, c, d in rows], [
            (110.0, 2, 4050, "common/on_actions/a.txt:10"),
            (10.0, 1, 10, "scripted_gui.window"),
        ])

    def test_only_connectives_above_means_root(self):
        path = self.write("p.log", dump([N("and", 100, 1, [N("or", 90, 1, [N("any_other_country", 50, 1)])])]))
        agg, occurrences, total, _, _ = who_calls.collect(path, "any_other_country")
        self.assertEqual(dict(agg), {"(root)": [50, 1, 1]})
        self.assertEqual((occurrences, total), (1, 50))

    def test_unknown_label_hints(self):
        code, out, _ = run(who_calls, [self.log, "--label", "nope"])
        self.assertEqual(code, 0)
        self.assertIn("(метка не найдена: проверьте написание)", out)


class SubtreeBreakdownTests(DumpCase):
    def setUp(self):
        super().setUp()
        self.log = self.write("profiler.log", dump(sample(), header_ms=1000))

    def test_everything_under_a_node(self):
        code, out, _ = run(subtree_breakdown, [self.log, "--under", "gamestate.daily"])
        self.assertEqual(code, 0)
        self.assertIn("wall-clock run: 1.0 s | target appeared 1 times, 0.4 s of CPU", out)
        rows = rows_after(out, r"total_ms\s+self_ms", r"^\s*(%s)\s+(%s)\s+(\d+)\s+(\d+)\s+(.+)$" % (NUM, NUM))
        self.assertEqual([(num(a), num(b), int(c), int(d), e) for a, b, c, d, e in rows], [
            (200.0, 50.0, 2, 465, "common/on_actions/a.txt:10"),
            (130.0, 20.0, 2, 465, "and"),
            (110.0, 110.0, 2, 4050, "any_other_country"),
            (20.0, 20.0, 1, 365, "or"),
        ])
        self.assertIn("4 distinct labels under gamestate.daily", out)
        self.assertIn("target CPU is 40.0% of wall time", out)

    def test_csv(self):
        target = self.dir / "out.csv"
        run(subtree_breakdown, [self.log, "--under", "gamestate.daily", "--csv", str(target)])
        lines = target.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "label,total_ms,self_ms,nodes,entries")
        self.assertIn("common/on_actions/a.txt:10,200.0,50.0,2,465", lines)
        self.assertEqual(len(lines), 5)

    def test_comma_in_label_does_not_break_csv(self):
        path = self.write("c.log", dump([N("t", 500, 1, [N("a,b", 100, 1)])]))
        target = self.dir / "c.csv"
        run(subtree_breakdown, [path, "--under", "t", "--csv", str(target)])
        self.assertIn("a;b,0.0,0.0,1,1", target.read_text(encoding="utf-8").splitlines())

    def test_child_longer_than_parent_does_not_go_negative(self):
        path = self.write("odd.log", dump([N("t", 500, 1, [N("p", 100, 1, [N("c", 150, 1)])])]))
        rows, _ = subtree_breakdown.breakdown(path, "t")
        self.assertEqual({r[0]: r[2] for r in rows}, {"p": 0, "c": 150})

    def test_unknown_node_hints(self):
        code, out, _ = run(subtree_breakdown, [self.log, "--under", "nope"])
        self.assertEqual(code, 0)
        self.assertIn("(узел не найден: проверьте написание)", out)


class ErrorHandlingTests(DumpCase):
    TOOLS = [(profiler_decode, []), (who_calls, ["--label", "x"]), (subtree_breakdown, ["--under", "x"])]

    def test_missing_file_is_exit_2(self):
        for tool, extra in self.TOOLS:
            code, out, err = run(tool, [str(self.dir / "нет.log")] + extra)
            self.assertEqual((code, out), (2, ""), tool.__name__)
            self.assertIn("не файл", err)

    def test_file_without_nodes_is_exit_3_not_silent_zeros(self):
        path = self.write("time.log", "not a profiler dump\nat all\n")
        for tool, extra in self.TOOLS:
            code, out, err = run(tool, [path] + extra)
            self.assertEqual((code, out), (3, ""), tool.__name__)
            self.assertIn("ни одного узла", err)

    def test_help_prints_without_format_errors(self):
        for tool, _ in self.TOOLS:
            with contextlib.redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as raised:
                tool.main(["--help"])
            self.assertEqual(raised.exception.code, 0, tool.__name__)
            self.assertIn("Запуск", out.getvalue())


class RandomForestTests(DumpCase):
    """Тот же оракул на случайных лесах: разборщики обязаны совпасть с ним до тика."""

    def forests(self):
        rng = random.Random(20261208)
        for number in range(6):
            roots = random_forest(rng, roots=rng.randint(1, 4), depth=rng.randint(2, 6))
            yield number, roots, self.write(f"r{number}.log", dump(roots, header_ms=123456, threads=4))

    def test_profiler_decode_matches_oracle(self):
        for number, roots, path in self.forests():
            agg = profiler_decode.decode(path, progress=False)[0]
            total, own, nodes, entries, edges = expected_aggregate(roots)
            for name, got, want in [("total", agg["total"], total), ("self", agg["self"], own),
                                    ("nodes", agg["nodes"], nodes), ("entries", agg["entries"], entries),
                                    ("edges", agg["edges"], edges)]:
                self.assertEqual(dict(got), dict(want), f"лес {number}: {name}")
            for label in ("gamestate.daily", "and", "common/on_actions/a.txt:10"):
                agg = profiler_decode.decode(path, progress=False, subtree=label)[0]
                chain_total, chain_own = expected_chains(roots, label)
                self.assertEqual(dict(agg["subtotal"]), dict(chain_total), f"лес {number}: цепочки {label}")
                self.assertEqual(dict(agg["subself"]), dict(chain_own), f"лес {number}: цепочки {label}, self")

    def test_who_calls_matches_oracle(self):
        for number, roots, path in self.forests():
            for label in LABELS:
                agg, occurrences, total, wall, nodes = who_calls.collect(path, label)
                want = expected_callers(roots, label)
                self.assertEqual({k: list(v) for k, v in agg.items()}, want, f"лес {number}: {label}")
                self.assertEqual(occurrences, sum(v[1] for v in want.values()))
                self.assertEqual(total, sum(v[0] for v in want.values()))
                self.assertEqual(wall, 123456)

    def test_subtree_breakdown_matches_oracle(self):
        for number, roots, path in self.forests():
            for label in LABELS:
                rows, info = subtree_breakdown.breakdown(path, label)
                want, target_nodes, target_ticks = expected_under(roots, label)
                self.assertEqual({r[0]: list(r[1:]) for r in rows}, want, f"лес {number}: {label}")
                self.assertEqual((info["target_nodes"], info["target_ticks"]), (target_nodes, target_ticks))
                totals = [r[1] for r in rows]
                self.assertEqual(totals, sorted(totals, reverse=True))


if __name__ == "__main__":
    unittest.main()
