#!/usr/bin/env python3
"""Перенос скелета технологий из TDF в WOC (issue #13).

Скелет = ID, research_cost, start_year, folder/position, path (leads_to_tech),
categories. Модификаторы, ai_will_do, эффекты и прочее отбрасываются: это
класс «Внешнее» (AGENTS.md), в WOC такие вещи вписываются отдельным этапом.

Команды (из корня репозитория):
  python3 -I tools/tdf_tech_skeleton.py generate --tdf <каталог TDF common/technologies> --source industry.txt
  python3 -I tools/tdf_tech_skeleton.py check

generate пишет common/technologies/tdf_<stem>_<n>.txt, дописывает недостающие
path в уже существующие технологии WOC (чтобы новые ветки не стали корнями) и
регистрирует новые категории в common/technology_tags/00_technology.txt.
Повторный запуск идемпотентен. check ничего не пишет и TDF не читает.
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TECH_DIR = ROOT / "common" / "technologies"
TAGS_FILE = ROOT / "common" / "technology_tags" / "00_technology.txt"
GENERATED_GLOB = "tdf_*.txt"
TARGET_FOLDER = "industry_folder"
ALLOWED_KEYS = {"research_cost", "start_year", "folder", "path", "categories"}
MAX_LINES = 1400
ID_RE = r"[^\s{}=#]+"


def read(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def strip_comment(line):
    return line.split("#", 1)[0]


def find_blocks(text):
    """ID -> (первая строка, последняя строка, текст блока); блоки в один таб внутри technologies = {."""
    lines = text.split("\n")
    blocks, depth, cur = {}, 0, None
    for i, raw in enumerate(lines):
        line = strip_comment(raw)
        if depth == 1 and cur is None:
            m = re.match(r"^\t(%s)\s*=\s*\{" % ID_RE, line)
            if m:
                cur = (m.group(1), i)
        depth += line.count("{") - line.count("}")
        if cur is not None and depth == 1:
            blocks[cur[0]] = (cur[1], i, "\n".join(lines[cur[1]:i + 1]))
            cur = None
    return blocks


def constants(text):
    return {k: float(v) for k, v in re.findall(r"^\t@(\w+)\s*=\s*(-?[\d.]+)", text, re.M)}


def num(token, consts):
    token = token.strip()
    value = consts[token[1:]] if token.startswith("@") else float(token)
    return int(value) if value == int(value) else value


def parse_tech(block, consts):
    s = "\n".join(strip_comment(x) for x in block.split("\n"))
    tech = {"dropped": Counter()}
    for key in ("research_cost", "start_year"):
        m = re.search(r"^\t\t%s\s*=\s*([\d.]+)" % key, s, re.M)
        tech[key] = m.group(1) if m else None
    m = re.search(r"position\s*=\s*\{\s*x\s*=\s*([^\s}]+)\s+y\s*=\s*([^\s}]+)\s*\}", s)
    tech["pos"] = (num(m.group(1), consts), num(m.group(2), consts)) if m else None
    m = re.search(r"^\t\tcategories\s*=\s*\{([^}]*)\}", s, re.M)
    tech["categories"] = m.group(1).split() if m else []
    tech["paths"] = []
    for m in re.finditer(r"^\t\tpath\s*=\s*\{([^}]*)\}", s, re.M):
        target = re.search(r"leads_to_tech\s*=\s*(%s)" % ID_RE, m.group(1))
        coeff = re.search(r"research_cost_coeff\s*=\s*([\d.]+)", m.group(1))
        if target:  # path без leads_to_tech — пустая заглушка листа, смысла не несёт
            tech["paths"].append((target.group(1), coeff.group(1) if coeff else "1"))
    for key in ("dependencies", "xor"):
        if re.search(r"^\t\t%s\s*=\s*\{" % key, s, re.M):
            raise NotImplementedError("%s в блоке: перенос этих ключей ещё не реализован" % key)
    for key in re.findall(r"^\t\t(\w+)\s*=", s, re.M):
        if key not in ALLOWED_KEYS:
            tech["dropped"][key] += 1
    return tech


def render(tech_id, t, pos):
    x, y = pos
    out = ["\t%s = {" % tech_id,
           "\t\tresearch_cost = %s" % t["research_cost"],
           "\t\tstart_year = %s" % t["start_year"], "",
           "\t\tfolder = {",
           "\t\t\tname = %s" % TARGET_FOLDER,
           "\t\t\tposition = { x = %s y = %s }" % (x, y),
           "\t\t}", ""]
    for target, coeff in t["paths"]:
        out += ["\t\tpath = {", "\t\t\tleads_to_tech = %s" % target,
                "\t\t\tresearch_cost_coeff = %s" % coeff, "\t\t}", ""]
    out += ["\t\tcategories = {"] + ["\t\t\t%s" % c for c in t["categories"]] + ["\t\t}", "\t}", ""]
    return out


def woc_blocks():
    """ID -> (файл, текст файла, блок) по всем технологиям WOC."""
    result = {}
    for f in sorted(TECH_DIR.glob("*.txt")):
        text = read(f)
        for tid, (a, b, blk) in find_blocks(text).items():
            result[tid] = (f, blk)
    return result


def woc_leads(block):
    s = "\n".join(strip_comment(x) for x in block.split("\n"))
    return re.findall(r"leads_to_tech\s*=\s*(%s)" % ID_RE, s)


def occupied_cells(skip_prefix):
    """Занятые клетки целевой папки в технологиях WOC, кроме файлов, которые сейчас перегенерируются."""
    cells = set()
    for f in sorted(TECH_DIR.glob("*.txt")):
        if f.name.startswith(skip_prefix):
            continue
        for tid, (a, b, blk) in find_blocks(read(f)).items():
            s = "\n".join(strip_comment(x) for x in blk.split("\n"))
            m = re.search(r"folder\s*=\s*\{\s*name\s*=\s*%s\s+position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s+y\s*=\s*(-?[\d.]+)\s*\}" % TARGET_FOLDER, s)
            if m:
                cells.add((int(m.group(1)), float(m.group(2))))
    return cells


def components(ids, tdf):
    """Ветки: связные компоненты графа path между переносимыми технологиями, в порядке появления в TDF."""
    members = set(ids)
    adj = {k: set() for k in ids}
    for k in ids:
        for target, _ in tdf[k]["paths"]:
            if target in members:
                adj[k].add(target)
                adj[target].add(k)
    seen, result = set(), []
    for k in ids:
        if k in seen:
            continue
        stack, comp = [k], []
        seen.add(k)
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in sorted(adj[u]):
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        result.append(sorted(comp, key=ids.index))
    return result


def layout(ids, tdf, x_offset, occupied):
    """Позиции: TDF-координаты со сдвигом x_offset; ветка, упёршаяся в занятую клетку, целиком едет вправо.

    В TDF несколько веток делят одни координаты (три корня в x=9 y=-2), в одной сетке WOC это нечитаемо.
    Крупные ветки размещаются первыми и остаются на своих местах."""
    comps = components(ids, tdf)
    placed = {}
    for i in sorted(range(len(comps)), key=lambda i: (-len(comps[i]), i)):
        cells = [(tdf[k]["pos"][0] + x_offset, tdf[k]["pos"][1]) for k in comps[i]]
        dx = 0
        while any((x + dx, float(y)) in occupied for x, y in cells):
            dx += 1
        for k, (x, y) in zip(comps[i], cells):
            placed[k] = (x + dx, y)
            occupied.add((x + dx, float(y)))
    return placed


def generate(args):
    src = Path(args.tdf) / args.source
    text = read(src)
    consts = constants(text)
    tdf = {tid: parse_tech(blk, consts) for tid, (a, b, blk) in find_blocks(text).items()}
    existing = woc_blocks()
    # технологии, уже сгенерированные прошлым запуском, считаются новыми (идемпотентность)
    mine = {tid for tid, (f, _) in existing.items() if f.name.startswith("tdf_" + Path(args.source).stem + "_")}
    new = [tid for tid in tdf if tid not in existing or tid in mine]
    overlap = [tid for tid in tdf if tid in existing and tid not in mine]
    known = set(existing) | set(new)
    report = {"dropped_keys": Counter(), "dangling": [], "skipped_existing": overlap, "links_added": []}
    for tid in new:
        t = tdf[tid]
        if t["pos"] is None or t["research_cost"] is None or t["start_year"] is None:
            raise SystemExit("%s: нет research_cost/start_year/position" % tid)
        report["dropped_keys"].update(t["dropped"])
        kept = []
        for target, coeff in t["paths"]:
            if target in known:
                kept.append((target, coeff))
            else:
                report["dangling"].append((tid, target))
        t["paths"] = kept
    # файлы
    stem = Path(args.source).stem
    positions = layout(new, tdf, args.x_offset, occupied_cells("tdf_%s_" % stem))
    shifted = sum(1 for k in new if positions[k][0] != tdf[k]["pos"][0] + args.x_offset)
    for old in TECH_DIR.glob("tdf_%s_*.txt" % stem):
        old.unlink()
    chunks, cur = [], []
    for tid in new:
        body = render(tid, tdf[tid], positions[tid])
        if cur and sum(len(c) for c in cur) + len(body) > MAX_LINES:
            chunks.append(cur)
            cur = []
        cur.append(body)
    if cur:
        chunks.append(cur)
    for n, chunk in enumerate(chunks, 1):
        header = ["# Скелет технологий, перенос из TDF (%s), issue #13." % args.source,
                  "# Только структура: ID, стоимость, год, позиция, path, categories. Модификаторов нет.",
                  "# Позиции: TDF x+%d, пересекающиеся ветки сдвинуты вправо целиком; папка %s вместо civilian_folder." % (args.x_offset, TARGET_FOLDER),
                  "# Генератор: tools/tdf_tech_skeleton.py. Не править руками: перегенерировать.",
                  "", "technologies = {", ""]
        lines = header + [ln for body in chunk for ln in body]
        lines[-1:] = ["}", ""] if lines[-1] == "" else [lines[-1], "}", ""]
        path = TECH_DIR / ("tdf_%s_%d.txt" % (stem, n))
        path.write_text("\n".join(lines), encoding="utf-8-sig", newline="")
    # недостающие path в существующих технологиях WOC
    known = set(existing) | set(new)
    for tid in overlap:
        f, blk = existing[tid]
        have = set(woc_leads(blk))
        report["dangling"] += [(tid, tg) for tg, c in tdf[tid]["paths"] if tg not in known]
        add = [(tg, c) for tg, c in tdf[tid]["paths"] if tg not in have and tg in known]
        if not add:
            continue
        ftext = read(f)
        header = re.search(r"^\t%s\s*=\s*\{[^\n]*\n" % re.escape(tid), ftext, re.M)
        ins = "".join("\t\tpath = {\n\t\t\tleads_to_tech = %s\n\t\t\tresearch_cost_coeff = %s\n\t\t}\n" % (tg, c) for tg, c in add)
        ftext = ftext[:header.end()] + ins + ftext[header.end():]
        f.write_text(ftext, encoding="utf-8", newline="")
        report["links_added"] += [(tid, tg) for tg, c in add]
    # категории
    tags = read(TAGS_FILE)
    registered = set(re.findall(r"^\t(\S+)\s*(?:#.*)?$", tags, re.M))
    used = []
    for tid in new:
        for c in tdf[tid]["categories"]:
            if c not in registered and c not in used:
                used.append(c)
    if used:
        end = tags.rindex("}")
        block = "\n\t# TDF port (issue 13): skeleton categories, no bonuses attached yet\n" + "".join("\t%s\n" % c for c in used)
        TAGS_FILE.write_text(tags[:end].rstrip("\n") + "\n" + block + tags[end:], encoding="utf-8", newline="")
    print("новых технологий: %d, файлов: %d, пропущено (уже есть в WOC): %d" % (len(new), len(chunks), len(overlap)))
    print("добавлено path в существующие:", len(report["links_added"]), report["links_added"])
    print("висячие ссылки (отброшены):", report["dangling"])
    print("новых категорий:", used)
    print("технологий со сдвигом ветки из-за коллизий позиций: %d" % shifted)
    print("отброшенные ключи:", dict(report["dropped_keys"].most_common()))


def check():
    errors = []
    files = sorted(TECH_DIR.glob(GENERATED_GLOB))
    if not files:
        errors.append("нет файлов %s" % GENERATED_GLOB)
    seen, all_ids = {}, set()
    for f in sorted(TECH_DIR.glob("*.txt")):
        for tid in find_blocks(read(f)):
            if tid in seen:
                errors.append("повторный ID %s: %s и %s" % (tid, seen[tid], f.name))
            seen[tid] = f.name
            all_ids.add(tid)
    tags = set(re.findall(r"^\t(\S+)\s*(?:#.*)?$", read(TAGS_FILE), re.M))
    positions = {}
    for f in sorted(TECH_DIR.glob("*.txt")):
        text = read(f)
        for tid, (a, b, blk) in find_blocks(text).items():
            s = "\n".join(strip_comment(x) for x in blk.split("\n"))
            fm = re.search(r"folder\s*=\s*\{\s*name\s*=\s*(\S+)\s+position\s*=\s*\{\s*x\s*=\s*([^\s}]+)\s+y\s*=\s*([^\s}]+)\s*\}", s)
            if fm:
                positions.setdefault((fm.group(1), fm.group(2), fm.group(3)), []).append((tid, f.name))
    for f in files:
        text = read(f)
        for tid, (a, b, blk) in find_blocks(text).items():
            t = parse_tech(blk, constants(text))
            if t["dropped"]:
                errors.append("%s: лишние ключи %s" % (tid, sorted(t["dropped"])))
            if t["research_cost"] is None or t["start_year"] is None or t["pos"] is None:
                errors.append("%s: нет research_cost/start_year/position" % tid)
            if not re.search(r"name\s*=\s*%s\b" % TARGET_FOLDER, blk):
                errors.append("%s: папка не %s" % (tid, TARGET_FOLDER))
            for target, _ in t["paths"]:
                if target not in all_ids:
                    errors.append("%s: leads_to_tech -> %s не определён" % (tid, target))
            for c in t["categories"]:
                if c not in tags:
                    errors.append("%s: категория %s не зарегистрирована в technology_tags" % (tid, c))
    for key, owners in positions.items():
        if len(owners) > 1 and any(o[1].startswith("tdf_") for o in owners):
            errors.append("совпадение позиции %s: %s" % (key, [o[0] for o in owners]))
    for e in errors:
        print("ОШИБКА:", e)
    if not errors:
        print("tdf_tech_skeleton: %d файлов, %d технологий в базе, ошибок нет"
              % (len(files), len(all_ids)))
    return 1 if errors else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--tdf", required=True, help="каталог TDF mdredux/common/technologies")
    g.add_argument("--source", required=True, help="файл в каталоге TDF, например industry.txt")
    g.add_argument("--x-offset", type=int, default=8, help="сдвиг по x относительно TDF (по умолчанию 8)")
    sub.add_parser("check")
    a = p.parse_args()
    if a.cmd == "generate":
        generate(a)
        return 0
    return check()


if __name__ == "__main__":
    sys.exit(main())
