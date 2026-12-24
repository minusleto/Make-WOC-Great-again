#!/usr/bin/env python3
"""Перенос дерева технологий из TDF в WOC (issue #13): скелет, иконки, GUI вкладки.

Скелет = ID, research_cost, start_year, folder/position, path (leads_to_tech),
XOR, allow_branch (только условия на DLC), categories; с --keep-equipment ещё enable_equipments. Модификаторы, ai_will_do, эффекты и прочее отбрасываются: это
класс «Внешнее» (AGENTS.md), в WOC такие вещи вписываются отдельным этапом.

Как устроена вкладка (выяснено на данных TDF): каждый корень ветки имеет в
interface/countrytechtreeview.gui свой gridboxtype `<ID корня>_tree` с
пиксельной позицией, а x/y в файле технологии отсчитываются внутри него. Поэтому
позиции переносятся как есть, а без грид-бокса корня технологии в игре не видны.

Команды (из корня репозитория, --tdf-root это каталог TDF mdredux):
  python3 -I tools/tdf_tech_skeleton.py generate --tdf-root R --source industry.txt --folder civilian_folder --as-tdf --adapt tools/data/civilian_1960_2020.txt
  python3 -I tools/tdf_tech_skeleton.py gui --tdf-root R --folder civilian_folder --tab-x 823 --as-tdf --adapt tools/data/civilian_1960_2020.txt --drop-title industry_subtitle_construction
  python3 -I tools/tdf_tech_skeleton.py generate --tdf-root R --source engineering.txt --folder electronics_folder --col-step 2
  python3 -I tools/tdf_tech_skeleton.py gui --tdf-root R --folder electronics_folder --merge --grid-x 1800 --grid-y 172
  python3 -I tools/tdf_tech_skeleton.py gui --folder support_folder --stub --tab-x -300 --tab-sprite GFX_support_folder_tab
  python3 -I tools/tdf_tech_skeleton.py check

generate: common/technologies/tdf_<stem>_<n>.txt (новые ID; ветки с плотными колонками от x=0), interface/tdf_<stem>_icons.gfx
(спрайты GFX_<id>_medium новых ID), localisation/english/tdf_<stem>_l_english.yml (названия, описания, категории, папка),
дополнительный блок folder (всегда после прежних) и недостающие path в технологиях, уже существующих в WOC,
категории в technology_categories, папка в technology_folders.
gui: контейнер папки, контейнеры элементов, кнопка вкладки и раскладка веток (полосы без наложений, шаг колонки по ширине
рамки, заголовки по центру) в interface/countrytechtreeview.gui, тексты GUI в localisation/english/tdf_<папка>_gui_*.yml;
--merge: вкладка уже есть в WOC, добавляются и раскладываются только ветки перенесённых корней, а рядом с ними
колонка годов и заголовки веток из TDF (блоки tdf_*; родные заголовки и годы не трогаются);
--stub: пустой контейнер и кнопка вкладки для зарегистрированной папки без GUI; hide = yes движок игнорирует (вкладка
появляется), поэтому кнопка уводится за левый край экрана (--tab-x -300).
Повторный запуск идемпотентен. check ничего не пишет и TDF не читает.
"""
import argparse
import glob
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TECH_DIR = ROOT / "common" / "technologies"
TAGS_FILE = ROOT / "common" / "technology_tags" / "00_technology.txt"
GUI_FILE = ROOT / "interface" / "countrytechtreeview.gui"
LOC_DIR = ROOT / "localisation" / "english"
IFACE_DIR = ROOT / "interface"
GENERATED_GLOB = "tdf_*.txt"
ALLOWED_KEYS = {"research_cost", "start_year", "folder", "path", "XOR", "allow_branch", "categories"}
MAX_LINES = 1400
ID_RE = r"[^\s{}=#]+"


def read(path):
    return Path(path).read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def read_lossy(path):
    """Для .gfx: в базе встречаются файлы не в UTF-8; нужны только ASCII-имена и пути."""
    return Path(path).read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")


def strip_comment(line):
    return line.split("#", 1)[0]


def match_span(lines, start):
    """Индекс последней строки блока, начатого в строке start (скобки считаются без комментариев)."""
    depth = 0
    for i in range(start, len(lines)):
        line = strip_comment(lines[i])
        depth += line.count("{") - line.count("}")
        if depth <= 0 and i >= start:
            return i
    raise ValueError("не закрыт блок, начатый в строке %d" % (start + 1))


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


def sub_blocks(block, key):
    """Тексты блоков `key = {...}` на втором уровне (два таба) в блоке технологии."""
    lines = block.split("\n")
    found = []
    for i, line in enumerate(lines):
        if re.match(r"^\t\t%s\s*=\s*\{" % key, strip_comment(line)):
            found.append("\n".join(strip_comment(x) for x in lines[i:match_span(lines, i) + 1]))
    return found


def parse_folders(block, consts):
    """[(папка, (x, y))] по всем блокам folder технологии."""
    result = []
    for fb in sub_blocks(block, "folder"):
        name = re.search(r"name\s*=\s*(\S+)", fb)
        pos = re.search(r"position\s*=\s*\{\s*x\s*=\s*([^\s}]+)\s+y\s*=\s*([^\s}]+)\s*\}", fb)
        if name and pos:
            result.append((name.group(1), (num(pos.group(1), consts), num(pos.group(2), consts))))
    return result


def xor_ids(block):
    """ID из блоков взаимоисключения технологии (ключ пишется и XOR, и xor)."""
    ids = []
    for xb in sub_blocks(block, "(?i:xor)"):
        ids += re.findall(ID_RE, xb.split("{", 1)[1].rsplit("}", 1)[0])
    return ids


def allow_branch_lines(block):
    """Строки блока allow_branch как есть или [].

    Переносится только условие на DLC (так же оно записано у родного шифрования WOC). Другой триггер может
    ссылаться на то, чего в WOC нет, поэтому такой блок требует ручного решения."""
    found = sub_blocks(block, "allow_branch")
    unknown = {k for b in found for k in re.findall(r"(\w+)\s*=", b)} - {"allow_branch", "NOT", "has_dlc"}
    if unknown:
        raise NotImplementedError("allow_branch с триггерами %s: перенос не реализован" % sorted(unknown))
    return [ln.rstrip() for b in found for ln in b.split("\n")]


def parse_tech(block, consts):
    s = "\n".join(strip_comment(x) for x in block.split("\n"))
    tech = {"dropped": Counter()}
    for key in ("research_cost", "start_year"):
        m = re.search(r"^\t\t%s\s*=\s*([\d.]+)" % key, s, re.M)
        tech[key] = m.group(1) if m else None
    tech["folders"] = parse_folders(block, consts)
    m = re.search(r"^\t\tcategories\s*=\s*\{([^}]*)\}", s, re.M)
    tech["categories"] = m.group(1).split() if m else []
    tech["paths"] = []
    for pb in sub_blocks(block, "path"):
        target = re.search(r"leads_to_tech\s*=\s*(%s)" % ID_RE, pb)
        coeff = re.search(r"research_cost_coeff\s*=\s*([\d.]+)", pb)
        if target:  # path без leads_to_tech: пустая заглушка листа, смысла не несёт
            tech["paths"].append((target.group(1), coeff.group(1) if coeff else "1"))
    tech["equipment"] = [i for eb in sub_blocks(block, "enable_equipments")
                         for i in re.findall(ID_RE, eb.split("{", 1)[1].rsplit("}", 1)[0])]
    tech["xor"] = xor_ids(block)
    tech["allow_branch"] = allow_branch_lines(block)
    if re.search(r"^\t\tdependencies\s*=\s*\{", s, re.M):
        raise NotImplementedError("dependencies в блоке: перенос этого ключа ещё не реализован")
    for key in re.findall(r"^\t\t(\w+)\s*=", s, re.M):
        if key not in ALLOWED_KEYS and key.upper() != "XOR":
            tech["dropped"][key] += 1
    return tech


def folder_block(folder, pos):
    return ["\t\tfolder = {", "\t\t\tname = %s" % folder,
            "\t\t\tposition = { x = %s y = %s }" % pos, "\t\t}"]


def replace_folder_block(block_text, folder, pos):
    """Текст блока технологии, где блок folder с name = folder заменён на новый; None, если такого блока нет."""
    lines = block_text.split("\n")
    for i, line in enumerate(lines):
        if re.match(r"^\t\tfolder\s*=\s*\{", strip_comment(line)):
            end = match_span(lines, i)
            if re.search(r"name\s*=\s*%s\b" % re.escape(folder), "\n".join(strip_comment(x) for x in lines[i:end + 1])):
                return "\n".join(lines[:i] + folder_block(folder, pos) + lines[end + 1:])
    return None


def render(tech_id, t, folder):
    pos = dict(t["folders"])[folder]
    out = ["\t%s = {" % tech_id,
           "\t\tresearch_cost = %s" % t["research_cost"],
           "\t\tstart_year = %s" % t["start_year"], ""]
    if t.get("keep_equipment") and t["equipment"]:  # большая рамка с широкой иконкой, как в TDF
        out += ["\t\tenable_equipments = {"] + ["\t\t\t%s" % e for e in t["equipment"]] + ["\t\t}", ""]
    if t["xor"]:
        out += ["\t\tXOR = {"] + ["\t\t\t%s" % other for other in t["xor"]] + ["\t\t}", ""]
    if t["allow_branch"]:
        out += t["allow_branch"] + [""]
    out += folder_block(folder, pos) + [""]
    for target, coeff in t["paths"]:
        out += ["\t\tpath = {", "\t\t\tleads_to_tech = %s" % target,
                "\t\t\tresearch_cost_coeff = %s" % coeff, "\t\t}", ""]
    out += ["\t\tcategories = {"] + ["\t\t\t%s" % c for c in t["categories"]] + ["\t\t}", "\t}", ""]
    return out


def block_span(text, name):
    """(позиция после `{`, позиция закрывающей скобки) блока верхнего уровня `name = {`."""
    m = re.search(r"^%s\s*=\s*\{" % re.escape(name), text, re.M | re.I)
    if not m:
        raise SystemExit("в technology_tags нет блока %s" % name)
    depth, i = 0, m.end() - 1
    while i < len(text):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return m.end(), i
        i += 1
    raise SystemExit("в technology_tags не закрыт блок %s" % name)


