#!/usr/bin/env python3
"""
who_calls.py: какие метки скрипта отвечают за дорогой узел движка.

Перенесено из TDF (mdredux/tools/analysis) с небольшими исправлениями, список в docs/guides/profiling.md.
На реальном дампе WOC не проверено.

Таблица self-time говорит, что `any_other_country` или `custom_trigger_tooltip` стоят десятки
секунд, и на этом всё: примитив встречается по всему моду, а дамп показывает только общую цену.
Скрипт идёт по тому же дереву и относит каждое вхождение указанной метки к её предку, так что цена
возвращается сгруппированной по скрипту, который её вызвал.

Ближайшим предком считается первая метка вверх по стеку, которой нет в PRIMITIVES: прямой родитель
условия почти всегда булев связующий узел (and, or, not), он не называет ни один скрипт. Если все
предки примитивы, вхождение относится к «(root)».

Запуск
    python3 -I tools/profiler/who_calls.py profiler.log --label any_other_country
    python3 -I tools/profiler/who_calls.py profiler.log --label is_in_array --top 30

Длительности в тиках по 100 нс на поток, поэтому при нескольких потоках сумма может превышать
реальное время прогона; для масштаба в заголовке печатается время по часам.

Как и subtree_breakdown.py, читает файл построчно, не как JSON. Скалярные строки внутри узла
(`"duration"`, `"entry"`) выглядят точь-в-точь как строка узла, поэтому их надо разбирать первыми:
перепутать порядок значит получить нули во всех итогах без единой ошибки.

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

PRIMITIVES = {
    "and", "or", "not", "if", "else", "else_if", "hidden_trigger", "trigger",
    "limit", "modifier", "root", "this", "from", "prev", "custom_trigger_tooltip",
    "meta_trigger", "hidden_effect",
}


def collect(path, label):
    """Возвращает (по_предкам, вхождений, тиков_всего, мс_по_часам, узлов_в_файле).

    по_предкам: метка предка -> [тики, вхождения, входы].
    """
    agg = defaultdict(lambda: [0, 0, 0])
    stack = []                                # [метка, тики, входы]
    total = 0
    occurrences = 0
    nodes = 0
    wall = None

    with open(path, encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            s = raw.strip()
            if wall is None and '"duration_in_ms"' in s:
                m = re.search(r'"duration_in_ms"\s*:\s*(\d+)', s)
                if m:
                    wall = int(m.group(1))
            if s.startswith('"duration"'):
                if stack:
                    m = DUR_RE.search(s)
                    if m:
                        stack[-1][1] = int(m.group(1))
                continue
            if s.startswith('"entry"'):
                if stack:
                    m = ENT_RE.search(s)
                    if m:
                        stack[-1][2] = int(m.group(1))
                continue
            if s.startswith("}"):
                if stack:
                    node_label, ticks, entries = stack.pop()
                    if node_label == label:
                        total += ticks
                        occurrences += 1
                        parent = "(root)"
                        for frame in reversed(stack):
                            if frame[0] not in PRIMITIVES:
                                parent = frame[0]
                                break
                        record = agg[parent]
                        record[0] += ticks
                        record[1] += 1
                        record[2] += entries
                continue
            m = LINE_RE.match(s)
            if m and "{" in m.group(2):
                stack.append([ID_RE.sub("", m.group(1)), 0, 0])
                nodes += 1
    return agg, occurrences, total, wall, nodes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log", help="путь к profiler.log")
    ap.add_argument("--label", required=True, help="метка узла, например any_other_country")
    ap.add_argument("--top", type=int, default=25, help="строк в таблице (по умолчанию 25)")
    a = ap.parse_args(argv)

    if not os.path.isfile(a.log):
        print(f"не файл: {a.log}", file=sys.stderr)
        return 2
    agg, occurrences, total, wall, nodes = collect(a.log, a.label)
    if not nodes:
        print("в файле не найдено ни одного узла: это точно profiler.log?", file=sys.stderr)
        return 3

    print("label: %s" % a.label)
    if wall:
        print("wall-clock run: %.1f s | occurrences: %d | %.1f s of CPU"
              % (wall / 1000.0, occurrences, total * TICKS_TO_MS / 1000.0))
    print()
    print("%12s %9s %13s  %s" % ("ms", "count", "entries", "calling label"))
    for parent, (ticks, count, entries) in sorted(agg.items(), key=lambda kv: -kv[1][0])[:a.top]:
        print("%12.1f %9d %13d  %s" % (ticks * TICKS_TO_MS, count, entries, parent))
    if not occurrences:
        print("(метка не найдена: проверьте написание)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
