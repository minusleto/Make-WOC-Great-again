#!/usr/bin/env python3
"""Карта базы WOC: что где лежит, что вычищено, что осталось от 1936.

Только чтение, стандартная библиотека. Из корня репозитория:

    python3 -I tools/base_map.py            # Markdown в stdout
    python3 -I tools/base_map.py --write    # записать docs/base-map.md
    python3 -I tools/base_map.py --check    # код 1, если docs/base-map.md устарел

Номера строк не сохраняются: карта пересобирается за секунды, вывод всегда точен.
Это статический разбор текста, а не проверка в игре.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

TOKEN_BYTES = 3.5  # грубая оценка: байтов на токен для скриптов и yml
DEFAULT_START_YEAR = 1988
OUT_REL = "docs/base-map.md"
BOM = b"\xef\xbb\xbf"

# Не часть мода: служебные каталоги и файлы репозитория (карту они не меняют).
NON_MOD = frozenset((
    ".git", ".github", ".vscode", ".idea", "docs", "tools", "skills",
    "README.md", "AGENTS.md", "CLAUDE.md", "LICENSE", ".gitignore", ".gitattributes",
))
# Стандартные каталоги верхнего уровня мода: отсутствие в репозитории стоит знать.
STANDARD_TOP = ("common", "events", "gfx", "history", "interface", "localisation", "map", "music", "portraits", "sound")
TOP_ORDER = ("common", "history", "interface", "localisation", "portraits", "map", "gfx", "sound", "events", "music")
GROUPED_TOPS = ("common", "history", "localisation")  # для них строка таблицы — второй уровень
TEXT_EXT = (".txt", ".yml", ".gfx", ".gui", ".lua", ".mod", ".csv", ".asset", ".info", ".md", ".sfx", ".json")

PURPOSE = {
    "common/units": "подразделения, техника (equipment), имена дивизий и кораблей",
    "common/ai_strategy_plans": "планы ИИ",
    "common/ai_strategy": "стратегии ИИ",
    "common/peace_conference": "мирная конференция: веса ИИ и стоимости",
    "common/doctrines": "доктрины",
    "common/factions": "фракции: цели, правила, шаблоны",
    "common/ai_equipment": "приоритеты техники для ИИ",
    "common/countries": "цвета, косметика и графическая культура стран",
    "common/autonomous_states": "степени автономии",
    "common/special_projects": "особые проекты",
    "common/ai_templates": "шаблоны дивизий ИИ",
    "common/unit_leader": "черты и навыки командиров",
    "common/technologies": "технологии",
    "common/military_industrial_organization": "военно-промышленные организации (MIO)",
    "common/raids": "рейды",
    "common/scripted_triggers": "скриптовые триггеры",
    "common/operations": "операции разведки",
    "common/ideas": "идеи и национальные духи",
    "common/portraits": "наборы портретов",
    "common/defines": "константы игры (defines), в том числе даты старта",
    "common/country_leader": "черты лидеров стран",
    "common/national_focus": "деревья фокусов",
    "common/buildings": "здания",
    "common/bookmarks": "закладки: даты старта и список стран",
    "common/ideologies": "идеологии",
    "common/country_tags": "список тегов стран",
    "common/dynamic_modifiers": "динамические модификаторы",
    "common/names": "имена для генерации лидеров и командиров",
    "common/intelligence_agencies": "разведслужбы",
    "common/occupation_laws": "законы оккупации",
    "common/continuous_focus": "постоянные фокусы",
    "common/scientist_traits": "черты учёных",
    "common/technology_tags": "теги технологий",
    "common/unit_medals": "медали",
    "common/collections": "динамические коллекции",
    "common/resistance_activity": "активность сопротивления",
    "common/resistance_compliance_modifiers": "сопротивление и покорность: модификаторы",
    "common/ai_faction_theaters": "театры фракций для ИИ",
    "history/states": "штаты: владелец, ядра, здания, ресурсы",
    "history/countries": "страны: политика, технологии, лидеры, исследования",
    "history/units": "расстановка войск (OOB)",
    "interface": "GUI и спрайты (.gui, .gfx)",
    "portraits": "определения портретов",
    "descriptor.mod": "описание мода и replace_path",
}


class Repo:
    """Файлы мода (без служебных каталогов репозитория) с ленивым чтением и кэшем."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.files: Dict[str, int] = {}
        for name in sorted(os.listdir(root)):
            if name in NON_MOD:
                continue
            path = root / name
            if path.is_file():
                self.files[name] = path.stat().st_size
            elif path.is_dir():
                for dirpath, dirnames, filenames in os.walk(path):
                    dirnames.sort()
                    for filename in sorted(filenames):
                        full = Path(dirpath) / filename
                        self.files[full.relative_to(root).as_posix()] = full.stat().st_size
        self._raw: Dict[str, bytes] = {}

    def raw(self, rel: str) -> bytes:
        if rel not in self._raw:
            self._raw[rel] = (self.root / rel).read_bytes()
        return self._raw[rel]

    def text(self, rel: str) -> str:
        return self.raw(rel).decode("utf-8-sig", errors="replace")

    def under(self, prefix: str, suffixes: Tuple[str, ...] = ()) -> List[str]:
        pre = prefix.rstrip("/") + "/"
        return [r for r in self.files if r.startswith(pre) and (not suffixes or r.endswith(suffixes))]


