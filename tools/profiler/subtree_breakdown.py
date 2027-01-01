#!/usr/bin/env python3
"""
subtree_breakdown.py: всё, что стоит внутри одного узла движка в дампе профайлера.

Перенесено из TDF (mdredux/tools/analysis) с небольшими исправлениями, список в docs/guides/profiling.md.
На реальном дампе WOC не проверено.

Верхний уровень профиля говорит, что узел движка дорогой, и на этом застреваешь: его дети часто
оказываются другими вызовами движка, а работа скрипта лежит на несколько уровней глубже. Скрипт
обходит всё поддерево под указанным узлом на любую глубину и печатает каждую метку, потратившую
там время, то есть ранжированный список вместо снимка первых двадцати детей.

Запуск
    python3 -I tools/profiler/subtree_breakdown.py profiler.log --under CAIPoliticalMinister
    python3 -I tools/profiler/subtree_breakdown.py profiler.log --under CAIPoliticalMinister --top 60
    python3 -I tools/profiler/subtree_breakdown.py profiler.log --under ai_update --csv out.csv

`total` это длительность узла вместе со всем, что под ним, сложенная по всем экземплярам в дампе.
`self` вычитает детей (ниже нуля не опускается), поэтому метка с большим total и малым self вызывает,
а не потребляет: работу ищите в колонке self, ветку в колонке total. Сами узлы с меткой --under в
таблицу не входят, их считает строка «target appeared».

Длительности в тиках по 100 нс на поток, поэтому при нескольких потоках total метки может превышать
реальное время прогона. В заголовке печатается время по часам, а отношение двух величин и есть
полезный масштаб.

Коды возврата: 0 успех, 2 файла нет, 3 в файле не найдено ни одного узла.
"""
import argparse
import os
import re
import sys
from collections import defaultdict

LINE_RE = re.compile(r'^"([^"]+)"\s*:\s*(.*)$')
ID_RE = re.compile(r'^\d+_')
DUR_RE = re.compile(r'"duration"\s*:\s*(\d+)')
ENT_RE = re.compile(r'"entry"\s*:\s*(\d+)')
TICKS_TO_MS = 1e-4


def breakdown(path, target, csv_path=None):
    """Печатает ничего. Возвращает (строки, сведения).

    строки: [(метка, total_тики, self_тики, узлов, входов)] по убыванию total.
    сведения: узлов в файле, узлов с меткой target, их суммарные тики, время по часам в мс.
    """
    agg = defaultdict(lambda: [0, 0, 0, 0])   # метка -> total, self, узлов, входов
    # узел в стеке: [метка, тики, входы, родитель_это_target, внутри_target, сумма_детей]
    stack = []
    info = {"nodes": 0, "target_nodes": 0, "target_ticks": 0, "wall_ms": None}

    def close(node):
        label, ticks, entries, _parent_is_target, inside, child_total = node
        if label == target:
            info["target_nodes"] += 1
            info["target_ticks"] += ticks
            return
        if inside:
            record = agg[label]
            record[0] += ticks
            record[1] += max(ticks - child_total, 0)
            record[2] += 1
            record[3] += entries

    with open(path, encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            s = raw.strip()
            if info["wall_ms"] is None and '"duration_in_ms"' in s:
                m = re.search(r'"duration_in_ms"\s*:\s*(\d+)', s)
                if m:
                    info["wall_ms"] = int(m.group(1))
            # Скалярные строки внутри узла тоже выглядят как `"ключ" : значение`, поэтому их
            # нужно забрать до того, как их увидит шаблон узла.
            if s.startswith('"duration"'):
                if stack:
                    m2 = DUR_RE.search(s)
                    if m2:
                        stack[-1][1] = int(m2.group(1))
                continue
            if s.startswith('"entry"'):
                if stack:
                    m2 = ENT_RE.search(s)
                    if m2:
                        stack[-1][2] = int(m2.group(1))
                continue
            m = LINE_RE.match(s)
            if m:
                label = ID_RE.sub("", m.group(1))
                rest = m.group(2)
                opens = "{" in rest
                closes = "}" in rest
                if opens:
                    info["nodes"] += 1
                    parent_is_target = bool(stack) and stack[-1][0] == target
                    inside = parent_is_target or (stack[-1][4] if stack else False)
                    d = DUR_RE.search(rest)
                    e = ENT_RE.search(rest)
                    node = [label, int(d.group(1)) if d else 0,
                            int(e.group(1)) if e else 0, parent_is_target, inside, 0]
                    stack.append(node)
                    if closes:
                        node = stack.pop()
                        close(node)
                        if stack:
                            stack[-1][5] += node[1]
                continue
            if s.startswith("}"):
                if stack:
                    node = stack.pop()
                    close(node)
                    if stack:
                        stack[-1][5] += node[1]

    rows = [(label, v[0], v[1], v[2], v[3]) for label, v in sorted(agg.items(), key=lambda kv: -kv[1][0])]
    if csv_path:
        with open(csv_path, "w", encoding="utf-8", newline="") as handle:
            handle.write("label,total_ms,self_ms,nodes,entries\n")
            for label, total, own, count, entries in rows:
                handle.write("%s,%.1f,%.1f,%d,%d\n" % (label.replace(",", ";"), total * TICKS_TO_MS,
                                                       own * TICKS_TO_MS, count, entries))
    return rows, info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log", help="путь к profiler.log")
    ap.add_argument("--under", required=True, help="метка узла движка, например CAIPoliticalMinister")
    ap.add_argument("--top", type=int, default=40, help="строк в таблице (по умолчанию 40)")
    ap.add_argument("--csv", help="записать полную таблицу в CSV")
    a = ap.parse_args(argv)

    if not os.path.isfile(a.log):
        print(f"не файл: {a.log}", file=sys.stderr)
        return 2
    rows, info = breakdown(a.log, a.under, a.csv)
    if not info["nodes"]:
        print("в файле не найдено ни одного узла: это точно profiler.log?", file=sys.stderr)
        return 3

    target_ms = info["target_ticks"] * TICKS_TO_MS
    wall = info["wall_ms"]
    print("subtree breakdown under: %s" % a.under)
    if wall:
        print("wall-clock run: %.1f s | target appeared %d times, %.1f s of CPU"
              % (wall / 1000.0, info["target_nodes"], info["target_ticks"] * TICKS_TO_MS / 1000.0))
    print()
    print("%12s %12s %9s %13s  %s" % ("total_ms", "self_ms", "nodes", "entries", "label"))
    for label, total, own, count, entries in rows[:a.top]:
        print("%12.1f %12.1f %9d %13d  %s" % (total * TICKS_TO_MS, own * TICKS_TO_MS, count, entries, label))
    print()
    print("%d distinct labels under %s" % (len(rows), a.under))
    if not info["target_nodes"]:
        print("(узел не найден: проверьте написание)")
    if wall:
        print("target CPU is %.1f%% of wall time" % (target_ms / wall * 100.0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
