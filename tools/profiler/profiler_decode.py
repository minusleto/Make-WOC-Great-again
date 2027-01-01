#!/usr/bin/env python3
"""
profiler_decode.py: разбор profiler.log Hearts of Iron IV, куда ушло время.

Перенесено из TDF (mdredux/tools/analysis) с исправлениями, список в docs/guides/profiling.md.
На реальном дампе WOC не проверено.

Формат по документации TDF: дерево с отступом в четыре пробела, узел выглядит как
`"<id>_<метка>" : { "duration" : <тики>, "entry" : <входов>, ... }`. Числовой id уникален для
каждого узла, поэтому одно и то же место скрипта встречается под новым id при каждом вызове, и в
сыром дампе миллионы «разных» узлов. Отбросить id и свернуть по метке значит превратить дамп в
ответ.

`duration` измеряется тиками по 100 нс (мс = тики / 1e4), а не наносекундами. Файл читается
построчно и не загружается как JSON, поэтому большой дамп не требует много памяти.

`self` это собственная длительность узла за вычетом детей: таблица self показывает, где реально
тратился процессор, а не кто просто вызывал. `total` включает детей.

Запуск
    python3 -I tools/profiler/profiler_decode.py profiler.log
    python3 -I tools/profiler/profiler_decode.py profiler.log --top 40
    python3 -I tools/profiler/profiler_decode.py profiler.log --folded out.folded --min-ms 1
    python3 -I tools/profiler/profiler_decode.py profiler.log --json out.json

`--folded` пишет свёрнутые стеки для speedscope.app и flamegraph.pl, `--min-ms` отбрасывает стеки
с собственным временем меньше порога. `--who МЕТКА` печатает прямых вызывающих; если метка прячется
за and/or/not, удобнее who_calls.py. `--subtree МЕТКА` разбирает поддерево по цепочкам предков:
строка это цепочка кадров от корня поддерева, в ней суммируются узлы, чьим родителем служит
последний кадр цепочки, а «(direct)» это прямые дети корня поддерева.

Коды возврата: 0 успех, 2 файла нет, 3 в файле не найдено ни одного узла.
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict

LINE_RE = re.compile(r'^"([^"]+)"\s*:\s*(.*)$')
ID_RE = re.compile(r'^\d+_')
# Длительности узлов в тиках по 100 нс, не в наносекундах: duration_in_ms из заголовка равен
# duration / 1e7, то есть duration * 100 нс / 1e6.
TICKS_TO_MS = 1e-4


class Node:
    __slots__ = ("label", "total", "entry", "child_sum", "depth")

    def __init__(self, label, depth):
        self.label = label
        self.total = 0
        self.entry = 0
        self.child_sum = 0
        self.depth = depth


def decode(path, min_self_ticks=None, folded_path=None, progress=True, subtree=None):
    """Читает дамп потоком. Возвращает (агрегаты, длительность прогона в мс, статистика)."""
    total = defaultdict(int)
    self_time = defaultdict(int)
    nodes = defaultdict(int)
    entry_sum = defaultdict(int)
    max_depth = defaultdict(int)
    edges = defaultdict(int)
    sub_total = defaultdict(int)
    sub_self = defaultdict(int)

    stack = []
    root_total = 0
    root_label = None
    header_ms = None
    num_threads = None
    roots = 0
    size = os.path.getsize(path)
    folded = open(folded_path, "w", encoding="utf-8", newline="\n") if folded_path else None
    folded_lines = 0
    lines = 0

    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            lines += 1
            if progress and lines % 2000000 == 0:
                print(f"  ... {lines // 1000000}M lines", file=sys.stderr)
            line = raw.strip()
            if not line:
                continue

            if line.startswith('"'):
                match = LINE_RE.match(line)
                if match:
                    key, value = match.group(1), match.group(2)
                    if value.startswith("{"):
                        stack.append(Node(ID_RE.sub("", key), len(stack)))
                    elif stack:
                        leaf = value.rstrip(",").strip()
                        if key == "duration":
                            try:
                                stack[-1].total = int(leaf)
                            except ValueError:
                                pass
                        elif key == "entry":
                            try:
                                stack[-1].entry = int(leaf)
                            except ValueError:
                                pass
                        elif key == "num_threads" and num_threads is None:
                            try:
                                num_threads = int(leaf)
                            except ValueError:
                                pass
                    else:
                        leaf = value.rstrip(",").strip()
                        if key == "duration_in_ms" and header_ms is None:
                            try:
                                header_ms = int(leaf)
                            except ValueError:
                                pass

            if "}" in line:
                for _ in range(line.count("}")):
                    if not stack:
                        break
                    node = stack.pop()
                    own = node.total - node.child_sum
                    if own < 0:
                        own = 0
                    label = node.label
                    total[label] += node.total
                    self_time[label] += own
                    nodes[label] += 1
                    entry_sum[label] += node.entry
                    if node.depth > max_depth[label]:
                        max_depth[label] = node.depth
                    if stack:
                        stack[-1].child_sum += node.total
                        edges[(stack[-1].label, label)] += node.total
                        if subtree is not None:
                            for index, ancestor in enumerate(stack):
                                if ancestor.label == subtree:
                                    chain = " > ".join(m.label for m in stack[index + 1:]) or "(direct)"
                                    sub_total[chain] += node.total
                                    sub_self[chain] += own
                                    break
                    else:
                        roots += 1
                        if roots == 1:
                            root_total = node.total
                            root_label = label
                    if folded is not None and own >= (min_self_ticks or 0):
                        names = [n.label for n in stack]
                        names.append(label)
                        folded.write(";".join(names) + " " + str(own) + "\n")
                        folded_lines += 1

    if folded is not None:
        folded.close()
    stats = {
        "lines": lines,
        "bytes": size,
        "root_label": root_label,
        "root_total_ticks": root_total,
        "root_total_ms": root_total * TICKS_TO_MS,
        "duration_ms": header_ms,
        "num_threads": num_threads,
        "roots": roots,
        "distinct_labels": len(total),
        "folded_lines": folded_lines,
    }
    agg = {
        "total": total,
        "self": self_time,
        "nodes": nodes,
        "entries": entry_sum,
        "depth": max_depth,
        "edges": edges,
        "subtotal": sub_total,
        "subself": sub_self,
    }
    run_ms = header_ms if header_ms else root_total * TICKS_TO_MS
    return agg, run_ms, stats


def render(agg, run_ms, stats, top, who=(), subtree=None):
    out = []
    add = out.append
    add(f"profiler dump: {stats['root_label']}  run {run_ms / 1000:,.1f} s "
        f"({stats['duration_ms'] or 0:,} ms)")
    add(f"  file {stats['bytes'] / 1e6:,.0f} MB, {stats['lines']:,} lines, "
        f"{stats['distinct_labels']:,} distinct labels after stripping node ids")
    add(f"  threads {stats['num_threads']}, root trees in file {stats['roots']}")
    if stats["folded_lines"]:
        add(f"  folded stacks written: {stats['folded_lines']:,}")
    add("  durations are per-thread CPU time in 100 ns ticks, so a label can add up")
    add("  past the run time when the work is spread over threads.")
    add("")
    total = agg["total"]
    self_time = agg["self"]
    nodes = agg["nodes"]
    entries = agg["entries"]
    edges = agg["edges"]

    for wanted in who:
        add(f"=== who calls {wanted} ===")
        add(f"{'ms under it':>14}  {'entries':>14}  caller")
        parents = sorted(
            ((value, parent) for (parent, child), value in edges.items() if child == wanted),
            reverse=True,
        )[:top]
        if not parents:
            add("  (no edges; check the label spelling)")
        for value, parent in parents:
            add(f"{value * TICKS_TO_MS:>14,.1f}  {entries.get(parent, 0):>14,}  {parent[:110]}")
        add("")

    add("=== self time (where the CPU went) ===")
    add(f"{'ms':>14}  {'% of run':>9}  {'nodes':>10}  {'entries':>14}  label")
    for label, value in sorted(self_time.items(), key=lambda kv: -kv[1])[:top]:
        pct = (value * TICKS_TO_MS / run_ms * 100) if run_ms else 0
        add(f"{value * TICKS_TO_MS:>14,.1f}  {pct:>8.1f}%  {nodes[label]:>10,}  "
            f"{entries[label]:>14,}  {label[:110]}")
    add("")
    add("=== total time (call-tree weight) ===")
    add(f"{'ms':>14}  {'% of run':>9}  {'nodes':>10}  {'entries':>14}  label")
    for label, value in sorted(total.items(), key=lambda kv: -kv[1])[:top]:
        pct = (value * TICKS_TO_MS / run_ms * 100) if run_ms else 0
        add(f"{value * TICKS_TO_MS:>14,.1f}  {pct:>8.1f}%  {nodes[label]:>10,}  "
            f"{entries[label]:>14,}  {label[:110]}")
    add("")
    if subtree:
        add(f"=== under {subtree}: paths by total time ===")
        add(f"{'ms':>14}  {'own ms':>12}  path below the root")
        for chain, value in sorted(agg["subtotal"].items(), key=lambda kv: -kv[1])[:top]:
            own = agg["subself"].get(chain, 0) * TICKS_TO_MS
            add(f"{value * TICKS_TO_MS:>14,.1f}  {own:>12,.1f}  {chain[:104]}")
        add("")
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("log", help="путь к profiler.log")
    parser.add_argument("--top", type=int, default=25, help="строк в каждой таблице (по умолчанию 25)")
    parser.add_argument("--folded", metavar="PATH", help="записать свёрнутые стеки для speedscope/flamegraph.pl")
    parser.add_argument("--min-ms", type=float, default=0.0,
                        help="вместе с --folded: отбросить стеки с собственным временем меньше этого (мс)")
    parser.add_argument("--json", metavar="PATH", help="записать агрегатные таблицы в JSON")
    parser.add_argument("--who", action="append", default=[], metavar="LABEL",
                        help="также напечатать прямых вызывающих эту метку; можно повторять")
    parser.add_argument("--subtree", metavar="LABEL",
                        help="также разобрать поддерево этой метки по цепочкам предков")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if not os.path.isfile(args.log):
        print(f"не файл: {args.log}", file=sys.stderr)
        return 2

    # --min-ms в миллисекундах, а длительности узлов в тиках по 100 нс.
    min_self_ticks = round(args.min_ms / TICKS_TO_MS) if args.folded else None
    agg, run_ms, stats = decode(
        args.log,
        min_self_ticks=min_self_ticks,
        folded_path=args.folded,
        progress=not args.quiet,
        subtree=args.subtree,
    )
    if not stats["distinct_labels"]:
        print("в файле не найдено ни одного узла: это точно profiler.log?", file=sys.stderr)
        return 3
    print(render(agg, run_ms, stats, args.top, args.who, args.subtree))

    if args.json:
        payload = {
            "stats": stats,
            "labels": [
                {
                    "label": label,
                    "total_ms": agg["total"][label] * TICKS_TO_MS,
                    "self_ms": agg["self"][label] * TICKS_TO_MS,
                    "nodes": agg["nodes"][label],
                    "entries": agg["entries"][label],
                    "depth": agg["depth"][label],
                }
                for label in sorted(agg["total"], key=lambda k: -agg["self"][k])
            ],
            "edges": [
                {"parent": parent, "child": child, "total_ms": value * TICKS_TO_MS}
                for (parent, child), value in agg["edges"].items()
            ],
        }
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        print(f"\nwrote {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