def fmt_tokens(n_bytes: int) -> str:
    tokens = int(n_bytes / TOKEN_BYTES)
    if tokens >= 1_000_000:
        return f"{tokens / 1_000_000:.1f}M"
    if tokens >= 1000:
        return f"{tokens // 1000}k"
    return str(tokens)


def fmt_size(n_bytes: int) -> str:
    if n_bytes >= 1024 * 1024:
        return f"{n_bytes / 1048576:.1f} МБ"
    return f"{max(1, round(n_bytes / 1024))} КБ" if n_bytes else "0"


def row_key(rel: str) -> str:
    parts = rel.split("/")
    if len(parts) >= 3 and parts[0] in GROUPED_TOPS:
        return f"{parts[0]}/{parts[1]}"
    return parts[0]


def table(headers: Sequence[str], rows: Iterable[Sequence[str]]) -> List[str]:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out.extend("| " + " | ".join(row) + " |" for row in rows)
    return out


def first(pattern: str, text: str, default: str = "-") -> str:
    match = re.search(pattern, text, re.M)
    return match.group(1) if match else default


def code(value: str) -> str:
    return f"`{value}`"


# ---------------------------------------------------------------- разделы


def layout_section(repo: Repo) -> List[str]:
    agg: Dict[str, List[int]] = defaultdict(lambda: [0, 0, 0])  # файлов, байт, пустых
    direct: Dict[str, List[str]] = defaultdict(list)  # файлы прямо в common/, history/, localisation/
    for rel, size in repo.files.items():
        key = row_key(rel)
        agg[key][0] += 1
        agg[key][1] += size
        agg[key][2] += 1 if size == 0 else 0
        parts = rel.split("/")
        if len(parts) == 2 and parts[0] in GROUPED_TOPS:
            direct[parts[0]].append(parts[1])

    def order(key: str) -> Tuple[int, int, str]:
        top = key.split("/")[0]
        return (TOP_ORDER.index(top) if top in TOP_ORDER else len(TOP_ORDER), -agg[key][1], key)

    rows: List[Sequence[str]] = []
    small: List[str] = []
    for key in sorted(agg, key=order):
        files, size, empty = agg[key]
        if key.startswith("common/") and files <= 2:
            small.append(key.split("/", 1)[1])
            continue
        purpose = PURPOSE.get(key, "")
        if not purpose and key in direct:
            purpose = "файлы прямо в папке: " + ", ".join(sorted(direct[key]))
        if not purpose and key.startswith("localisation/"):
            purpose = "локализация, язык " + key.split("/", 1)[1]
        rows.append((code(key), str(files), str(empty) if empty else "", fmt_size(size), fmt_tokens(size), purpose))
    out = ["## Что где лежит", ""]
    out += table(("Путь", "Файлов", "Из них пустых", "Размер", "≈ токенов", "Назначение"), rows)
    if small:
        out += ["", "Мелкие папки `common/` (до 2 файлов): " + ", ".join(sorted(small)) + "."]
    return out


