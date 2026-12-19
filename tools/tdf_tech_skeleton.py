#!/usr/bin/env python3
"""Перенос дерева технологий из TDF в WOC (issue #13): скелет, иконки, GUI вкладки.

Скелет = ID, research_cost, start_year, folder/position, path (leads_to_tech),
categories. Модификаторы, ai_will_do, эффекты и прочее отбрасываются: это
класс «Внешнее» (AGENTS.md), в WOC такие вещи вписываются отдельным этапом.

Как устроена вкладка (выяснено на данных TDF): каждый корень ветки имеет в
interface/countrytechtreeview.gui свой gridboxtype `<ID корня>_tree` с
пиксельной позицией, а x/y в файле технологии отсчитываются внутри него. Поэтому
позиции переносятся как есть, а без грид-бокса корня технологии в игре не видны.

Команды (из корня репозитория, --tdf-root это каталог TDF mdredux):
  python3 -I tools/tdf_tech_skeleton.py generate --tdf-root R --source industry.txt --folder civilian_folder
  python3 -I tools/tdf_tech_skeleton.py gui --tdf-root R --folder civilian_folder --tab-x 823
  python3 -I tools/tdf_tech_skeleton.py check

generate: common/technologies/tdf_<stem>_<n>.txt (новые ID), interface/tdf_<stem>_icons.gfx
(спрайты GFX_<id>_medium новых ID), второй блок folder и недостающие path в
технологиях, уже существующих в WOC, категории в technology_categories, папка в
technology_folders. gui: контейнер папки, контейнеры элементов и кнопка вкладки в
interface/countrytechtreeview.gui. Повторный запуск идемпотентен. check ничего не пишет.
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
IFACE_DIR = ROOT / "interface"
GENERATED_GLOB = "tdf_*.txt"
ALLOWED_KEYS = {"research_cost", "start_year", "folder", "path", "categories"}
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
    for key in ("dependencies", "xor"):
        if re.search(r"^\t\t%s\s*=\s*\{" % key, s, re.M):
            raise NotImplementedError("%s в блоке: перенос этих ключей ещё не реализован" % key)
    for key in re.findall(r"^\t\t(\w+)\s*=", s, re.M):
        if key not in ALLOWED_KEYS:
            tech["dropped"][key] += 1
    return tech


def folder_block(folder, pos):
    return ["\t\tfolder = {", "\t\t\tname = %s" % folder,
            "\t\t\tposition = { x = %s y = %s }" % pos, "\t\t}"]


def render(tech_id, t, folder):
    pos = dict(t["folders"])[folder]
    out = ["\t%s = {" % tech_id,
           "\t\tresearch_cost = %s" % t["research_cost"],
           "\t\tstart_year = %s" % t["start_year"], ""] + folder_block(folder, pos) + [""]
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
        if re.match(r"^\s*spritetype\s*=\s*\{", strip_comment(line), re.I):
            end = match_span(lines, i)
            raw = [x.rstrip() for x in lines[i:end + 1]]
            indent = min(len(x) - len(x.lstrip("\t")) for x in raw if x.strip())
            blk = "\n".join("\t" + x[indent:] for x in raw)
            m = re.search(r"\bname\s*=\s*\"([^\"]+)\"", blk)
            if m:
                out[m.group(1)] = blk
    return out


# ---------- generate ----------

def generate(args):
    tdf_root = Path(args.tdf_root)
    text = read(tdf_root / "common" / "technologies" / args.source)
    consts = constants(text)
    tdf = {tid: parse_tech(blk, consts) for tid, (a, b, blk) in find_blocks(text).items()}
    stem = Path(args.source).stem
    prefix = "tdf_%s_" % stem
    existing = woc_blocks(include_generated=False)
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
                  "# Structure only: id, cost, year, position, path, categories. No modifiers.",
                  "# Positions as in TDF (relative to the root's gridbox), folder %s." % args.folder,
                  "# Generated by tools/tdf_tech_skeleton.py. Do not edit by hand: regenerate.",
                  "", "technologies = {", ""]
        lines = header + [ln for body in chunk for ln in body]
        lines[-1:] = ["}", ""] if lines[-1] == "" else [lines[-1], "}", ""]
        (TECH_DIR / ("%s%d.txt" % (prefix, n))).write_text("\n".join(lines), encoding="ascii", newline="")
    # существующие технологии WOC: второй блок folder и недостающие path
    for tid in overlap:
        f, blk = existing[tid]
        have_folders = {name for name, _ in parse_folders(blk, {})}
        have = set(woc_leads(blk))
        report["dangling"] += [(tid, tg) for tg, c in tdf[tid]["paths"] if tg not in known]
        add = [(tg, c) for tg, c in tdf[tid]["paths"] if tg not in have and tg in known]
        ins = ""
        if args.folder not in have_folders:
            ins += "\n".join(folder_block(args.folder, tdf[tid]["folders"][0][1])) + "\n"
            report["folders_added"].append(tid)
        ins += "".join("\t\tpath = {\n\t\t\tleads_to_tech = %s\n\t\t\tresearch_cost_coeff = %s\n\t\t}\n" % (tg, c) for tg, c in add)
        if not ins:
            continue
        ftext = read(f)
        header = re.search(r"^\t%s\s*=\s*\{[^\n]*\n" % re.escape(tid), ftext, re.M)
        f.write_text(ftext[:header.end()] + ins + ftext[header.end():], encoding="utf-8", newline="")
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
        if sp in src_sprites:
            blocks.append(src_sprites[sp])
        else:
            missing_sprites.append(sp)
    if blocks:
        icons_path.write_text("spriteTypes = {\n" + "\n".join(blocks) + "\n}\n", encoding="utf-8", newline="")
    print("новых технологий: %d, файлов: %d, уже есть в WOC: %d" % (len(new), len(chunks), len(overlap)))
    print("второй блок folder добавлен: %d, path добавлено: %d" % (len(report["folders_added"]), len(report["links_added"])))
    print("висячие ссылки (отброшены):", report["dangling"])
    print("новых категорий:", len(used))
    print("спрайтов перенесено: %d, нет в TDF: %s" % (len(blocks), missing_sprites))
    print("отброшенные ключи:", dict(report["dropped_keys"].most_common()))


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
    if not boxes:
        print("GUI: все грид-боксы %s уже есть" % args.folder)
        return
    xs = [int(re.search(r"position\s*=\s*\{\s*x\s*=\s*(-?\d+)", "\n".join(b)).group(1)) for b in boxes]
    out = []
    for blk, x in zip(boxes, xs):
        pos = "position = { x=%d y=%d }" % (args.grid_x + x - min(xs), args.grid_y)
        out += [re.sub(r"position\s*=\s*\{[^}]*\}(\s*#.*)?", pos, ln, count=1) if re.search(r"position\s*=", ln) and "slotsize" not in ln else ln for ln in blk]
    dst[d_span[1]:d_span[1]] = out
    GUI_FILE.write_text("\n".join(dst), encoding="utf-8", newline="")
    print("GUI: в %s добавлено грид-боксов: %d" % (args.folder, len(boxes)))


def port_gui(args):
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
    # позиция кнопки вкладки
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
    GUI_FILE.write_text("\n".join(dst), encoding="utf-8", newline="")
    print("GUI: перенесено блоков %d (контейнер %d строк), вкладка x=%d" % (len(parts), len(parts["container"]), args.tab_x))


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
    members, paths, generated = {}, {}, set()
    for f in sorted(TECH_DIR.glob("*.txt")):
        text = read(f)
        consts = constants(text)
        for tid, (a, b, blk) in find_blocks(text).items():
            paths[tid] = woc_leads(blk)
            for name, pos in parse_folders(blk, consts):
                members.setdefault(name, {})[tid] = pos
            if f.name.startswith("tdf_"):
                t = parse_tech(blk, consts)
                generated.add(tid)
                if t["dropped"]:
                    errors.append("%s: лишние ключи %s" % (tid, sorted(t["dropped"])))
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
    # папки с перенесёнными технологиями: контейнер, грид-боксы корней, элементы, вкладка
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
    # текстуры иконок: отсутствующие в gfx/, но используемые прежними спрайтами WOC, считаются
    # ванильными файлами игры (в репозитории их нет); остальные отсутствующие это ошибка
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
        notes.append("иконки: текстур %d, нет в gfx/ репозитория: %d, ещё %d ванильных (их уже использует WOC); отображение не проверено в игре"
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
    u = sub.add_parser("gui")
    u.add_argument("--tdf-root", required=True)
    u.add_argument("--folder", required=True)
    u.add_argument("--tab-x", type=int, default=0, help="x кнопки вкладки в folder_tabs (без --merge)")
    u.add_argument("--merge", action="store_true", help="вкладка уже есть в WOC: только добавить недостающие грид-боксы")
    u.add_argument("--grid-x", type=int, default=0, help="с --merge: x первого добавляемого грид-бокса")
    u.add_argument("--grid-y", type=int, default=0, help="с --merge: y добавляемых грид-боксов")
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
