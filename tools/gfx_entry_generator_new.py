#!/usr/bin/env python3
"""
WOC GFX entry generator.

Run from anywhere:
    python3 tools/gfx_entry_generator_new.py
    python3 tools/gfx_entry_generator_new.py technologies --dry-run
    python3 tools/gfx_entry_generator_new.py --all

Only generator-owned marker regions are rewritten. Existing hand-authored and
vanilla sprite definitions are never reconciled against the local gfx/ folder:
WOC intentionally relies on vanilla assets that are not copied into the repo.
"""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

###########################
###
### HOI 4 GFX file generator by AngriestBird, originally for Millennium Dawn Mod
###
### Copyright (c) 2023 Ken McCormick (AngriestBird)
### Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
### The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
### THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
###
###########################

IMAGE_EXTENSIONS = {".dds", ".png", ".tga"}
WOC_MOD_NAME = "Wind of Change"

# These are source folders and destination files that exist in the WOC tree.
# Special assets with non-sprite definitions are deliberately excluded below.
@dataclass(frozen=True)
class Generator:
    key: str
    title: str
    source: str
    target: str
    skipped_stems: frozenset[str] = frozenset()


GENERATORS = (
    Generator(
        "technologies",
        "Technology icons",
        "gfx/interface/technologies",
        "interface/Technologies.gfx",
    ),
    Generator(
        "decisionview",
        "Decision-view UI",
        "gfx/interface/decisionview",
        "interface/countrydecisionview.gfx",
    ),
    Generator(
        "autonomy",
        "Autonomy icons",
        "gfx/interface/autonomy",
        "interface/countrypoliticsview.gfx",
    ),
    Generator(
        "ideologies",
        "Ideology icons",
        "gfx/interface/ideologies",
        "interface/countrypoliticsview.gfx",
    ),
    Generator(
        "stateview",
        "State-view UI",
        "gfx/interface/stateview",
        "interface/countrystateview.gfx",
    ),
    Generator(
        "toolbar",
        "Top-bar toolbar",
        "gfx/interface/topbar/toolbar",
        "interface/topbar.gfx",
        frozenset({"button_depressed", "button_pressed"}),
    ),
    Generator(
        "texticons",
        "Text icons",
        "gfx/texticons",
        "interface/texticons.gfx",
    ),
)

TITLEBAR_REL = "gfx/interface/focusview/titlebar"
TITLEBAR_FILE_RE = re.compile(
    r"^focus_(unavailable|can_start|completed)_joint_(?P<suffix>.+)_bg\.dds$",
    re.IGNORECASE,
)
SPRITETYPE_RE = re.compile(r"\b[sS]priteType\s*=\s*\{")
NAME_RE = re.compile(r'\bname\s*=\s*"([^"]+)"', re.IGNORECASE)
TEXTUREFILE_RE = re.compile(
    r'\btexture[fF]ile\d?\s*=\s*"([^"]+)"', re.IGNORECASE
)
GFX_NAME_RE = re.compile(r'\bname\s*=\s*"(GFX_[^"]+)"', re.IGNORECASE)

GFX_BEGIN = "# === BEGIN GENERATED WOC JOINT TITLE BARS ==="
GFX_END = "# === END GENERATED WOC JOINT TITLE BARS ==="
STYLE_BEGIN = "# === BEGIN GENERATED WOC JOINT TITLE BAR STYLES ==="
STYLE_END = "# === END GENERATED WOC JOINT TITLE BAR STYLES ==="