def replace_path_section(repo: Repo) -> List[str]:
    out = [
        "## Что вычищено и чего нет",
        "",
        "Папки из `replace_path` в `descriptor.mod` перекрывают ванильные: если в базе в них нет файлов, "
        "ванильного содержимого нет совсем, и своё нужно написать.",
        "",
    ]
    if "descriptor.mod" not in repo.files:
        return out + ["`descriptor.mod` не найден."]
    declared = [p.rstrip("/") for p in re.findall(r'^\s*replace_path\s*=\s*"([^"]+)"', repo.text("descriptor.mod"), re.M)]
    seen = Counter(declared)
    rows = []
    for path in sorted(seen):
        members = [rel for rel in repo.files if rel == path or rel.startswith(path + "/")]
        count = len(members)
        empty = sum(1 for rel in members if repo.files[rel] == 0)
        top = path.split("/")[0]
        notes = []
        if count == 0 and not any(rel.startswith(top + "/") for rel in repo.files):
            notes.append(f"каталога {code(top)} нет в репозитории")
        elif count == 0 and any(rel.startswith(path + "s/") for rel in repo.files):
            notes.append(f"возможно опечатка: в базе есть {code(path + 's')}")
        if count and empty == count:
            notes.append("все файлы пустые (0 байт)")
        elif empty:
            notes.append(f"из них пустых {empty}")
        if seen[path] > 1:
            notes.append(f"указан {seen[path]} раза")
        parent = next((q for q in sorted(seen) if q != path and path.startswith(q + "/")), None)
        if parent:
            notes.append(f"внутри {code(parent)}")
        group = 0 if count == 0 else 1 if empty == count else 2
        rows.append((group, path, "нет файлов" if count == 0 else str(count), "; ".join(notes)))
    rows.sort(key=lambda r: (r[0], r[1]))
    out += table(("Путь", "Файлов в базе", "Замечание"), [(code(r[1]), r[2], r[3]) for r in rows])
    missing = [name for name in STANDARD_TOP if not any(rel.startswith(name + "/") for rel in repo.files)]
    out += ["", "Нет в репозитории (каталоги верхнего уровня): " + (", ".join(missing) if missing else "все на месте") + "."]
    empties = Counter(row_key(rel) for rel, size in repo.files.items() if size == 0)
    if empties:
        worst = ", ".join(f"{k} {v}" for k, v in sorted(empties.items(), key=lambda kv: (-kv[1], kv[0]))[:8])
        out += ["", f"Файлов-заглушек (0 байт) во всей базе: {sum(empties.values())}; больше всего: {worst}."]
    return out


def define_dates(repo: Repo) -> List[Tuple[str, str]]:
    found: List[Tuple[str, str]] = []
    for rel in repo.under("common/defines", (".lua",)):
        for name, value in re.findall(r'^\s*([A-Z0-9_]*DATE[A-Z0-9_]*)\s*=\s*"(\d{4}\.\d+\.\d+(?:\.\d+)?)"', repo.text(rel), re.M):
            found.append((name, value))
    return found


def start_year(repo: Repo) -> int:
    for name, value in define_dates(repo):
        if name == "START_DATE":
            return int(value.split(".")[0])
    return DEFAULT_START_YEAR


def bookmarks(repo: Repo) -> List[Dict[str, str]]:
    result = []
    for rel in repo.under("common/bookmarks", (".txt",)):
        text = repo.text(rel)
        result.append({
            "file": rel.rsplit("/", 1)[1],
            "name": first(r'^\s*name\s*=\s*"([^"]+)"', text),
            "date": first(r"^\s*date\s*=\s*(\S+)", text),
            "default": first(r'^\s*default_country\s*=\s*"?(\w+)"?', text),
            "picture": first(r'^\s*picture\s*=\s*"([^"]+)"', text),
            "countries": str(len(re.findall(r'^\s*"([A-Z0-9]{3})"\s*=\s*\{', text, re.M))),
        })
    return result


def start_section(repo: Repo) -> List[str]:
    year = start_year(repo)
    out = ["## Старт и закладки", ""]
    dates = define_dates(repo)
    if dates:
        parts = []
        for name, value in dates:
            old = int(value.split(".")[0]) < year and name != "START_DATE"
            parts.append(f"{code(name)} = {value}" + (" (старше старта)" if old else ""))
        out += ["Даты в `common/defines`: " + "; ".join(parts) + ".", ""]
    else:
        out += ["Дат в `common/defines` не найдено.", ""]
    marks = bookmarks(repo)
    if marks:
        out += table(
            ("Файл", "name", "date", "default_country", "picture", "Стран в списке"),
            [(code(m["file"]), code(m["name"]), m["date"], m["default"], code(m["picture"]), m["countries"]) for m in marks],
        )
    else:
        out += ["Закладок нет."]
    return out