def block_names(text, name):
    """Имена на первом уровне блока: категории (голые токены) или папки (`имя = {`)."""
    a, b = block_span(text, name)
    depth, names = 0, []
    for line in text[a:b].split("\n"):
        line = strip_comment(line)
        if depth == 0 and line.strip():
            names.append(line.split("=")[0].strip().split()[0])
        depth += line.count("{") - line.count("}")
    return names


def woc_blocks(include_generated=True):
    """ID -> (файл, блок) по всем технологиям WOC."""
    result = {}
    for f in sorted(TECH_DIR.glob("*.txt")):
        if not include_generated and f.name.startswith("tdf_"):
            continue
        for tid, (a, b, blk) in find_blocks(read(f)).items():
            result[tid] = (f, blk)
    return result


def equipment_ids():
    """ID техники из common/units/equipment."""
    ids = set()
    for f in sorted((TECH_DIR.parent / "units" / "equipment").glob("*.txt")):
        ids |= set(re.findall(r"^\t(\w+)\s*=\s*\{", read(f), re.M))
    return ids


def sprite_widths():
    """Имя спрайта -> ширина текстуры (только .dds, которые есть в репозитории)."""
    widths = {}
    for f in sorted(glob.glob(str(IFACE_DIR / "**" / "*.gfx"), recursive=True)):
        for name, blk in sprite_blocks(f).items():
            m = re.search(r"(?i)texturefile\s*=\s*\"([^\"]+)\"", blk)
            path = TECH_DIR.parents[1] / re.sub("/+", "/", m.group(1)) if m else None
            if path and path.suffix.lower() == ".dds" and path.is_file():
                widths[name] = int.from_bytes(path.read_bytes()[16:20], "little")
    return widths


def woc_leads(block):
    s = "\n".join(strip_comment(x) for x in block.split("\n"))
    return re.findall(r"leads_to_tech\s*=\s*(%s)" % ID_RE, s)


# ---------- спрайты ----------

SPRITE_NAME_RE = re.compile(r"(?i)\w*spritetype\s*=\s*\{[^{}]*?\bname\s*=\s*\"([^\"]+)\"")


def defined_sprites():
    names = set()
    for f in glob.glob(str(IFACE_DIR / "**" / "*.gfx"), recursive=True):
        names.update(SPRITE_NAME_RE.findall(read_lossy(f)))
    return names


def sprite_blocks(path):
    """Имя спрайта -> текст блока SpriteType в .gfx."""
    lines = read_lossy(path).split("\n")
    out = {}
    for i, line in enumerate(lines):
        if re.match(r"^\s*\w*spritetype\s*=\s*\{", strip_comment(line), re.I):
            end = match_span(lines, i)
            raw = [x.rstrip() for x in lines[i:end + 1]]
            indent = min(len(x) - len(x.lstrip("\t")) for x in raw if x.strip())
            blk = "\n".join("\t" + x[indent:] for x in raw)
            m = re.search(r"\bname\s*=\s*\"([^\"]+)\"", blk)
            if m:
                out[m.group(1)] = blk
    return out


# ---------- локализация ----------

LOC_LINE_RE = re.compile(r'^\s+([^\s:#]+):\d*\s+"(.*)"\s*(?:#.*)?$')


def load_loc(files):
    """key -> text по yml-файлам (первое определение побеждает)."""
    result = {}
    for f in files:
        for line in read_lossy(f).split("\n"):
            m = LOC_LINE_RE.match(line)
            if m:
                result.setdefault(m.group(1), m.group(2))
    return result


def woc_loc_keys(skip_prefix="tdf_"):
    files = [f for f in sorted(LOC_DIR.glob("*.yml")) if not f.name.startswith(skip_prefix)]
    return set(load_loc(files))


def write_loc(path, entries):
    """yml по правилам AGENTS.md: UTF-8 с BOM, l_english:, ключи с одним пробелом и версией :0."""
    lines = ["l_english:"] + [' %s:0 "%s"' % (k, entries[k]) for k in sorted(entries)] + [""]
    Path(path).write_text("\n".join(lines), encoding="utf-8-sig", newline="")


def tdf_loc(tdf_root):
    return load_loc(sorted(glob.glob(str(Path(tdf_root) / "localisation" / "english" / "*.yml"))))


LOC_REF_RE = re.compile(r"(?i)\b(text|pdx_tooltip|pdx_tooltip_delayed|tooltip|tooltip_text)(\s*=\s*)\"([^\"]+)\"")
LOC_KEY_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]{3,}")


def block_loc_keys(lines):
    """Строки text/tooltip из строк GUI, похожие на ключи локализации (без пробелов и дефисов, не числа)."""
    blk = "\n".join(strip_comment(x) for x in lines)
    return {m.group(3) for m in LOC_REF_RE.finditer(blk) if LOC_KEY_RE.fullmatch(m.group(3))}


def gui_loc_keys(gui, folder):
    """Ключи локализации из GUI-блоков папки."""
    keys = set()
    for kind, name in gui_parts(folder).values():
        sp = named_block(gui, kind, name)
        if sp:
            keys |= block_loc_keys(gui[sp[0]:sp[1] + 1])
    return keys


# ---------- generate ----------

def load_adapt(path):
    """Таблица адаптации вкладки (tools/data/civilian_1960_2020.txt): год, строка, иконка, название, описание."""
    data = {"techs": {}, "labels": {}, "drop": set(), "text": {}}
    for line in read(Path(path)).split("\n") if path else []:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("@labels "):
            data["labels"] = dict(pair.split(":") for pair in line.split()[1:])
        elif line.startswith("@drop-path "):
            data["drop"].add(tuple(line.split()[1:3]))
        elif line.startswith("@text "):
            _, key, value = line.split(" ", 2)
            data["text"][key] = value
        else:
            tid, year, row, icon, name, desc = line.split("|")
            if tid in data["techs"]:
                raise SystemExit("таблица адаптации: %s указан дважды" % tid)
            data["techs"][tid] = {"year": year, "y": int(row), "icon": icon, "name": name, "desc": desc}
    return data