class bcolors:
    OK = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[31;1m"
    RESET = "\033[0m"
    INFO = "\033[33;25m"


def find_mod_root(script_path: Path | None = None) -> Path:
    """Find the WOC root by its descriptor, not by the current working directory."""
    script_path = (script_path or Path(__file__)).resolve()
    for candidate in (script_path.parent, *script_path.parents):
        descriptor = candidate / "descriptor.mod"
        if not descriptor.is_file():
            continue
        try:
            descriptor_text = descriptor.read_text(encoding="utf-8-sig")
        except OSError:
            continue
        if re.search(
            rf'(?mi)^\s*name\s*=\s*"{re.escape(WOC_MOD_NAME)}"\s*$',
            descriptor_text,
        ):
            required = (candidate / "gfx", candidate / "interface")
            if all(path.is_dir() for path in required):
                return candidate
            raise FileNotFoundError(
                f"{descriptor} identifies WOC, but gfx/ or interface/ is missing."
            )
    raise FileNotFoundError(
        "Could not locate the WOC mod root. Expected descriptor.mod with "
        f'name="{WOC_MOD_NAME}" and gfx/ plus interface/ directories.'
    )


def scan_images(scan_dir: Path) -> list[Path]:
    """Recursively find supported images in deterministic path order."""
    files = [
        path
        for path in scan_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    ]
    return sorted(files, key=lambda path: path.as_posix().casefold())


def normalize_texture_path(path: str) -> str:
    """Normalize HOI4 texture paths for case-insensitive comparison."""
    return re.sub(r"/+", "/", path.replace("\\", "/")).casefold()


def read_text_preserving_newlines(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


def newline_of(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def write_text_preserving_newlines(path: Path, text: str, newline: str) -> None:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if newline == "\r\n":
        normalized = normalized.replace("\n", "\r\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(normalized)


def match_brace(text: str, open_idx: int) -> int:
    """Find a closing brace while ignoring quoted strings and # comments."""
    depth = 0
    in_string = False
    in_comment = False
    escaped = False

    for index in range(open_idx, len(text)):
        char = text[index]
        if in_comment:
            if char == "\n":
                in_comment = False
            continue
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == "#":
            in_comment = True
        elif char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
    raise ValueError(f"Unmatched opening brace at offset {open_idx}")


def mask_comments(text: str) -> str:
    """Replace # comments with spaces while preserving offsets and newlines."""
    chars = list(text)
    in_string = False
    escaped = False
    in_comment = False

    for index, char in enumerate(text):
        if in_comment:
            if char == "\n":
                in_comment = False
            else:
                chars[index] = " "
            continue
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "#":
            chars[index] = " "
            in_comment = True
    return "".join(chars)


def parse_sprite_blocks(text: str):
    """Yield (sprite_name, texture_path) for ordinary spriteType blocks."""
    searchable = mask_comments(text)
    for match in SPRITETYPE_RE.finditer(searchable):
        start = match.start()
        open_idx = match.end() - 1
        try:
            end = match_brace(text, open_idx) + 1
        except ValueError:
            continue
        block = mask_comments(text[start:end])
        name_match = NAME_RE.search(block)
        texture_match = TEXTUREFILE_RE.search(block)
        if name_match:
            yield (
                name_match.group(1),
                texture_match.group(1) if texture_match else None,
            )


def strip_generated_region(text: str, begin: str, end: str) -> str:
    """Remove only a block bracketed by this generator's exact markers."""
    start = text.find(begin)
    if start == -1:
        return text
    start = text.rfind("\n", 0, start) + 1
    end_at = text.find(end, start)
    if end_at == -1:
        raise ValueError(f"Found '{begin}' without matching '{end}'.")
    end_at += len(end)
    if end_at < len(text) and text[end_at] == "\n":
        end_at += 1
    return text[:start] + text[end_at:]


def replace_generated_region(
    text: str, begin: str, end: str, body: str
) -> str:
    """Replace/append one owned block without changing content outside it."""
    block = f"{begin}\n{body.rstrip()}\n{end}\n" if body.strip() else ""
    if begin in text:
        start = text.rfind("\n", 0, text.find(begin)) + 1
        end_at = text.find(end, start)
        if end_at == -1:
            raise ValueError(f"Found '{begin}' without matching '{end}'.")
        end_at += len(end)
        if end_at < len(text) and text[end_at] == "\n":
            end_at += 1
        return text[:start] + block + text[end_at:]

    if not block:
        return text
    closing = text.rfind("}")
    if closing == -1:
        raise ValueError("Cannot append sprites: target has no closing brace.")
    prefix = text[:closing].rstrip("\n")
    suffix = text[closing:]
    return f"{prefix}\n\n{block}{suffix}"


def collect_existing_definitions(
    interface_dir: Path,
    target_file: Path,
    target_without_generated: str,
) -> tuple[set[str], set[str]]:
    """Index all interface .gfx definitions, excluding the target's owned block."""
    names: set[str] = set()
    texture_paths: set[str] = set()

    for gfx_path in sorted(interface_dir.rglob("*.gfx")):
        try:
            content = (
                target_without_generated
                if gfx_path.resolve() == target_file.resolve()
                else read_text_preserving_newlines(gfx_path)
            )
        except (OSError, UnicodeError) as error:
            print(
                f"{bcolors.WARNING}Warning: cannot read {gfx_path}: "
                f"{error}{bcolors.RESET}"
            )
            continue
        searchable = mask_comments(content)
        for name_match in GFX_NAME_RE.finditer(searchable):
            names.add(name_match.group(1).casefold())
        # Include sprite, progressbar, frame-animation and cornered-tile textures.
        # A local asset already wired by a specialised block must not be emitted
        # again as a plain spriteType.
        for texture_match in TEXTUREFILE_RE.finditer(searchable):
            texture_paths.add(normalize_texture_path(texture_match.group(1)))
    return names, texture_paths


def render_sprite(name: str, texture_path: str) -> str:
    return (
        "\tspriteType = {\n"
        f'\t\tname = "{name}"\n'
        f'\t\ttexturefile = "{texture_path}"\n'
        "\t}\n"
    )


def category_markers(key: str) -> tuple[str, str]:
    return (
        f"# === BEGIN GENERATED WOC GFX ENTRIES: {key} ===",
        f"# === END GENERATED WOC GFX ENTRIES: {key} ===",
    )


def generate_category(
    mod_root: Path, generator: Generator, dry_run: bool = False
) -> None:
    scan_dir = mod_root / generator.source
    target_file = mod_root / generator.target
    if not scan_dir.is_dir():
        print(
            f"{bcolors.WARNING}Skip {generator.title}: "
            f"directory not found ({scan_dir}).{bcolors.RESET}"
        )
        return
    if not target_file.is_file():
        print(
            f"{bcolors.FAIL}Cannot generate {generator.title}: "
            f"target file not found ({target_file}).{bcolors.RESET}"
        )
        return

    original = read_text_preserving_newlines(target_file)
    newline = newline_of(original)
    normalized = original.replace("\r\n", "\n").replace("\r", "\n")
    begin, end = category_markers(generator.key)
    outside_generated = strip_generated_region(normalized, begin, end)
    existing_names, existing_paths = collect_existing_definitions(
        mod_root / "interface", target_file, outside_generated
    )

    entries: dict[str, str] = {}
    duplicate_names: list[str] = []
    skipped_special: list[str] = []
    already_defined = 0

    for image_path in scan_images(scan_dir):
        if image_path.stem.casefold() in generator.skipped_stems:
            skipped_special.append(image_path.name)
            continue

        texture_path = image_path.relative_to(mod_root).as_posix()
        sprite_name = (
            image_path.stem
            if image_path.stem.startswith("GFX_")
            else f"GFX_{image_path.stem}"
        )
        folded_name = sprite_name.casefold()
        folded_path = normalize_texture_path(texture_path)

        if folded_path in existing_paths or folded_name in existing_names:
            already_defined += 1
            continue
        if folded_name in entries:
            duplicate_names.append(image_path.as_posix())
            continue

        entries[folded_name] = (sprite_name, texture_path)

    body = "".join(
        render_sprite(name, texture)
        for name, texture in sorted(
            entries.values(), key=lambda item: item[0].casefold()
        )
    )
    updated = replace_generated_region(normalized, begin, end, body)
    changed = updated != normalized

    print(
        f"{generator.title}: {len(entries)} new, "
        f"{already_defined} already defined, "
        f"{len(skipped_special)} special asset(s) left for manual handling."
    )
    if duplicate_names:
        print(
            f"{bcolors.WARNING}Duplicate sprite names skipped: "
            f"{len(duplicate_names)}.{bcolors.RESET}"
        )
    if skipped_special:
        print(
            f"{bcolors.INFO}Special assets skipped: "
            f"{', '.join(skipped_special)}{bcolors.RESET}"
        )
    if dry_run:
        print(f"{bcolors.INFO}Dry run: {target_file} was not changed.{bcolors.RESET}")
    elif changed:
        write_text_preserving_newlines(target_file, updated, newline)
        print(f"{bcolors.OK}Updated {generator.target}.{bcolors.RESET}")
    else:
        print(f"{bcolors.OK}{generator.target} is already up to date.{bcolors.RESET}")


def titlebar_texture(state: str, suffix: str) -> str:
    return f"{TITLEBAR_REL}/focus_{state}_joint_{suffix}_bg.dds"


def basic_titlebar_sprite(state: str, suffix: str) -> str:
    return (
        "\tspriteType = {\n"
        f'\t\tname = "GFX_focus_{state}_joint_{suffix}"\n'
        f'\t\ttexturefile = "{titlebar_texture(state, suffix)}"\n'
        "\t}\n"
    )


def current_titlebar_sprite(suffix: str) -> str:
    return (
        "\tSpriteType = {\n"
        f'\t\tname = "GFX_focus_current_joint_{suffix}"\n'
        f'\t\ttexturefile = "{titlebar_texture("can_start", suffix)}"\n'
        '\t\teffectFile = "gfx/FX/buttonstate_onlydisable.lua"\n'
        "\t\tanimation = {\n"
        f'\t\t\tanimationmaskfile = "{TITLEBAR_REL}/focus_ongoing_mask2.dds"\n'
        f'\t\t\tanimationtexturefile = "{TITLEBAR_REL}/focus_ongoing_texture.dds"\n'
        "\t\t\tanimationrotation = -90.0\n"
        "\t\t\tanimationlooping = yes\n"
        "\t\t\tanimationtime = 20.0\n"
        "\t\t\tanimationdelay = 0.2\n"
        '\t\t\tanimationblendmode = "add"\n'
        '\t\t\tanimationtype = "rotating"\n'
        "\t\t\tanimationrotationoffset = { x = 0.0 y = 0.0 }\n"
        "\t\t\tanimationtexturescale = { x = 1.0 y = 1.0 }\n"
        "\t\t}\n"
        "\t\tanimation = {\n"
        f'\t\t\tanimationmaskfile = "{TITLEBAR_REL}/focus_ongoing_mask4.dds"\n'
        f'\t\t\tanimationtexturefile = "{TITLEBAR_REL}/focus_ongoing_texture.dds"\n'
        "\t\t\tanimationrotation = 90.0\n"
        "\t\t\tanimationlooping = yes\n"
        "\t\t\tanimationtime = 15.0\n"
        "\t\t\tanimationdelay = 0.2\n"
        '\t\t\tanimationblendmode = "add"\n'
        '\t\t\tanimationtype = "rotating_ccw"\n'
        "\t\t\tanimationrotationoffset = { x = 0.0 y = 0.0 }\n"
        "\t\t\tanimationtexturescale = { x = 1.0 y = 1.0 }\n"
        "\t\t}\n"
        "\t\tlegacy_lazy_load = no\n"
        "\t}\n"
    )


def completed_titlebar_sprite(suffix: str) -> str:
    return (
        "\tSpriteType = {\n"
        f'\t\tname = "GFX_focus_completed_joint_{suffix}"\n'
        f'\t\ttexturefile = "{titlebar_texture("completed", suffix)}"\n'
        '\t\teffectFile = "gfx/FX/buttonstate_onlydisable.lua"\n'
        "\t\tanimation = {\n"
        f'\t\t\tanimationmaskfile = "{TITLEBAR_REL}/focus_completed_mask.dds"\n'
        f'\t\t\tanimationtexturefile = "{TITLEBAR_REL}/focus_completed_texture.dds"\n'
        "\t\t\tanimationrotation = 0.0\n"
        "\t\t\tanimationlooping = yes\n"
        "\t\t\tanimationtime = 26.0\n"
        "\t\t\tanimationdelay = 0.0\n"
        '\t\t\tanimationblendmode = "add"\n'
        '\t\t\tanimationtype = "scrolling"\n'
        "\t\t\tanimationrotationoffset = { x = 0.0 y = 0.0 }\n"
        "\t\t\tanimationtexturescale = { x = 1.0 y = 1.0 }\n"
        "\t\t}\n"
        "\t\tlegacy_lazy_load = no\n"
        "\t}\n"
    )


def render_titlebar_set(suffix: str, states: set[str]) -> str:
    parts = [f"\t### {suffix} ###\n"]
    if "unavailable" in states:
        parts.append(basic_titlebar_sprite("unavailable", suffix))
    if "can_start" in states:
        parts.append(basic_titlebar_sprite("can_start", suffix))
        parts.append("\n")
        parts.append(current_titlebar_sprite(suffix))
    if "completed" in states:
        parts.append("\n")
        parts.append(completed_titlebar_sprite(suffix))
    return "".join(parts)


def render_titlebar_style(suffix: str) -> str:
    return (
        "style = {\n"
        f"\tname = JOINT_{suffix}_focus_style\n\n"
        f"\tunavailable = GFX_focus_unavailable_joint_{suffix}\n"
        f"\tcompleted = GFX_focus_completed_joint_{suffix}\n"
        f"\tavailable = GFX_focus_can_start_joint_{suffix}\n"
        f"\tcurrent = GFX_focus_current_joint_{suffix}\n"
        "}\n"
    )


def generate_focus_titlebars(mod_root: Path, dry_run: bool = False) -> None:
    """Add joint titlebars without touching WOC's hand-authored sprite blocks."""
    source_dir = mod_root / TITLEBAR_REL
    gfx_file = mod_root / "interface" / "nationalfocusview.gfx"
    styles_file = mod_root / "common" / "national_focus" / "00_titlebar_styles.txt"

    for required in (source_dir, gfx_file, styles_file):
        if not required.exists():
            print(
                f"{bcolors.WARNING}Skip joint titlebars: "
                f"required path is missing ({required}).{bcolors.RESET}"
            )
            return

    source_sets: dict[str, set[str]] = {}
    for image_path in scan_images(source_dir):
        match = TITLEBAR_FILE_RE.match(image_path.name)
        if match:
            source_sets.setdefault(match.group("suffix"), set()).add(
                match.group(1).casefold()
            )

    gfx_original = read_text_preserving_newlines(gfx_file)
    gfx_newline = newline_of(gfx_original)
    gfx_text = gfx_original.replace("\r\n", "\n").replace("\r", "\n")
    gfx_outside = strip_generated_region(gfx_text, GFX_BEGIN, GFX_END)
    existing_sprite_names = {
        name.casefold() for name, _texture in parse_sprite_blocks(gfx_outside)
    }

    eligible = {}
    manually_owned = []
    incomplete = {}
    required_states = {"unavailable", "can_start", "completed"}
    for suffix, states in source_sets.items():
        expected_names = {
            f"GFX_focus_{state}_joint_{suffix}".casefold()
            for state in ("unavailable", "can_start", "current", "completed")
        }
        if expected_names & existing_sprite_names:
            manually_owned.append(suffix)
            continue

        missing_states = required_states - states
        if missing_states:
            incomplete[suffix] = missing_states
            continue
        eligible[suffix] = states

    gfx_body = "\n\n".join(
        render_titlebar_set(suffix, eligible[suffix]).rstrip("\n")
        for suffix in sorted(eligible, key=str.casefold)
    )
    gfx_updated = replace_generated_region(
        gfx_text, GFX_BEGIN, GFX_END, gfx_body
    )

    styles_original = read_text_preserving_newlines(styles_file)
    styles_newline = newline_of(styles_original)
    styles_text = styles_original.replace("\r\n", "\n").replace("\r", "\n")
    styles_outside = strip_generated_region(styles_text, STYLE_BEGIN, STYLE_END)
    manually_defined = set(
        re.findall(
            r"(?m)^\s*available\s*=\s*GFX_focus_can_start_joint_(\S+)\s*$",
            styles_outside,
        )
    )
    new_styles = [
        suffix
        for suffix in sorted(eligible, key=str.casefold)
        if suffix not in manually_defined
    ]
    style_body = "\n\n".join(
        render_titlebar_style(suffix).rstrip("\n") for suffix in new_styles
    )
    styles_updated = replace_generated_region(
        styles_text, STYLE_BEGIN, STYLE_END, style_body
    )

    changed = gfx_updated != gfx_text or styles_updated != styles_text
    print(
        f"Joint titlebars: {len(eligible)} generated set(s), "
        f"{len(new_styles)} generated style(s)."
    )
    if incomplete:
        incomplete_sets = [
            f"{suffix} (missing: {', '.join(sorted(states))})"
            for suffix, states in sorted(
                incomplete.items(), key=lambda item: item[0].casefold()
            )
        ]
        print(
            f"{bcolors.WARNING}Skipped incomplete titlebar sets: "
            f"{'; '.join(incomplete_sets)}{bcolors.RESET}"
        )
    if manually_owned:
        print(
            f"{bcolors.INFO}Left untouched (manual sprite definitions already exist): "
            f"{', '.join(sorted(manually_owned, key=str.casefold))}{bcolors.RESET}"
        )
    if not source_sets:
        print(
            f"{bcolors.INFO}No custom joint titlebar images found; "
            "the three WOC default titlebars are already defined manually."
            f"{bcolors.RESET}"
        )
    if dry_run:
        print(
            f"{bcolors.INFO}Dry run: {gfx_file} and {styles_file} were not changed."
            f"{bcolors.RESET}"
        )
    elif changed:
        write_text_preserving_newlines(gfx_file, gfx_updated, gfx_newline)
        write_text_preserving_newlines(styles_file, styles_updated, styles_newline)
        print(
            f"{bcolors.OK}Updated nationalfocusview.gfx and "
            f"00_titlebar_styles.txt.{bcolors.RESET}"
        )
    else:
        print(f"{bcolors.OK}Joint titlebar files are already up to date.{bcolors.RESET}")


def run_category(mod_root: Path, key: str, dry_run: bool) -> None:
    if key == "joint_titlebars":
        generate_focus_titlebars(mod_root, dry_run=dry_run)
        return
    for generator in GENERATORS:
        if generator.key == key:
            generate_category(mod_root, generator, dry_run=dry_run)
            return
    raise ValueError(f"Unknown generator category: {key}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate missing GFX sprite entries for the WOC mod."
    )
    parser.add_argument(
        "category",
        nargs="?",
        choices=[generator.key for generator in GENERATORS] + ["joint_titlebars"],
        help="Generate one category instead of showing the interactive menu.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Process all supported WOC categories and joint titlebars.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would change without writing any files.",
    )
    args = parser.parse_args()

    try:
        mod_root = find_mod_root()
    except FileNotFoundError as error:
        print(f"{bcolors.FAIL}{error}{bcolors.RESET}", file=sys.stderr)
        return 2

    categories = [generator.key for generator in GENERATORS] + ["joint_titlebars"]
    if args.all:
        selected = categories
    elif args.category:
        selected = [args.category]
    else:
        print("WOC GFX Entry Generator")
        for index, key in enumerate(categories, start=1):
            title = (
                next(g.title for g in GENERATORS if g.key == key)
                if key != "joint_titlebars"
                else "Joint focus titlebars"
            )
            print(f"{index}. {title} ({key})")
        try:
            choice = input("Select category (0 to exit): ").strip()
            if choice in ("", "0"):
                return 0
            index = int(choice) - 1
            if index < 0 or index >= len(categories):
                print("Invalid category number.")
                return 2
            selected = [categories[index]]
        except (ValueError, EOFError):
            print("Invalid input.")
            return 2

    print(f"WOC mod root: {mod_root}")
    for key in selected:
        run_category(mod_root, key, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