DATE_1930_40 = re.compile(r"(?<![\d.])19[34]\d\.\d{1,2}\.\d{1,2}(?:\.\d{1,2})?(?!\d)")
OOB_LIVE = re.compile(r"^\s*set_(?:naval_|air_)?oob\b", re.M)
OOB_OFF = re.compile(r"^\s*#\s*set_(?:naval_|air_)?#?oob\b", re.M)


def buckets(values: Sequence[int], year: int) -> str:
    ww2 = sum(1 for v in values if v <= 1946)
    cold = sum(1 for v in values if 1947 <= v < year)
    late = sum(1 for v in values if v >= year)
    return f"всего {len(values)}: до 1946 — {ww2}; 1947–{year - 1} — {cold}; с {year} — {late}"


def traces_section(repo: Repo) -> List[str]:
    year = start_year(repo)
    out = [
        "## Следы 1936",
        "",
        "Счётчики того, что осталось от ванильного старта. Цель после переработки под 1988 — нули там, где это "
        "ошибка; пересобирайте карту после правок.",
        "",
    ]
    by_folder: Counter = Counter()
    for rel in repo.files:
        if rel.endswith((".txt", ".lua")) and rel.split("/")[0] in ("common", "history", "events"):
            lines = sum(1 for line in repo.text(rel).splitlines() if DATE_1930_40.search(line.split("#", 1)[0]))
            if lines:
                by_folder[row_key(rel)] += lines
    top = ", ".join(f"{k} {v}" for k, v in sorted(by_folder.items(), key=lambda kv: (-kv[1], kv[0]))[:8])
    out.append(f"- Строк с датами 1930–1949 в скриптах: {sum(by_folder.values())}" + (f" (больше всего: {top})." if top else "."))

    tech = [int(v) for rel in repo.under("common/technologies", (".txt",)) for v in re.findall(r"^\s*start_year\s*=\s*(\d{4})", repo.text(rel), re.M)]
    out.append(f"- Технологии, `start_year`: {buckets(tech, year)}.")
    equip = [int(v) for rel in repo.under("common/units/equipment", (".txt",)) for v in re.findall(r"^\s*year\s*=\s*(\d{4})", repo.text(rel), re.M)]
    out.append(f"- Техника, записи `year`: {buckets(equip, year)}.")

    live = off = 0
    for rel in repo.under("history/countries", (".txt",)):
        text = repo.text(rel)
        live += len(OOB_LIVE.findall(text))
        off += len(OOB_OFF.findall(text))
    out.append(f"- OOB в `history/countries`: активных `set_*oob` — {live}, закомментированных — {off}.")

    marks = bookmarks(repo)
    vanilla = [m for m in marks if m["name"] in ("GATHERING_STORM_NAME", "BLITZKRIEG_NAME") or re.search(r"select_date_19(36|39)", m["picture"])]
    out.append(f"- Закладки с ванильными ключами или картинками 1936/1939: {len(vanilla)} из {len(marks)}.")
    return out


def countries_section(repo: Repo) -> List[str]:
    hist = repo.under("history/countries", (".txt",))
    tags: List[str] = []
    for rel in hist:
        match = re.match(r"([A-Za-z0-9]{3})(?=[\s\-.])", rel.rsplit("/", 1)[1])
        if match:
            tags.append(match.group(1))
    dup = sorted(t for t, c in Counter(tags).items() if c > 1)
    listed: List[str] = []
    for rel in repo.under("common/country_tags", (".txt",)):
        listed += re.findall(r"^\s*([A-Za-z0-9]{3})\s*=", repo.text(rel), re.M)
    no_hist = sorted(set(listed) - set(tags))
    no_tag = sorted(set(tags) - set(listed))

    owners: Counter = Counter()
    ids: Counter = Counter()
    states = repo.under("history/states", (".txt",))
    for rel in states:
        name = rel.rsplit("/", 1)[1]
        owner = re.search(r"^\s*owner\s*=\s*([A-Za-z0-9]{3})", repo.text(rel), re.M)
        if owner:
            owners[owner.group(1)] += 1
        number = re.match(r"(\d+)", name)
        if number:
            ids[number.group(1)] += 1
    dup_states = sorted((i for i, c in ids.items() if c > 1), key=int)
    top_owners = ", ".join(f"{t} {n}" for t, n in sorted(owners.items(), key=lambda kv: (-kv[1], kv[0]))[:8])

    def listing(values: Sequence[str]) -> str:
        return ", ".join(values) if values else "нет"

    out = ["## Страны и штаты", ""]
    out.append(f"- Файлов истории стран: {len(hist)}; тегов в `common/country_tags`: {len(listed)}.")
    out.append(f"- Дубли тегов в `history/countries`: {listing(dup)}.")
    out.append(f"- Теги в списке без файла истории: {listing(no_hist)}; файлы истории без тега в списке: {listing(no_tag)}.")
    out.append(f"- Штатов: {len(states)}; тегов-владельцев: {len(owners)}; крупнейшие: {top_owners or 'нет'}.")
    out.append(f"- Дубли номеров штатов: {listing(dup_states)}.")
    return out