def generate(args):
    tdf_root = Path(args.tdf_root)
    text = read(tdf_root / "common" / "technologies" / args.source)
    consts = constants(text)
    tdf = {tid: parse_tech(blk, consts) for tid, (a, b, blk) in find_blocks(text).items()}
    stem = Path(args.source).stem
    prefix = "tdf_%s_" % stem
    existing = woc_blocks(include_generated=False)
    if args.keep_equipment or args.as_tdf:
        known_equipment = equipment_ids()
        for tid, t in tdf.items():
            if t["equipment"] and tid not in existing:
                lost = [e for e in t["equipment"] if e not in known_equipment]
                if lost:
                    raise SystemExit("%s: в WOC нет техники %s" % (tid, lost))
                t["keep_equipment"] = True
                del t["dropped"]["enable_equipments"]
    tdf_gui = Path(args.tdf_root) / "interface" / "countrytechtreeview.gui"
    has_small = tdf_gui.exists() and named_block(read(tdf_gui).split("\n"), "containerWindowType",
                                                 "techtree_%s_small_item" % args.folder) is not None
    new = [tid for tid in tdf if tid not in existing]
    overlap = [tid for tid in tdf if tid in existing]
    known = set(existing) | set(new)
    report = {"dropped_keys": Counter(), "dangling": [], "links_added": [], "folders_added": []}
    for tid in tdf:
        t = tdf[tid]
        if not t["folders"] or t["research_cost"] is None or t["start_year"] is None:
            raise SystemExit("%s: нет research_cost/start_year/folder" % tid)
    # TDF-блок folder может называться иначе, чем папка WOC: переименовываем единственную
    tdf_folder_names = {f for t in tdf.values() for f, _ in t["folders"]}
    if len(tdf_folder_names) != 1:
        raise SystemExit("в %s несколько папок: %s" % (args.source, sorted(tdf_folder_names)))
    for tid in tdf:
        tdf[tid]["folders"] = [(args.folder, pos) for _, pos in tdf[tid]["folders"][:1]]
    for tid in tdf:
        if tid in new:
            report["dropped_keys"].update(tdf[tid]["dropped"])
        kept = []
        for target, coeff in tdf[tid]["paths"]:
            if target in known:
                kept.append((target, coeff))
            else:
                report["dangling"].append((tid, target))
        tdf[tid]["paths"] = kept
        report["dangling"] += [(tid, "XOR " + other) for other in tdf[tid]["xor"] if other not in known]
        tdf[tid]["xor"] = [other for other in tdf[tid]["xor"] if other in known]
    adapt = load_adapt(args.adapt)
    if args.adapt:  # колонки и связи из TDF, годы и строки из таблицы
        absent = sorted(set(tdf) - set(adapt["techs"]))
        if absent:
            raise SystemExit("в таблице адаптации нет: %s" % absent)
        for tid, t in tdf.items():
            row = adapt["techs"][tid]
            t["start_year"] = row["year"]
            t["folders"] = [(n, (x, row["y"])) for n, (x, _) in t["folders"]]
            t["paths"] = [(tg, c) for tg, c in t["paths"] if (tid, tg) not in adapt["drop"]]
    # ветки в TDF стоят со смещением (первая колонка в x=9, -3 и т. п.) и с шагом колонок 2 под сетку 60 px;
    # как в ванильных деревьях, колонки ветки нумеруются с x=0 с шагом col_step клеток (рамка 204 px шире клетки
    # 70 px), а смещение ветки задаёт грид-бокс в GUI
    members = {tid: t["folders"][0][1] for tid, t in tdf.items()}
    branches = {} if args.as_tdf else branches_of(members, {tid: [tg for tg, _ in t["paths"]] for tid, t in tdf.items()})
    for root, tids in branches.items():
        index = {x: i for i, x in enumerate(sorted({members[t][0] for t in tids}))}
        for t in tids:
            tdf[t]["folders"] = [(args.folder, (index[members[t][0]] * args.col_step, members[t][1]))]
    # файлы технологий
    for old in TECH_DIR.glob(prefix + "*.txt"):
        old.unlink()
    chunks, cur = [], []
    for tid in new:
        body = render(tid, tdf[tid], args.folder)
        if cur and sum(len(c) for c in cur) + len(body) > MAX_LINES:
            chunks.append(cur)
            cur = []
        cur.append(body)
    if cur:
        chunks.append(cur)
    for n, chunk in enumerate(chunks, 1):
        # Заголовок только ASCII и файл без BOM: парсер игры падает на BOM, если перед `technologies = {`
        # стоят комментарии (у файлов WOC с BOM первая строка это сразу `technologies = {`)
        header = ["# TDF port skeleton (source: %s), issue #13." % args.source,
                  "# Structure only: id, cost, year, position, path, XOR, allow_branch, categories. No modifiers.",
                  "# Columns as in TDF, rows and years: %s." % Path(args.adapt).name if args.adapt else
                  "# Positions as in TDF, folder %s." % args.folder if args.as_tdf else
                  "# Branch columns numbered densely from x=0 with step %d cells, folder %s." % (args.col_step, args.folder),
                  "# Generated by tools/tdf_tech_skeleton.py. Do not edit by hand: regenerate.",
                  "", "technologies = {", ""]
        lines = header + [ln for body in chunk for ln in body]
        lines[-1:] = ["}", ""] if lines[-1] == "" else [lines[-1], "}", ""]
        (TECH_DIR / ("%s%d.txt" % (prefix, n))).write_text("\n".join(lines), encoding="ascii", newline="")
    # существующие технологии WOC: дополнительный блок folder (всегда после прежних: первая папка технологии
    # остаётся родной) и недостающие path
    for tid in overlap:
        f, blk = existing[tid]
        if set(tdf[tid]["xor"]) - set(xor_ids(blk)) or (tdf[tid]["allow_branch"] and not sub_blocks(blk, "allow_branch")):
            raise SystemExit("%s: XOR/allow_branch из TDF у технологии, уже существующей в WOC, переносить не умею" % tid)
        have = set(woc_leads(blk))
        report["dangling"] += [(tid, tg) for tg, c in tdf[tid]["paths"] if tg not in known]
        add = [(tg, c) for tg, c in tdf[tid]["paths"] if tg not in have and tg in known]
        new_pos = tdf[tid]["folders"][0][1]
        ftext = read(f)
        a, e, cur = find_blocks(ftext)[tid]
        lines = ftext.split("\n")
        block = lines[a:e + 1]
        at_removed = None
        if args.adapt:  # год общей технологии тоже из таблицы
            year = adapt["techs"][tid]["year"]
            if any(re.match(r"^\t\tstart_year\s*=", x) for x in block):
                block = [re.sub(r"^(\t\tstart_year\s*=\s*)\d+", lambda m: m.group(1) + year, x) for x in block]
            else:
                block[1:1] = ["\t\tstart_year = %s" % year]
        # квадратная иконка: общая технология тоже рисуется малой рамкой (иначе движок берёт большую)
        if has_small and not args.as_tdf and not tdf[tid]["equipment"] and not any(re.match(r"^\t\tforce_use_small_tech_layout\b", x) for x in block):
            at_folder = next(i for i, x in enumerate(block) if re.match(r"^\t\tfolder\s*=", strip_comment(x)))
            block[at_folder:at_folder] = ["\t\tforce_use_small_tech_layout = yes", ""]
        # убрать прежний блок этой папки, если он есть
        i = 0
        while i < len(block):
            if re.match(r"^\t\tfolder\s*=\s*\{", strip_comment(block[i])):
                last = match_span(block, i)
                if args.as_tdf or re.search(r"name\s*=\s*%s\b" % re.escape(args.folder), "\n".join(strip_comment(x) for x in block[i:last + 1])):
                    at_removed = i
                    del block[i:last + 1]
                    continue
            i += 1
        # вставить новый после последнего блока folder (--as-tdf: на место прежних, других папок не остаётся)
        at, i = at_removed if args.as_tdf else None, 0
        while i < len(block):
            if re.match(r"^\t\tfolder\s*=\s*\{", strip_comment(block[i])):
                at = match_span(block, i) + 1
                i = at
                continue
            i += 1
        if at is None:
            raise SystemExit("%s: нет блока folder" % tid)
        block[at:at] = folder_block(args.folder, new_pos)
        had_folder = args.folder in {n for n, _ in parse_folders(cur, {})}
        if not had_folder:
            report["folders_added"].append(tid)
        block[1:1] = sum((["\t\tpath = {", "\t\t\tleads_to_tech = %s" % tg, "\t\t\tresearch_cost_coeff = %s" % c, "\t\t}"] for tg, c in add), [])
        if block != lines[a:e + 1]:
            lines[a:e + 1] = block
            f.write_text("\n".join(lines), encoding="utf-8", newline="")
        report["links_added"] += [(tid, tg) for tg, c in add]
    # категории и папка в technology_tags
    tags = read(TAGS_FILE)
    registered = set(block_names(tags, "technology_categories"))
    used = []
    for tid in new:
        for c in tdf[tid]["categories"]:
            if c not in registered and c not in used:
                used.append(c)
    if used:
        a, end = block_span(tags, "technology_categories")
        block = "\n\t# TDF port (issue 13): skeleton categories, no bonuses attached yet\n" + "".join("\t%s\n" % c for c in used)
        tags = tags[:end].rstrip("\n") + "\n" + block + tags[end:]
    if args.folder not in set(block_names(tags, "technology_folders")):
        a, end = block_span(tags, "technology_folders")
        tags = tags[:end] + "\t%s = {\n\t\tledger = %s\n\t}\n" % (args.folder, args.ledger) + tags[end:]
    TAGS_FILE.write_text(tags, encoding="utf-8", newline="")
    # иконки
    src_sprites = {}
    for f in sorted(glob.glob(str(tdf_root / "interface" / "**" / "*.gfx"), recursive=True)):
        for name, blk in sprite_blocks(f).items():
            src_sprites.setdefault(name, blk)
    icons_path = IFACE_DIR / ("%sicons.gfx" % prefix)
    if icons_path.exists():
        icons_path.unlink()
    have_sprites = defined_sprites()
    blocks, missing_sprites = [], []
    for tid in new:
        sp = "GFX_%s_medium" % tid
        if sp in have_sprites:
            continue
        icon = adapt["techs"][tid]["icon"] if args.adapt else "-"
        if icon != "-":  # картинка другой технологии той же ветки под своим именем
            other = "GFX_%s_medium" % icon
            if other not in src_sprites:
                raise SystemExit("%s: в TDF нет иконки %s" % (tid, other))
            blocks.append(src_sprites[other].replace('"%s"' % other, '"%s"' % sp))
        elif sp in src_sprites:
            blocks.append(src_sprites[sp])
        else:
            missing_sprites.append(sp)
    if blocks:
        icons_path.write_text("spriteTypes = {\n" + "\n".join(blocks) + "\n}\n", encoding="utf-8", newline="")
    # локализация: название и описание технологий, названия категорий, ключ папки (английская, как вся база WOC)
    src_loc, have_loc = tdf_loc(tdf_root), woc_loc_keys()
    wanted = []
    for tid in new + overlap:  # у общих ID (construction1 и др.) в WOC названий нет: показываются сырые ID
        wanted += [tid, tid + "_desc"]
    for tid in new:
        wanted += [c for c in tdf[tid]["categories"]]
    wanted.append(args.folder)
    entries = {k: src_loc[k] for k in dict.fromkeys(wanted) if k in src_loc and k not in have_loc}
    for tid in new:  # большая рамка показывает название, а в TDF у локомотивов его нет
        if tdf[tid].get("keep_equipment") and tid not in src_loc and tid not in have_loc:
            entries[tid] = " ".join(w.capitalize() for w in tid.split("_"))
            entries[tid + "_desc"] = entries[tid] + "."
    if args.adapt:
        for tid in new + overlap:
            if tid not in have_loc:
                entries[tid], entries[tid + "_desc"] = adapt["techs"][tid]["name"], adapt["techs"][tid]["desc"]
    no_name = [tid for tid in new if tid not in entries and tid not in src_loc]
    loc_path = LOC_DIR / ("%s_l_english.yml" % prefix.rstrip("_"))
    if loc_path.exists():
        loc_path.unlink()
    if entries:
        write_loc(loc_path, entries)
    print("локализация: ключей %d (категории и папка включены), без названия в TDF: %s" % (len(entries), no_name))
    print("новых технологий: %d, файлов: %d, уже есть в WOC: %d" % (len(new), len(chunks), len(overlap)))
    print("второй блок folder добавлен: %d, path добавлено: %d" % (len(report["folders_added"]), len(report["links_added"])))
    print("висячие ссылки (отброшены):", report["dangling"])
    print("новых категорий:", len(used))
    print("спрайтов перенесено: %d, нет в TDF: %s" % (len(blocks), missing_sprites))
    print("отброшенные ключи:", dict(report["dropped_keys"].most_common()))


# ---------- раскладка веток ----------

GRID_START_X = 190   # левый край первой полосы; подписи годов занимают x до ~176
BAND_PAD = 20        # запас у края полосы ветки
FRAME_INSET = 7      # рамка элемента стоит на столько левее расчётной точки (по измерениям на скриншотах)
VERBATIM_MARK = "# copied as-is from TDF"  # первая строка tdf_<папка>_frames.gfx: раскладку этой вкладки не переделываем
DONOR_FOLDER = "infantry_folder"  # военная вкладка WOC: вид и цвета квадратных рамок
BG_STATES = ("unavailable", "available", "researched", "branch", "currently_researching")
BAND_GAP = 20        # зазор между полосами веток
YEAR_COL_MARGIN = 10  # зазор между колонкой годов перенесённых веток и их первой рамкой (--merge)


def folder_tree(folder):
    """tid -> (x, y) и tid -> [цели path] по технологиям WOC, лежащим в папке (в т. ч. во втором блоке folder)."""
    members, paths = {}, {}
    for f in sorted(TECH_DIR.glob("*.txt")):
        text = read(f)
        consts = constants(text)
        for tid, (a, b, blk) in find_blocks(text).items():
            for name, pos in parse_folders(blk, consts):
                if name == folder:
                    members[tid] = pos
                    paths[tid] = woc_leads(blk)
    return members, paths


def branches_of(members, paths):
    """root -> [tid ветки]; ветка = всё, что достижимо от корня по path внутри папки."""
    targets = {t for k in members for t in paths.get(k, []) if t in members}
    roots = [k for k in members if k not in targets]
    taken, result = set(), {}
    for r in roots:
        stack, branch = [r], []
        while stack:
            u = stack.pop()
            if u in taken:
                continue
            taken.add(u)
            branch.append(u)
            stack += [v for v in paths.get(u, []) if v in members]
        result[r] = branch
    return result


def line_cell_width(gui):
    """Ширина клетки линий связи: техдерево рисует линии контейнером techtree_line_item по одному на клетку сетки,
    поэтому ширина клетки (slotsize) должна равняться его ширине, иначе горизонтали рвутся на обрубки."""
    span = named_block(gui, "containerWindowType", "techtree_line_item")
    if span is None:
        return None
    for ln in gui[span[0]:span[1] + 1]:
        m = re.search(r"size\s*=\s*\{\s*width\s*=\s*(\d+)", ln)
        if m:
            return int(m.group(1))
    return None


def item_geometry(gui, folder):
    """(самая левая позиция, самая правая граница, самая большая ширина) контейнеров элементов папки или None."""
    lefts, rights, widths = [], [], []
    for name in ("techtree_%s_item" % folder, "techtree_%s_small_item" % folder):
        span = named_block(gui, "containerWindowType", name)
        if not span:
            continue
        depth, x, w = 0, 0, None
        for ln in gui[span[0]:span[1] + 1]:
            ln = strip_comment(ln)
            if depth == 1:
                m = re.search(r"position\s*=\s*\{\s*x\s*=\s*(-?\d+)", ln)
                if m and w is None:
                    x = int(m.group(1))
                m = re.search(r"size\s*=\s*\{\s*width\s*=\s*(\d+)", ln)
                if m and w is None:
                    w = int(m.group(1))
            depth += ln.count("{") - ln.count("}")
        if w:
            lefts.append(x)
            rights.append(x + w)
            widths.append(w)
    return (min(lefts), max(rights), max(widths)) if widths else None


def gridboxes_in(lines, span):
    """[(первая, последняя строка, имя)] грид-боксов контейнера."""
    result, i = [], span[0]
    while i <= span[1]:
        if re.match(r"\s*gridboxtype\s*=\s*\{", strip_comment(lines[i])):
            end = match_span(lines, i)
            m = re.search(r"\bname\s*=\s*\"([^\"]+)\"", "\n".join(lines[i:end + 1]))
            result.append((i, end, m.group(1)))
            i = end
        i += 1
    return result


def frame_edges(gx, width, minx, maxx, slot, il, ir):
    """(левый, правый) край рамок ветки в координатах контейнера.

    Модель по скриншотам игры: x грид-бокса это его центр (левый край = gx - size.width/2), колонка x начинается
    в x*slot от левого края; рамка элемента сдвинута на FRAME_INSET и смещение контейнера элемента (il/ir)."""
    base = gx - width // 2 - FRAME_INSET
    return base + minx * slot + il, base + maxx * slot + ir


def box_attr(lines, a, b, key, field):
    # (?<![\w]) : key=size не должен совпадать с slotsize
    m = re.search(r"(?<![\w])%s\s*=\s*\{\s*%s\s*=\s*(-?\d+)" % (key, field), "\n".join(lines[a:b + 1]))
    return int(m.group(1)) if m else None


def box_width(lines, a, b):
    """Ширина, по которой движок размещает колонки: size.width, а если size нет, то slotsize.width (подтверждено у рельсов)."""
    return box_attr(lines, a, b, "size", "width") or box_attr(lines, a, b, "slotsize", "width") or 0


def set_box_attr(lines, a, b, key, field, value):
    for i in range(a, b + 1):
        new = re.sub(r"((?<![\w])%s\s*=\s*\{\s*%s\s*=\s*)-?\d+" % (key, field), lambda m: m.group(1) + str(value), lines[i], count=1)
        if new != lines[i]:
            lines[i] = new
            return True
    return False


def set_box_y(lines, a, b, value):
    for i in range(a, b + 1):
        new = re.sub(r"(position\s*=\s*\{\s*x\s*=\s*-?\d+\s+y\s*=\s*)-?\d+", lambda m: m.group(1) + str(value), lines[i], count=1)
        if new != lines[i]:
            lines[i] = new
            return


def tdf_original_x(tdf_root, folder):
    """tid -> исходный x в TDF для технологий папки: нужен только чтобы сохранить порядок веток и привязку заголовков."""
    result = {}
    for f in sorted(glob.glob(str(Path(tdf_root) / "common" / "technologies" / "*.txt"))):
        text = read(f)
        consts = constants(text)
        for tid, (a, b, blk) in find_blocks(text).items():
            for name, pos in parse_folders(blk, consts):
                if name == folder:
                    result[tid] = pos[0]
    return result