def first_code_line(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            return stripped
    return ""


def encoding_section(repo: Repo) -> List[str]:
    text_files = [r for r in repo.files if r.endswith(TEXT_EXT)]
    crlf = [r for r in text_files if b"\r\n" in repo.raw(r)]
    yml = [r for r in text_files if r.endswith(".yml")]
    yml_bom = [r for r in yml if repo.raw(r).startswith(BOM)]
    txt = [r for r in text_files if r.endswith(".txt")]
    txt_bom = [r for r in txt if repo.raw(r).startswith(BOM)]
    bad_header = [r for r in yml if r.startswith("localisation/") and not re.match(r"l_[a-z_]+:", first_code_line(repo.text(r)))]
    out = ["## Формат файлов", ""]
    out.append(f"- Окончания строк: CRLF в {len(crlf)} из {len(text_files)} текстовых файлов, остальные LF. Правя файл, сохраняйте его окончания.")
    out.append(f"- UTF-8 BOM: у yml {len(yml_bom)} из {len(yml)} (HOI4 требует его у всех yml), у txt {len(txt_bom)} из {len(txt)}.")
    out.append("- yml в `localisation/` без заголовка `l_<язык>:` первой строкой: " + (", ".join(bad_header) if bad_header else "нет") + ".")
    return out


def localisation_section(repo: Repo) -> List[str]:
    files = repo.under("localisation", (".yml",))
    rows = []
    for rel in files:
        keys = len(re.findall(r'^[ \t]+[^\s:#]+:\d*[ \t]+"', repo.text(rel), re.M))
        rows.append((rel, keys, repo.files[rel]))
    rows.sort(key=lambda r: (-r[2], r[0]))
    languages = sorted({r.split("/")[1] for r in files if r.count("/") >= 2})
    out = ["## Локализация", ""]
    out.append(f"Языки: {', '.join(languages) if languages else 'нет'}. Файлов: {len(rows)}, ключей: {sum(r[1] for r in rows)}.")
    out.append("")
    shown = rows[:20]
    out += table(("Файл", "Ключей", "Размер"), [(code(r[0].split("/", 1)[1]), str(r[1]), fmt_size(r[2])) for r in shown])
    if len(rows) > len(shown):
        out += ["", f"Ещё файлов: {len(rows) - len(shown)}."]
    return out


def build_report(root: Path) -> str:
    repo = Repo(root)
    total = sum(repo.files.values())
    out = [
        "# Карта базы WOC",
        "",
        "Сгенерировано `tools/base_map.py`, руками не править: `python3 -I tools/base_map.py --write`. "
        "Это статический разбор текста, а не проверка в игре. Номера строк не хранятся: ищите по ID через `grep -rn`.",
        "",
        f"В базе (без служебных файлов репозитория): {len(repo.files)} файлов, {fmt_size(total)}, "
        f"≈ {fmt_tokens(total)} токенов (байты / {TOKEN_BYTES}, грубо). Целиком читать нельзя: открывайте нужную папку.",
        "",
    ]
    for section in (layout_section, replace_path_section, start_section, traces_section, countries_section, encoding_section, localisation_section):
        out += section(repo) + [""]
    return "\n".join(out).rstrip("\n") + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Карта базы WOC (только чтение).")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="корень репозитория")
    parser.add_argument("--write", action="store_true", help=f"записать {OUT_REL}")
    parser.add_argument("--check", action="store_true", help=f"код 1, если {OUT_REL} устарел")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    report = build_report(root)
    target = root / OUT_REL
    if args.check:
        current = target.read_text(encoding="utf-8") if target.is_file() else None
        if current != report:
            print(f"{OUT_REL} устарел: python3 -I tools/base_map.py --write", file=sys.stderr)
            return 1
        print(f"{OUT_REL} актуален")
        return 0
    if args.write:
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(report)
        print(f"записано {OUT_REL}")
        return 0
    sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