def layout_gridboxes(dst, folder, only=None, start_x=GRID_START_X, orig_x=None, move_titles=True):
    """Развести ветки по горизонтали без наложений и выставить шаг колонок по ширине элемента.

    TDF размещает грид-боксы без учёта ширины рамки (183-204 px при шаге колонки 60 px), ветки перекрываются.
    Здесь клетка сетки равна ширине клетки линий (techtree_line_item), колонки веток разведены по номерам
    (generate --col-step), каждой ветке своя полоса, между полосами зазор BAND_GAP.
    size.width бокса = половина клетки. Как движок ставит колонки внутри бокса, наверняка не известно: модель по
    скриншоту (колонка 0 начинается в x - width/2) и модель по заголовкам родных вкладок WOC и TDF (колонка 0 по
    центру на x + width/2) расходятся на width - slot/2, и при width = slot/2 дают одну и ту же точку.
    only: имена грид-боксов, которые трогать (по умолчанию все в контейнере); orig_x: исходные x из TDF (порядок и заголовки);
    move_titles=False для вкладки, чей GUI принадлежит WOC: её родные заголовки не трогаем.
    Возвращает [(имя, левый край, правый край)]."""
    span = named_block(dst, "containerWindowType", folder)
    geo = item_geometry(dst, folder)
    if span is None or geo is None:
        raise SystemExit("нет контейнера или элементов папки %s в GUI" % folder)
    il, ir, wmax = geo
    slot = line_cell_width(dst)
    if not slot:
        raise SystemExit("в GUI нет techtree_line_item: неизвестна ширина клетки линий")
    members, paths = folder_tree(folder)
    branches = branches_of(members, paths)
    boxes = [b for b in gridboxes_in(dst, span) if (only is None or b[2] in only)]
    info = []
    for k in range(len(boxes) - 1, -1, -1):  # у боксов без size добавить его явно (снизу вверх, чтобы не сбить индексы)
        a, e, n = boxes[k]
        if box_attr(dst, a, e, "size", "width") is None:
            at = next(i for i in range(a, e + 1) if re.search(r"(?<![\w])position\s*=", dst[i]))
            dst.insert(at + 1, "\t\t\t\tsize = { width = %d height = 1500 }" % (slot // 2))
    span = named_block(dst, "containerWindowType", folder)
    boxes = [b for b in gridboxes_in(dst, span) if (only is None or b[2] in only)]
    for a, e, name in boxes:
        root = name[:-5] if name.endswith("_tree") else name
        xs = [members[t][0] for t in branches.get(root, [])]
        if not xs:
            continue
        gx = box_attr(dst, a, e, "position", "x")
        old_slot = box_attr(dst, a, e, "slotsize", "width") or 60
        ox = orig_x or {}
        orig_min = min([ox[t] for t in branches[root] if t in ox] or [0])
        info.append({"a": a, "e": e, "name": name, "root": root, "gx": gx, "minx": min(xs), "maxx": max(xs),
                     "old_left": gx + orig_min * old_slot,
                     "root_center": gx + ox.get(root, members[root][0]) * old_slot + 90})
    info.sort(key=lambda d: (d["old_left"], d["name"]))
    cursor = start_x
    placed = []
    for d in info:
        # ширина грид-бокса = половина клетки: положение не зависит от выбора модели (у TDF там произвольные 100-680)
        set_box_attr(dst, d["a"], d["e"], "size", "width", slot // 2)
        width = box_width(dst, d["a"], d["e"])
        left0, _ = frame_edges(0, width, d["minx"], d["maxx"], slot, il, ir)
        new_gx = cursor + BAND_PAD - left0
        set_box_attr(dst, d["a"], d["e"], "position", "x", new_gx)
        set_box_attr(dst, d["a"], d["e"], "slotsize", "width", slot)
        lo, hi = frame_edges(new_gx, width, d["minx"], d["maxx"], slot, il, ir)
        d["band"] = (lo - BAND_PAD, hi + BAND_PAD)
        placed.append((d["name"], d["band"][0], d["band"][1]))
        cursor = d["band"][1] + BAND_GAP
    # заголовки веток: центр над своими полосами; к заголовку относятся ветки, чей корень ближе всего к нему
    titles = []
    i = span[0] if move_titles else span[1] + 1
    while i <= span[1]:
        if re.match(r"\s*instantTextBoxType\s*=\s*\{", strip_comment(dst[i]), re.I):
            end = match_span(dst, i)
            blk = "\n".join(dst[i:end + 1])
            nm = re.search(r"\bname\s*=\s*\"([^\"]+)\"", blk)
            if nm and "subtitle" in nm.group(1).lower():
                tx = box_attr(dst, i, end, "position", "x")
                mw = re.search(r"maxWidth\s*=\s*(\d+)", blk)
                titles.append({"a": i, "e": end, "x": tx, "w": int(mw.group(1)) if mw else 250})
            i = end
        i += 1
    groups = {id(t): [] for t in titles}
    for d in info:
        if titles:
            t = min(titles, key=lambda t: abs(d["root_center"] - (t["x"] + t["w"] / 2)))
            groups[id(t)].append(d)
    for t in titles:
        ds = groups[id(t)]
        if ds:
            left, right = min(d["band"][0] for d in ds), max(d["band"][1] for d in ds)
            set_box_attr(dst, t["a"], t["e"], "position", "x", int((left + right) / 2 - t["w"] / 2))
    return placed


# ---------- GUI ----------

def named_block(lines, kind, name, lo=0, hi=None):
    """(первая, последняя строка) блока `kind = {` с `name = "NAME"` на первом уровне."""
    hi = len(lines) if hi is None else hi
    for i in range(lo, hi):
        if re.match(r"^\s*%s\s*=\s*\{" % kind, strip_comment(lines[i]), re.I):
            end = match_span(lines, i)
            depth = 0
            for j in range(i, end + 1):
                ln = strip_comment(lines[j])
                if depth == 1 and re.search(r"\bname\s*=\s*\"%s\"" % re.escape(name), ln):
                    return i, end
                if depth == 0 and j == i and re.search(r"\bname\s*=\s*\"%s\"" % re.escape(name), ln):
                    return i, end
                depth += ln.count("{") - ln.count("}")
    return None


def gui_parts(folder):
    return {"container": ("containerWindowType", folder),
            "item": ("containerWindowType", "techtree_%s_item" % folder),
            "small_item": ("containerWindowType", "techtree_%s_small_item" % folder),
            "tab": ("buttonType", "%s_tab" % folder)}


def direct_blocks(lines, span):
    """[(первая, последняя строка, вид в нижнем регистре, имя)] блоков первого уровня внутри контейнера."""
    result, i = [], span[0] + 1
    while i < span[1]:
        m = re.match(r"\s*(\w+)\s*=\s*\{", strip_comment(lines[i]))
        if m:
            end = match_span(lines, i)
            name = re.search(r"\bname\s*=\s*\"([^\"]+)\"", "\n".join(strip_comment(x) for x in lines[i:end + 1]))
            result.append((i, end, m.group(1).lower(), name.group(1) if name else ""))
            i = end
        i += 1
    return result


def position_of(lines):
    """(x, y) первой позиции блока."""
    m = re.search(r"position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s+y\s*=\s*(-?\d+)", "\n".join(strip_comment(x) for x in lines))
    if not m:
        raise SystemExit("нет position = { x y } в блоке GUI: %s" % lines[0].strip())
    return int(m.group(1)), int(m.group(2))


def first_int(lines, pattern, default):
    m = re.search(pattern, "\n".join(strip_comment(x) for x in lines))
    return int(m.group(1)) if m else default


def merge_labels(src, dst, args, mine):
    """Колонка годов и заголовки перенесённых веток в родную вкладку WOC (блоки с именами tdf_*).

    Без них ветки TDF (1945-2030) читаются по родной колонке годов 1936-1945 и стоят без названий. Вертикаль
    берётся из TDF и сдвигается так же, как грид-боксы (--grid-y минус y боксов TDF); заголовок ставится по
    центру колонок своих веток и набирается шрифтом родных заголовков вкладки. Возвращает ключи локализации."""
    s_span = named_block(src, "containerWindowType", args.folder)
    src_boxes = {name: src[a:e + 1] for a, e, name in gridboxes_in(src, s_span) if name in mine}
    box_ys = {position_of(blk)[1] for blk in src_boxes.values()}
    if len(box_ys) != 1:
        raise SystemExit("грид-боксы веток в TDF стоят на разной высоте %s: сдвиг подписей неоднозначен" % sorted(box_ys))
    shift = args.grid_y - box_ys.pop()

    d_span = named_block(dst, "containerWindowType", args.folder)
    members, paths = folder_tree(args.folder)
    branches = branches_of(members, paths)
    orig_x = tdf_original_x(args.tdf_root, args.folder)
    slot = line_cell_width(dst)
    il = item_geometry(dst, args.folder)[0]
    geo = {}  # корень -> (левый край рамок, центр левой колонки, центр правой, центр ветки в координатах TDF)
    for a, e, name in gridboxes_in(dst, d_span):
        if name not in mine:
            continue
        root = name[:-5]
        xs = [members[t][0] for t in branches[root]]
        base = frame_edges(box_attr(dst, a, e, "position", "x"), box_width(dst, a, e), 0, 0, slot, 0, 0)[0]
        src_blk = src_boxes[name]
        tdf_slot = first_int(src_blk, r"slotsize\s*=\s*\{\s*width\s*=\s*(\d+)", 60)
        tdf_width = first_int(src_blk, r"(?<![\w])size\s*=\s*\{\s*width\s*=\s*(\d+)", 0)
        ox = [orig_x[t] for t in branches[root] if t in orig_x]
        geo[root] = (base + min(xs) * slot + il, base + slot // 2 + min(xs) * slot, base + slot // 2 + max(xs) * slot,
                     position_of(src_blk)[0] + tdf_width / 2 + (min(ox) + max(ox)) / 2 * tdf_slot)

    own = direct_blocks(dst, d_span)
    native = [(a, e, kind, name) for a, e, kind, name in own if not name.startswith("tdf_")]
    fonts = Counter(f for a, e, kind, name in native if kind == "instanttextboxtype" and "subtitle" in name.lower()
                    for f in re.findall(r"\bfont\s*=\s*\"([^\"]+)\"", "\n".join(dst[a:e + 1])))
    taken = woc_loc_keys() | block_loc_keys([ln for a, e, kind, name in native for ln in dst[a:e + 1]])
    src_loc, entries, out = tdf_loc(args.tdf_root), {}, []

    def renamed(blk, name):
        i = next(i for i, ln in enumerate(blk) if re.search(r"\bname\s*=\s*\"%s\"" % re.escape(name), strip_comment(ln)))
        blk[i] = blk[i].replace('"%s"' % name, '"tdf_%s"' % name, 1)
        return blk

    def moved(blk, x, y):
        i = depth1_line(blk, r"position\s*=\s*\{")
        blk[i] = re.sub(r"(\bx\s*=\s*)-?\d+", lambda m: m.group(1) + str(x), blk[i], count=1)
        blk[i] = re.sub(r"(\by\s*=\s*)-?\d+", lambda m: m.group(1) + str(y), blk[i], count=1)
        return blk

    src_blocks = direct_blocks(src, s_span)
    years = [(a, e, name) for a, e, kind, name in src_blocks if kind == "containerwindowtype" and "year" in name.lower()]
    if len(years) > 1:
        raise SystemExit("в TDF несколько колонок годов (%s): расставить вручную" % [n for _, _, n in years])
    for a, e, name in years:
        blk = src[a:e + 1]
        width = first_int(blk, r"(?<![\w])size\s*=\s*\{\s*width\s*=\s*(\d+)", 130)
        x = min(g[0] for g in geo.values()) - width - YEAR_COL_MARGIN
        out.append(("containerWindowType", "tdf_" + name, moved(renamed(blk, name), x, position_of(blk)[1] + shift)))

    titles = [(a, e, name) for a, e, kind, name in src_blocks if kind == "instanttextboxtype" and "subtitle" in name.lower()]
    centers = {name: position_of(src[a:e + 1])[0] + first_int(src[a:e + 1], r"maxWidth\s*=\s*(\d+)", 250) / 2 for a, e, name in titles}
    nearest = {root: min(centers, key=lambda n: abs(centers[n] - g[3])) for root, g in geo.items()} if centers else {}
    for a, e, name in titles:
        roots = [r for r in geo if nearest.get(r) == name]
        if not roots:
            continue
        blk = src[a:e + 1]
        width = first_int(blk, r"maxWidth\s*=\s*(\d+)", 250)
        x = (min(geo[r][1] for r in roots) + max(geo[r][2] for r in roots)) // 2 - width // 2
        blk = moved(renamed(blk, name), x, position_of(blk)[1] + shift)
        if fonts:
            blk = [re.sub(r'(\bfont\s*=\s*")[^"]*(")', lambda m: m.group(1) + fonts.most_common(1)[0][0] + m.group(2), ln) for ln in blk]

        def keyed(m):
            key = m.group(3)
            if not LOC_KEY_RE.fullmatch(key):
                return m.group(0)
            new = "TDF_" + key if key in taken else key  # занятый родным GUI ключ не переопределяем
            if key in src_loc:
                entries[new] = src_loc[key]
            return '%s%s"%s"' % (m.group(1), m.group(2), new)

        out.append(("instantTextBoxType", "tdf_" + name, [LOC_REF_RE.sub(keyed, ln) for ln in blk]))

    for kind, name, blk in out:
        span = named_block(dst, kind, name)
        if span:  # повторный запуск: заменить на месте
            dst[span[0]:span[1] + 1] = blk
        else:
            end = named_block(dst, "containerWindowType", args.folder)[1]
            dst[end:end] = blk
    return entries


def merge_gridboxes(args):
    """Вкладка уже есть в WOC: дописать в её контейнер грид-боксы корней TDF, которых там нет."""
    src = read(Path(args.tdf_root) / "interface" / "countrytechtreeview.gui").split("\n")
    dst = read(GUI_FILE).split("\n")
    s_span = named_block(src, "containerWindowType", args.folder)
    d_span = named_block(dst, "containerWindowType", args.folder)
    if s_span is None or d_span is None:
        raise SystemExit("контейнер %s есть не в обоих GUI" % args.folder)
    present = set(re.findall(r"gridboxtype\s*=\s*\{\s*name\s*=\s*\"([^\"]+)\"", "\n".join(dst[d_span[0]:d_span[1] + 1])))
    boxes, i = [], s_span[0]
    while i <= s_span[1]:
        if re.match(r"\s*gridboxtype\s*=\s*\{", strip_comment(src[i])):
            end = match_span(src, i)
            blk = src[i:end + 1]
            name = re.search(r"\bname\s*=\s*\"([^\"]+)\"", "\n".join(blk)).group(1)
            if name not in present:
                boxes.append(blk)
            i = end
        i += 1
    generated_ids = set()
    for f in TECH_DIR.glob(GENERATED_GLOB):
        generated_ids.update(find_blocks(read(f)))
    out = [ln for blk in boxes for ln in blk]
    dst[d_span[1]:d_span[1]] = out
    # перекладываются все грид-боксы веток, корни которых перенесены из TDF (и только они)
    mine = {name for a, e, name in gridboxes_in(dst, named_block(dst, "containerWindowType", args.folder))
            if name.endswith("_tree") and name[:-5] in generated_ids}
    for a, e, name in gridboxes_in(dst, named_block(dst, "containerWindowType", args.folder)):
        if name in mine:
            set_box_y(dst, a, e, args.grid_y)  # ряд как у родных боксов вкладки
    placed = layout_gridboxes(dst, args.folder, only=mine, start_x=args.grid_x, orig_x=tdf_original_x(args.tdf_root, args.folder), move_titles=False)
    entries = merge_labels(src, dst, args, mine)
    # вкладка с квадратными рамками без какого-то состояния (у электроники нет branch, а с XOR оно нужно)
    frames_path = IFACE_DIR / ("tdf_%s_frames.gfx" % args.folder)
    if frames_path.exists():
        frames_path.unlink()
    have = defined_sprites()
    missing = [st for st in BG_STATES if "GFX_technology_%s_%s_item_bg" % (args.folder, st) not in have]
    if 0 < len(missing) < len(BG_STATES):
        frames = item_bg_sprites(args.folder, DONOR_FOLDER + "_small", kind="", states=missing)
        frames_path.write_text("spriteTypes = {\n" + "\n".join(frames) + "\n}\n", encoding="utf-8", newline="")
    GUI_FILE.write_text("\n".join(dst), encoding="utf-8", newline="")
    gui_loc_path = LOC_DIR / ("tdf_%s_gui_l_english.yml" % args.folder)
    if gui_loc_path.exists():
        gui_loc_path.unlink()
    if entries:
        write_loc(gui_loc_path, entries)
    print("локализация GUI: ключей %d" % len(entries))
    print("GUI: в %s добавлено новых грид-боксов: %d, разложено %d, полосы: %s" % (args.folder, len(boxes), len(placed), [(n[:-5], a, b) for n, a, b in placed]))


def stub_gui(args):
    """Папка зарегистрирована в technology_tags, а контейнера и кнопки вкладки в GUI нет (движок ругается каждый кадр):
    добавить пустой контейнер и скрытую кнопку вкладки."""
    dst = read(GUI_FILE).split("\n")
    container = ["\t\tcontainerWindowType = {", '\t\t\tname = "%s"' % args.folder, "\t\t\tposition = { x=0 y=47 }",
                 "\t\t\tsize = { width = 100%% height = 100%% }", "\t\t\tmargin = { top = 13 left = 13 bottom = 24 right = 25}",
                 "\t\t\tdrag_scroll = { left middle }", '\t\t\tverticalScrollbar = "right_vertical_slider"',
                 '\t\t\thorizontalScrollbar = "bottom_horizontal_slider"', "\t\t}", ""]
    tab = ["\t\t\tbuttonType = {", '\t\t\t\tname = "%s_tab"' % args.folder, "\t\t\t\tposition = { x = %d y = 0 }" % args.tab_x,
           '\t\t\t\tquadTextureSprite = "%s"' % args.tab_sprite, "\t\t\t\tframe = 1", "\t\t\t\thide = yes", "\t\t\t}"]
    for kind, name, lines, where in (("containerWindowType", args.folder, container, "before_tabs"),
                                     ("buttonType", args.folder + "_tab", tab, "in_tabs")):
        span = named_block(dst, kind, name)
        if span:
            dst[span[0]:span[1] + 1] = lines[:-1] if where == "before_tabs" else lines
            continue
        tabs = named_block(dst, "containerWindowType", "folder_tabs")
        at = tabs[0] if where == "before_tabs" else tabs[1]
        dst[at:at] = lines
    GUI_FILE.write_text("\n".join(dst), encoding="utf-8", newline="")
    print("GUI: для папки %s добавлены пустой контейнер и скрытая кнопка вкладки (x=%d)" % (args.folder, args.tab_x))


def depth1_line(lines, pattern):
    """Индекс строки, найденной на первом уровне блока (не во вложенных)."""
    depth = 0
    for i, ln in enumerate(lines):
        ln = strip_comment(ln)
        if depth == 1 and re.search(pattern, ln):
            return i
        depth += ln.count("{") - ln.count("}")
    return None


def adapt_item_blocks(parts, donor):
    """Малая рамка берётся из пехотной вкладки WOC (квадрат 72x72), большая остаётся как в TDF (183x84).

    Квадрат ставится с x=0 (центр на вертикали линий при клетке 70), иконка по центру: в TDF и WOC есть 64x64
    и 61x54. Названия у квадрата нет, как в пехотной вкладке: оно в подсказке."""
    if "small_item" not in parts:
        return
    blk = [ln.replace("techtree_%s_small_item" % DONOR_FOLDER, parts["small_name"]) for ln in donor]
    for i, ln in enumerate(blk):
        if re.match(r"\s*iconType\s*=\s*\{", ln) and re.search(r"\bname\s*=\s*\"Icon\"", blk[i + 1]):
            end = match_span(blk, i)
            for j in range(i, end + 1):
                if re.search(r"position\s*=", blk[j]):
                    indent = blk[j][:len(blk[j]) - len(blk[j].lstrip())]
                    blk[j] = indent + "position = { x=36 y=36 }\n" + indent + "centerposition = yes"
            break
    parts["small_item"] = "\n".join(blk).split("\n")


def item_bg_sprites(folder, donor_prefix, kind="small_", states=None):
    """Спрайты фона квадратных рамок папки folder_small: копии блоков donor_prefix из GUI-графики WOC."""
    have = {}
    for f in sorted(glob.glob(str(IFACE_DIR / "**" / "*.gfx"), recursive=True)):
        if not Path(f).name.startswith("tdf_"):
            have.update(sprite_blocks(f))
    out = []
    for state in states or BG_STATES:
        src = "GFX_technology_%s_%s_item_bg" % (donor_prefix, state)
        if src not in have:
            raise SystemExit("в WOC нет спрайта %s" % src)
        out.append(have[src].replace('"%s"' % src, '"GFX_technology_%s_%s%s_item_bg"' % (folder, kind, state)))
    return out


def forced_small_folders(folder):
    """Папки общих с folder технологий с force_use_small_tech_layout: в каждой из них нужен малый элемент.

    Родные технологии WOC, у которых этот флаг стоит сам по себе (артиллерия, флот), не трогаем."""
    out = set()
    for f in sorted(TECH_DIR.glob("*.txt")):
        text = read(f)
        consts = constants(text)
        for tid, (a, b, blk) in find_blocks(text).items():
            if f.name.startswith("tdf_") or not re.search(r"^\t\tforce_use_small_tech_layout\s*=\s*yes", blk, re.M):
                continue
            names = {name for name, pos in parse_folders(blk, consts)}
            if folder in names:
                out |= names
    return out


def adopt_orphans(gui, moved_to):
    """Вкладки, откуда технологии переехали в moved_to: их потомкам там нужен свой грид-бокс.

    Бокс копируется с бокса переехавшего предка под именем потомка: позиции технологий считаются от бокса,
    поэтому ветка остаётся на прежнем месте."""
    paths = {tid: woc_leads(blk) for tid, (f, blk) in woc_blocks().items()}
    parents = {}
    for tid, targets in paths.items():
        for target in targets:
            parents.setdefault(target, []).append(tid)
    added = []
    for folder in sorted(block_names(read(TAGS_FILE), "technology_folders")):
        members = folder_tree(folder)[0]
        if folder == moved_to or not members:
            continue
        inside = {target for tid in members for target in paths.get(tid, [])}
        for root in sorted(set(members) - inside):
            span = named_block(gui, "containerWindowType", folder)
            boxes = {name: (a, e) for a, e, name in gridboxes_in(gui, span)} if span else {}
            queue, seen = list(parents.get(root, [])), set()
            while queue and root + "_tree" not in boxes:
                parent = queue.pop(0)
                if parent in seen or parent in members:
                    continue
                seen.add(parent)
                if parent + "_tree" in boxes:
                    a, e = boxes[parent + "_tree"]
                    copy = [ln.replace('"%s_tree"' % parent, '"%s_tree"' % root) for ln in gui[a:e + 1]]
                    gui[e + 1:e + 1] = copy
                    added.append(root)
                    break
                queue += parents.get(parent, [])
    return added


def port_gui(args):
    if args.stub:
        return stub_gui(args)
    if args.merge:
        return merge_gridboxes(args)
    src = read(Path(args.tdf_root) / "interface" / "countrytechtreeview.gui").split("\n")
    dst = read(GUI_FILE).split("\n")
    parts = {}
    for key, (kind, name) in gui_parts(args.folder).items():
        span = named_block(src, kind, name)
        if span is None and key == "small_item":
            continue  # малый элемент есть не у каждой вкладки
        if span is None:
            raise SystemExit("в GUI TDF нет блока %s %s" % (kind, name))
        parts[key] = src[span[0]:span[1] + 1]
    frames = []
    if args.as_tdf:
        wanted = re.compile(r"GFX_technology_%s(_small)?_(%s)_item_bg$" % (re.escape(args.folder), "|".join(BG_STATES)))
        frames += [blk for name, blk in sprite_blocks(Path(args.tdf_root) / "interface" / "countrytechtreeview.gfx").items()
                   if wanted.match(name)]
    elif "small_item" in parts:
        donor = named_block(dst, "containerWindowType", "techtree_%s_small_item" % DONOR_FOLDER)
        if donor is None:
            raise SystemExit("в GUI WOC нет малого элемента %s" % DONOR_FOLDER)
        parts["small_name"] = gui_parts(args.folder)["small_item"][1]
        adapt_item_blocks(parts, dst[donor[0]:donor[1] + 1])
        del parts["small_name"]
        frames += item_bg_sprites(args.folder, DONOR_FOLDER + "_small")
    # позиция кнопки вкладки
    adapt = load_adapt(args.adapt)
    if args.adapt:  # подписи годов вкладки
        parts["container"] = [re.sub(r'(\btext\s*=\s*")(\d{4})(")', lambda m: m.group(1) + adapt["labels"].get(m.group(2), m.group(2)) + m.group(3), ln)
                              for ln in parts["container"]]
    parts["tab"] = [re.sub(r"(position\s*=\s*\{\s*x\s*=\s*)-?\d+", r"\g<1>%d" % args.tab_x, ln, count=1) if "position" in ln else ln
                    for ln in parts["tab"]]
    for key, lines in parts.items():
        kind, name = gui_parts(args.folder)[key]
        span = named_block(dst, kind, name)
        if span:  # уже есть: заменить на месте
            dst[span[0]:span[1] + 1] = lines
            continue
        if key == "container":
            anchor = named_block(dst, "containerWindowType", "folder_tabs")
            at = anchor[0]
        elif key == "tab":
            tabs = named_block(dst, "containerWindowType", "folder_tabs")
            at = tabs[1]  # перед закрывающей скобкой folder_tabs
        else:
            anchor = named_block(dst, "containerWindowType", "techtree_industry_folder_item")
            at = anchor[1] + 1
        dst[at:at] = lines
    # общим технологиям с принудительно малой рамкой нужен малый элемент и в их родной папке: копия большого
    for folder in [] if args.as_tdf else sorted(forced_small_folders(args.folder) - {args.folder}):
        big_name, small_name = "techtree_%s_item" % folder, "techtree_%s_small_item" % folder
        big = named_block(dst, "containerWindowType", big_name)
        if big is None:
            raise SystemExit("в GUI WOC нет элемента %s" % big_name)
        copy = [ln.replace('"%s"' % big_name, '"%s"' % small_name) for ln in dst[big[0]:big[1] + 1]]
        span = named_block(dst, "containerWindowType", small_name)
        if span:
            dst[span[0]:span[1] + 1] = copy
        else:
            dst[big[1] + 1:big[1] + 1] = copy
        frames += item_bg_sprites(folder, folder)
    frames_path = IFACE_DIR / ("tdf_%s_frames.gfx" % args.folder)
    if frames_path.exists():
        frames_path.unlink()
    if frames:
        head = VERBATIM_MARK + "\n" if args.as_tdf else ""
        frames_path.write_text(head + "spriteTypes = {\n" + "\n".join(frames) + "\n}\n", encoding="utf-8", newline="")
    if args.as_tdf:
        placed = []
        print("боксы для потомков переехавших технологий: %s" % adopt_orphans(dst, args.folder))
        for name in args.drop_title:  # заголовок колонки, которая целиком переехала
            span = named_block(dst, "instantTextBoxType", name)
            if span:
                del dst[span[0]:span[1] + 1]
    else:
        placed = layout_gridboxes(dst, args.folder, orig_x=tdf_original_x(args.tdf_root, args.folder))
    src_loc, have_loc = tdf_loc(args.tdf_root), woc_loc_keys()
    gui_entries = {k: src_loc[k] for k in sorted(gui_loc_keys(dst, args.folder)) if k in src_loc and k not in have_loc}
    gui_entries.update({k: v for k, v in adapt["text"].items() if k in gui_entries})
    gui_loc_path = LOC_DIR / ("tdf_%s_gui_l_english.yml" % args.folder)
    if gui_loc_path.exists():
        gui_loc_path.unlink()
    if gui_entries:
        write_loc(gui_loc_path, gui_entries)
    print("локализация GUI: ключей %d" % len(gui_entries))
    GUI_FILE.write_text("\n".join(dst), encoding="utf-8", newline="")
    print("GUI: перенесено блоков %d (контейнер %d строк), вкладка x=%d, веток разложено %d, ширина %d px"
          % (len(parts), len(parts["container"]), args.tab_x, len(placed), placed[-1][2] if placed else 0))


# ---------- check ----------

def check():
    errors, notes = [], []
    files = sorted(TECH_DIR.glob(GENERATED_GLOB))
    if not files:
        errors.append("нет файлов %s" % GENERATED_GLOB)
    for f in files + sorted(IFACE_DIR.glob("tdf_*_icons.gfx")):
        raw = f.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf") or any(b > 127 for b in raw):
            errors.append("%s: BOM или не-ASCII (парсер игры падает на BOM после комментариев)" % f.name)
    seen, all_ids = {}, set()
    for f in sorted(TECH_DIR.glob("*.txt")):
        for tid in find_blocks(read(f)):
            if tid in seen:
                errors.append("повторный ID %s: %s и %s" % (tid, seen[tid], f.name))
            seen[tid] = f.name
            all_ids.add(tid)
    tags_text = read(TAGS_FILE)
    categories = set(block_names(tags_text, "technology_categories"))
    folders = set(block_names(tags_text, "technology_folders"))
    stray = [n for n in tags_text[slice(*block_span(tags_text, "technology_folders"))].split() if n.startswith("CAT_")]
    if stray:
        errors.append("категории внутри technology_folders: %s" % stray[:3])
    sprites = defined_sprites()
    gui = read(GUI_FILE).split("\n")
    # все технологии с их папками и путями
    members, paths, generated, native_in, xors = {}, {}, set(), {}, {}
    for f in sorted(TECH_DIR.glob("*.txt")):
        text = read(f)
        consts = constants(text)
        for tid, (a, b, blk) in find_blocks(text).items():
            paths[tid] = woc_leads(blk)
            xors[tid] = xor_ids(blk)
            tech_folders = parse_folders(blk, consts)
            if tech_folders and not f.name.startswith("tdf_"):
                native_in.setdefault(tech_folders[0][0], set()).add(tid)  # первая папка технологии WOC: её родная вкладка
            for name, pos in tech_folders:
                members.setdefault(name, {})[tid] = pos
            if f.name.startswith("tdf_"):
                t = parse_tech(blk, consts)
                generated.add(tid)
                extra = set(t["dropped"]) - {"enable_equipments"}  # остаётся ради большой рамки (--keep-equipment)
                if extra:
                    errors.append("%s: лишние ключи %s" % (tid, sorted(extra)))
                if t["research_cost"] is None or t["start_year"] is None or not t["folders"]:
                    errors.append("%s: нет research_cost/start_year/folder" % tid)
                for target in paths[tid]:
                    if target not in all_ids:
                        errors.append("%s: leads_to_tech -> %s не определён" % (tid, target))
                for c in t["categories"]:
                    if c not in categories:
                        errors.append("%s: категория %s не зарегистрирована в technology_categories" % (tid, c))
                for name, _ in t["folders"]:
                    if name not in folders:
                        errors.append("%s: папка %s не зарегистрирована в technology_folders" % (tid, name))
                if "GFX_%s_medium" % tid not in sprites:
                    errors.append("%s: нет спрайта GFX_%s_medium" % (tid, tid))
    widths, equipped = sprite_widths(), set()
    known_equipment = equipment_ids()
    for tid, (f, blk) in woc_blocks().items():
        for eb in sub_blocks(blk, "enable_equipments"):
            equipped.add(tid)
            if f.name.startswith("tdf_"):
                errors += ["%s: в WOC нет техники %s" % (tid, e) for e in re.findall(ID_RE, eb.split("{", 1)[1].rsplit("}", 1)[0])
                           if e not in known_equipment]
    for folder in sorted({f for g in members if generated & set(members[g]) for f in forced_small_folders(g)}):
        if named_block(gui, "containerWindowType", "techtree_%s_small_item" % folder) is None:
            errors.append("папка %s: технология требует малой рамки, а элемента techtree_%s_small_item нет" % (folder, folder))
    for tid in sorted(generated):
        for other in xors[tid]:
            if other not in all_ids:
                errors.append("%s: XOR -> %s не определён" % (tid, other))
            elif tid not in xors[other]:
                errors.append("%s: XOR с %s не взаимный" % (tid, other))
    # у каждой не-доктринной папки должны быть контейнер и кнопка вкладки: иначе движок ругается каждый кадр
    a, b = block_span(tags_text, "technology_folders")
    body, i = tags_text[a:b].split("\n"), 0
    while i < len(body):
        m = re.match(r"^\t(\w+)\s*=\s*\{", strip_comment(body[i]))
        if m:
            end = match_span(body, i)
            if not re.search(r"\bdoctrine\s*=\s*yes", "\n".join(strip_comment(x) for x in body[i:end + 1])):
                if named_block(gui, "containerWindowType", m.group(1)) is None:
                    errors.append("папка %s: нет контейнера в countrytechtreeview.gui" % m.group(1))
                if named_block(gui, "buttonType", m.group(1) + "_tab") is None:
                    errors.append("папка %s: нет кнопки %s_tab в folder_tabs" % (m.group(1), m.group(1)))
            i = end
        i += 1
    # папки с перенесёнными технологиями: контейнер, грид-боксы корней, элементы, вкладка
    verbatim = {f.name[len("tdf_"):-len("_frames.gfx")] for f in IFACE_DIR.glob("tdf_*_frames.gfx")
                if read_lossy(f).startswith(VERBATIM_MARK)}
    for folder in verbatim:  # вкладка целиком из TDF, а не родная вкладка WOC
        native_in.pop(folder, None)
    for folder in sorted(x for x, m in members.items() if generated & set(m)):
        tids = members[folder]
        span = named_block(gui, "containerWindowType", folder)
        if span is None:
            errors.append("папка %s: нет контейнера в countrytechtreeview.gui" % folder)
            continue
        block = "\n".join(gui[span[0]:span[1] + 1])
        boxes = set(re.findall(r"gridboxtype\s*=\s*\{\s*name\s*=\s*\"([^\"]+)_tree\"", block))
        targets = {tg for tid in tids for tg in paths.get(tid, []) if tg in tids}
        roots = [tid for tid in tids if tid not in targets]
        branch_map = branches_of(tids, paths)
        for r in roots:
            if r not in boxes:
                errors.append("папка %s: у корня %s нет грид-бокса %s_tree" % (folder, r, r))
        owner = {}
        for r in roots:  # ветка каждого корня; в одной ветке позиции не должны совпадать
            stack, branch = [r], set()
            while stack:
                u = stack.pop()
                if u in branch:
                    continue
                branch.add(u)
                stack += [v for v in paths.get(u, []) if v in tids]
            cells = Counter(tids[u] for u in branch)
            for cell, n in cells.items():
                if n > 1:
                    errors.append("папка %s: ветка %s, совпадение позиций %s" % (folder, r, cell))
        geo = item_geometry(gui, folder)

        def frame_width(tid, folder=folder):
            """Ширина видимой рамки: фон папки, иначе ширина контейнера элемента."""
            small = tid not in equipped and named_block(gui, "containerWindowType", "techtree_%s_small_item" % folder) is not None
            kind = "_small" if small else ""
            sp = named_block(gui, "containerWindowType", "techtree_%s%s_item" % (folder, kind))
            own = widths.get("GFX_technology_%s%s_unavailable_item_bg" % (folder, kind))
            return own or (first_int(gui[sp[0]:sp[1] + 1], r"size\s*=\s*\{\s*width\s*=\s*(\d+)", 0) if sp else 0)

        if geo and folder not in verbatim:  # полосы веток (с шагом колонки и шириной рамки) не должны пересекаться, позиции боксов не отрицательные
            il, ir, wmax = geo
            cell = line_cell_width(gui)
            bands = []
            for a, e, bname in gridboxes_in(gui, span):
                root = bname[:-5] if bname.endswith("_tree") else bname
                xs = [tids[t][0] for t in branch_map.get(root, [])]
                gx = box_attr(gui, a, e, "position", "x")
                slot = box_attr(gui, a, e, "slotsize", "width") or 60
                width = box_width(gui, a, e)
                if xs and gx is not None:
                    lo, hi = frame_edges(gx, width, min(xs), max(xs), slot, il, ir)
                    bands.append((lo - BAND_PAD, hi + BAND_PAD, root, gx))
                    if root in generated and cell and slot != cell:
                        errors.append("папка %s: у грид-бокса %s_tree клетка %d px, а у линий связи %d px (линии рвутся)" % (folder, root, slot, cell))
                    if root in generated and cell and width != cell // 2:
                        errors.append("папка %s: у грид-бокса %s_tree ширина %d px вместо %d (положение зависит от модели движка)" % (folder, root, width, cell // 2))
                    cells = sorted((tids[t][1], tids[t][0], frame_width(t)) for t in branch_map.get(root, []))
                    if root in generated and any(r1 == r2 and (x2 - x1) * slot < (w1 + w2) / 2
                                                 for (r1, x1, w1), (r2, x2, w2) in zip(cells, cells[1:])):
                        errors.append("папка %s: в ветке %s колонки ближе ширины рамки" % (folder, root))
            for lo1, hi1, r1, gx1 in bands:
                if r1 in generated and gx1 < 0:
                    errors.append("папка %s: у грид-бокса %s_tree отрицательная позиция x=%d" % (folder, r1, gx1))
                if r1 in generated and lo1 + BAND_PAD < GRID_START_X:
                    errors.append("папка %s: ветка %s заходит на подписи годов (левый край %d)" % (folder, r1, lo1 + BAND_PAD))
            for i1, (lo1, hi1, r1, _) in enumerate(bands):
                for lo2, hi2, r2, _ in bands[i1 + 1:]:
                    if (r1 in generated or r2 in generated) and lo1 < hi2 and lo2 < hi1:
                        errors.append("папка %s: ветки %s и %s перекрываются по горизонтали" % (folder, r1, r2))
        small_sp = named_block(gui, "containerWindowType", "techtree_%s_small_item" % folder)
        if small_sp:
            missing = [st for st in BG_STATES if "GFX_technology_%s_small_%s_item_bg" % (folder, st) not in sprites]
            if missing and not native_in.get(folder):
                errors.append("папка %s: нет квадратных фонов малой рамки: %s" % (folder, missing))
            limit = widths.get("GFX_technology_%s_small_unavailable_item_bg" % folder)
            for tid in sorted(generated & set(tids)):
                icon = widths.get("GFX_%s_medium" % tid)
                if limit and icon and icon > limit and tid not in equipped:
                    errors.append("%s: иконка %d px не помещается в квадрат %d px, нужна большая рамка" % (tid, icon, limit))
        for key, (kind, name) in gui_parts(folder).items():
            sp = named_block(gui, kind, name)
            if sp is None and key == "small_item":
                continue
            if sp is None:
                errors.append("папка %s: нет блока GUI %s" % (folder, name))
                continue
            for ref in re.findall(r"(?i)(?:quadTextureSprite|spriteType)\s*=\s*\"([^\"]+)\"", "\n".join(gui[sp[0]:sp[1] + 1])):
                if ref not in sprites:
                    errors.append("GUI %s: спрайт %s не определён" % (name, ref))
    # локализация: формат yml, названия технологий, ключи GUI и папки
    for f in sorted(LOC_DIR.glob("tdf_*.yml")):
        raw = f.read_bytes()
        if not raw.startswith(b"\xef\xbb\xbf") or raw[3:].split(b"\n")[0].strip() != b"l_english:" or b"\r" in raw:
            errors.append("%s: нужен UTF-8 с BOM, первая строка l_english:, переводы строк LF" % f.name)
    loc_keys = woc_loc_keys(skip_prefix="\0")
    nameless = sorted(t for t in generated if t not in loc_keys)
    if nameless:
        notes.append("без названия в локализации (в TDF их тоже нет): %s" % nameless)
    for t in sorted(generated):
        if t in loc_keys and t + "_desc" not in loc_keys:
            errors.append("%s: есть название, нет описания %s_desc" % (t, t))
    for folder in sorted(x for x, m in members.items() if generated & set(m)):
        if folder not in loc_keys:
            errors.append("папка %s: нет ключа локализации (подпись кнопки вкладки)" % folder)
        if native_in.get(folder):  # в родном GUI проверяем только свои блоки tdf_*
            span = named_block(gui, "containerWindowType", folder)
            own = [ln for a, e, kind, name in direct_blocks(gui, span) if name.startswith("tdf_") for ln in gui[a:e + 1]] if span else []
            keys = block_loc_keys(own)
        else:
            keys = gui_loc_keys(gui, folder)
        for key in sorted(keys):
            if key not in loc_keys:
                errors.append("GUI папки %s: нет ключа локализации %s" % (folder, key))
    # текстуры иконок: отсутствующие в gfx/, но используемые прежними спрайтами WOC, не считаются ошибкой этого переноса
    # (то же самое уже у WOC), но и не гарантированы в игре: gfx/interface/technologies заменяется в descriptor.mod
    used_by_woc = set()
    for f in glob.glob(str(IFACE_DIR / "**" / "*.gfx"), recursive=True):
        if not Path(f).name.startswith("tdf_"):
            used_by_woc.update(t.lower() for t in re.findall(r"(?i)texturefile\s*=\s*\"([^\"]+)\"", read_lossy(f)))
    total, absent, vanilla = 0, [], 0
    for f in glob.glob(str(IFACE_DIR / "tdf_*_icons.gfx")):
        for tex in set(re.findall(r"(?i)texturefile\s*=\s*\"([^\"]+)\"", read_lossy(f))):
            total += 1
            if not (ROOT / tex).exists():
                if tex.lower() in used_by_woc:
                    vanilla += 1
                else:
                    absent.append(tex)
    if total:
        notes.append("иконки: текстур %d, нет в gfx/ репозитория: %d, ещё %d отсутствуют в репозитории, но на них ссылаются прежние спрайты WOC (descriptor.mod заменяет gfx/interface/technologies, в игре их может не быть); отображение не проверено в игре"
                     % (total, len(absent), vanilla))
        errors += ["нет текстуры %s" % t for t in sorted(absent)]
    for e in errors[:25]:
        print("ОШИБКА:", e)
    if len(errors) > 25:
        print("... и ещё ошибок: %d" % (len(errors) - 25))
    for n in notes:
        print("Примечание:", n)
    if not errors:
        print("tdf_tech_skeleton: %d файлов, %d технологий в базе, ошибок нет" % (len(files), len(all_ids)))
    return 1 if errors else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--tdf-root", required=True, help="каталог TDF mdredux")
    g.add_argument("--source", required=True, help="файл в common/technologies TDF, например industry.txt")
    g.add_argument("--folder", required=True, help="папка WOC, куда класть технологии, например civilian_folder")
    g.add_argument("--ledger", default="civilian", help="ledger новой папки в technology_folders")
    g.add_argument("--adapt", help="таблица адаптации: годы, строки, иконки, названия и описания")
    g.add_argument("--as-tdf", action="store_true",
                   help="как в TDF: позиции без перенумерации, техника сохраняется, общие технологии переезжают в эту папку")
    g.add_argument("--keep-equipment", action="store_true",
                   help="оставить enable_equipments у новых технологий: им нужна большая рамка под широкую иконку")
    g.add_argument("--col-step", type=int, default=3,
                   help="шаг колонок ветки в клетках сетки: ceil(ширина рамки 204 / клетка 70) = 3")
    u = sub.add_parser("gui")
    u.add_argument("--tdf-root", default="")
    u.add_argument("--folder", required=True)
    u.add_argument("--tab-x", type=int, default=0, help="x кнопки вкладки в folder_tabs (без --merge)")
    u.add_argument("--stub", action="store_true", help="папка уже зарегистрирована, но GUI нет: пустой контейнер и скрытая вкладка")
    u.add_argument("--tab-sprite", default="", help="с --stub: спрайт кнопки вкладки")
    u.add_argument("--adapt", help="таблица адаптации: подписи годов и заголовки веток")
    u.add_argument("--as-tdf", action="store_true", help="скопировать вкладку TDF без переделок (элементы, боксы, спрайты)")
    u.add_argument("--drop-title", action="append", default=[], help="с --as-tdf: убрать заголовок опустевшей колонки")
    u.add_argument("--merge", action="store_true", help="вкладка уже есть в WOC: только добавить недостающие грид-боксы")
    u.add_argument("--grid-x", type=int, default=0, help="с --merge: x левого края первой добавляемой ветки")
    u.add_argument("--grid-y", type=int, default=0, help="с --merge: y добавляемых грид-боксов (как у родных боксов вкладки)")
    sub.add_parser("check")
    a = p.parse_args()
    if a.cmd == "generate":
        generate(a)
        return 0
    if a.cmd == "gui":
        port_gui(a)
        return 0
    return check()


if __name__ == "__main__":
    sys.exit(main())
