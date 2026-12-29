#!/usr/bin/env python3
"""Draws the architecture map of a change: the modules it touches and their parts.

It comes from the file names and the imports, never from the agent, so the human can
compare it with the agent's note in the pull request. It informs and never blocks.

    python3 scripts/architecture_map.py --base origin/main --out architecture-map.svg

It draws parts, not files: a use case is its feature file, interface and use case; a need
is its interface and contract suite. A part is new, changed, removed or untouched. Each
use case the change touches has a map of its own. A module the change only reaches,
through a dependency, is drawn as a title.

This script works in any stack. The stack profile provides one command, "listImports" in
seams.json, that takes a project folder and prints its imports as JSON:

    {"files": ["src/a.ts"], "imports": [["src/a.ts", "src/b.ts"]]}

Python 3.9+, standard library only. It also prints the map in one line. If no code changed, it writes no
picture and prints nothing. publish_architecture_map.py puts the picture in the pull request.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys
import tempfile
import textwrap
from html import escape

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "gates"))
from conventions import Template, load_config  # noqa: E402

NEW, CHANGED, REMOVED, UNTOUCHED = "new", "changed", "removed", "untouched"
STATUSES = (NEW, CHANGED, REMOVED, UNTOUCHED)

# Which files make up each kind of part.
KINDS = {
    "inbound adapter": ["inboundAdapter"],
    "use case": ["useCase", "inbound", "feature"],
    "need": ["outbound", "contract"],
    "outbound adapter": ["outboundAdapter"],
}


# ---------------------------------------------------------------- what changed


def git(root, *args):
    # A Git hook sets GIT_DIR and others for its own repository; they would mislead a worktree.
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    command = ["git", "-C", str(root), *args]
    return subprocess.run(command, check=True, capture_output=True, text=True, env=env).stdout


def changed_files(root, base):
    """The project's files that differ from base, each with its status."""
    out = git(root, "diff", "--name-status", "--no-renames", "--relative", "-z", base, "HEAD", "--", ".")
    fields = out.split("\0")[:-1]
    return {
        path: {"A": NEW, "D": REMOVED}.get(status, CHANGED)
        for status, path in zip(fields[::2], fields[1::2])
    }


def list_imports(root, command, project):
    run = subprocess.run([*shlex.split(command), str(project)], cwd=root, stdout=subprocess.PIPE, text=True)
    if run.returncode != 0:
        sys.exit(f"architecture map: {command!r} failed")
    listed = json.loads(run.stdout)
    return set(listed["files"]), {tuple(pair) for pair in listed["imports"]}


def imports_at(root, command, commit):
    """The imports of a commit, read in a temporary worktree: uncommitted work is not in the map."""
    prefix = git(root, "rev-parse", "--show-prefix").strip()
    with tempfile.TemporaryDirectory() as folder:
        worktree = pathlib.Path(folder) / "project"
        git(root, "worktree", "add", "--quiet", "--detach", str(worktree), commit)
        try:
            return list_imports(root, command, worktree / prefix)
        finally:
            git(root, "worktree", "remove", "--force", str(worktree))


# ----------------------------------------------------------- from files to parts


class Parts:
    """Knows which part of which module a file belongs to."""

    def __init__(self, config):
        self.config = config
        self.templates = [
            (kind, Template(config["paths"][key], config["ext"])) for kind, keys in KINDS.items() for key in keys
        ]
        self.tests = [Template(config["paths"][k], config["ext"]) for k in ("inboundAdapterTest", "outboundAdapterTest")]
        self.before_module, _, self.after_module = config["moduleRoot"].partition("{module}")

    def module_of(self, path):
        if not path.startswith(self.before_module):
            return None
        module, slash, _ = path[len(self.before_module) :].partition("/")
        return module if slash and module not in self.config["notModules"] else None

    def part_of(self, path):
        """(module, kind, name), or None for a test, a support file or a file outside the modules."""
        if any(test.regex.match(path) for test in self.tests):
            return None
        for kind, template in self.templates:  # a template may point outside the module's folder
            match = template.regex.match(path)
            if match and match["module"] not in self.config["notModules"]:
                return (match["module"], kind, match["name"])
        module = self.module_of(path)
        if module is None:
            return None
        inside = path[len(self.before_module) + len(module) + len(self.after_module) + 1 :]
        ext = self.config["ext"]
        if inside.startswith("domain/") and inside.endswith(ext):
            name = inside[len("domain/") : -len(ext)]
            return None if re.search(r"[._](test|spec)$", name) else (module, "domain", name)
        if inside == "index" + ext:
            return (module, "index", "index")
        return None


def status_of(statuses):
    """One status for several files: they share it, or the whole is changed."""
    found = set(statuses)
    return found.pop() if len(found) == 1 else CHANGED


def build_map(config, changes, before, after):
    """Everything the picture shows, as plain data."""
    files_before, imports_before = before
    files_after, imports_after = after
    parts = Parts(config)

    files_of = {}
    for path in files_before | files_after | set(changes):
        part = parts.part_of(path)
        if part:
            files_of.setdefault(part, set()).add(path)
    status = {part: status_of(changes.get(f, UNTOUCHED) for f in files) for part, files in files_of.items()}

    def part_links(imports):
        links = set()
        for source, target in imports:
            a, b = parts.part_of(source), parts.part_of(target)
            if a and b and a != b:
                links.add((a, b))
        return links

    def module_links(links):
        return {(a, b[0]) for a, b in links if a[0] != b[0]}

    links_before, links_after = part_links(imports_before), part_links(imports_after)
    links = links_after | {link for link in links_before if REMOVED in (status[link[0]], status[link[1]])}
    dependencies = []
    pairs_before = {(a[0], b) for a, b in module_links(links_before)}
    pairs_after = {(a[0], b) for a, b in module_links(links_after)}
    for source, target in sorted(pairs_before | pairs_after):
        state = UNTOUCHED
        if (source, target) not in pairs_before:
            state = NEW
        elif (source, target) not in pairs_after:
            state = REMOVED
        through = module_links(links_after if state != REMOVED else links_before)
        users = sorted(a for a, b in through if a[0] == source and b == target)
        dependencies.append({"from": source, "to": target, "status": state, "through": users})

    touched = sorted({part[0] for part, state in status.items() if state != UNTOUCHED})
    dependencies = [d for d in dependencies if d["from"] in touched or d["to"] in touched]
    reached = sorted({m for d in dependencies for m in (d["from"], d["to"])} - set(touched))
    outside = {
        path: state
        for path, state in sorted(changes.items())
        if parts.module_of(path) is None and path in files_before | files_after
    }
    return {
        "modules": [
            {
                "name": name,
                "status": status_of(state for part, state in status.items() if part[0] == name),
                "parts": {part[1:]: state for part, state in sorted(status.items()) if part[0] == name},
                "links": {(a[1:], b[1:]) for a, b in links if a[0] == b[0] == name},
            }
            for name in touched
        ],
        "reached": reached,
        "dependencies": dependencies,
        "outside": outside,
    }


def owned_by(module, kind, name):
    """The adapters of a use case or a need, found by their name. The fake goes last."""
    names = [n for k, n in module["parts"] if k == ("use case" if kind == "inbound adapter" else "need")]
    owner = lambda adapter: max((n for n in names if adapter.endswith(("-" + n, "_" + n))), key=len, default=None)  # noqa: E731
    adapters = [n for k, n in module["parts"] if k == kind and owner(n) == name]
    return sorted(adapters, key=lambda n: (n.startswith(("fake-", "fake_")), n))


def use_case_map(module, use_case):
    """What the map of a use case shows, as names. An outbound adapter that no need owns is a table."""
    links = module["links"]
    tables = set(owned_by(module, "outbound adapter", None))

    def reached(kind, starts):
        """The domain concepts, or the tables, that these parts import, directly or through others."""
        found, todo = set(), list(starts)
        while todo:
            part = todo.pop()
            new = {b for a, b in links if a == part and (b[0] == "domain" or b[1] in tables)} - found
            found |= new
            todo += new
        return sorted(name for k, name in found if k == kind)

    needs = sorted(b[1] for a, b in links if a == ("use case", use_case) and b[0] == "need")
    adapters = {need: owned_by(module, "outbound adapter", need) for need in needs}
    outbound = [("outbound adapter", name) for names in adapters.values() for name in names]
    inbound = owned_by(module, "inbound adapter", use_case)
    in_map = [("use case", use_case), *(("inbound adapter", n) for n in inbound), *(("need", n) for n in needs), *outbound]
    return {
        "use case": use_case,
        "inbound": inbound,
        "domain": reached("domain", in_map),
        "adapters": adapters,
        "tables": {
            need: reached("outbound adapter", [("outbound adapter", name) for name in names])
            for need, names in adapters.items()
        },
    }


def parts_in(drawn):
    """Every part a use case's map shows."""
    outbound = [name for names in (*drawn["adapters"].values(), *drawn["tables"].values()) for name in names]
    return {
        ("use case", drawn["use case"]),
        *(("inbound adapter", name) for name in drawn["inbound"]),
        *(("domain", name) for name in drawn["domain"]),
        *(("need", name) for name in drawn["adapters"]),
        *(("outbound adapter", name) for name in outbound),
    }


def maps_of(module):
    """The maps to draw for a module, and the lines that go below them. Together they name every touched part."""
    maps = {name: use_case_map(module, name) for kind, name in module["parts"] if kind == "use case"}
    shows = {name: parts_in(drawn) for name, drawn in maps.items()}
    touched = [part for part, state in module["parts"].items() if state != UNTOUCHED and part[0] != "index"]
    drawn = {n for n in maps if any(p in shows[n] and p[0] in ("use case", "inbound adapter") for p in touched)}
    also_used_by, unused = {}, []
    for part in touched:
        users = [name for name in maps if part in shows[name]]
        if not users:
            unused.append(f"{module['parts'][part]} {part[0]} {part[1]}")
        elif not drawn & set(users):  # a shared part changed alone: one use case is enough to show it
            drawn.add(users[0])
    for part in touched:
        others = tuple(name for name in maps if part in shows[name] and name not in drawn)
        if others:
            also_used_by.setdefault(others, []).append(part[1])
    lines = [f"{', '.join(names)}: also used by {', '.join(others)}" for others, names in also_used_by.items()]
    if unused:
        lines.append(f"Used by no use case: {', '.join(unused)}")
    untouched = [name for name in maps if name not in drawn]
    if untouched:
        lines.append(f"Untouched use cases: {', '.join(untouched)}")
    return [maps[name] for name in maps if name in drawn], lines


def describe(change):
    """The map in one line, for whoever can't see the picture."""
    sentences = []
    for state in (NEW, CHANGED, REMOVED):
        names = [m["name"] for m in change["modules"] if m["status"] == state]
        if names:
            sentences.append(f"{state.capitalize()} modules: {', '.join(names)}.")
    for module in change["modules"]:
        touched = [
            f"{state} {kind}" + (f" {name}" if kind != "index" else " file")
            for (kind, name), state in module["parts"].items()
            if state != UNTOUCHED
        ]
        sentences.append(f"In {module['name']}: {', '.join(touched)}.")
    for state in (NEW, REMOVED):
        links = [f"{d['from']} to {d['to']}" for d in change["dependencies"] if d["status"] == state]
        if links or state == NEW:
            sentences.append(f"{state.capitalize()} dependencies between modules: {', '.join(links) or 'none'}.")
    if change["outside"]:
        count = len(change["outside"])
        sentences.append(f"{count} {'file' if count == 1 else 'files'} touched outside the modules.")
    return " ".join(sentences)


# --------------------------------------------------------------------- drawing

# Fill, then line. Every touched box says its status in words too.
COLORS = {
    NEW: ("#dcf3e2", "#237a41"),
    CHANGED: ("#fdebc8", "#96600f"),
    REMOVED: ("#fbd9d9", "#b02a2a"),
    UNTOUCHED: ("#eef1f6", "#5b6a80"),
}
INK, SOFT = "#1b2533", "#44546a"
BAND = "#f7f8fb"
# A phone shows the narrowest map at half its size, so no text goes below size 18.
CARD_LEFT, LEAST_CARD_WIDTH = 20, 640  # a card grows with its interfaces, which are in one row
MARGIN = 60  # to the right of the cards, for arrows between modules
BAND_LEFT, BAND_GAP, PADDING = CARD_LEFT + 14, 24, 10
LEFT = BAND_LEFT + 112  # where the boxes start: the name of each band is on its left
COLUMN, WIDEST_COLUMN = 210, 300  # a column is as wide as its names need, between these two
COLUMN_GAP, DOMAIN_GAP = 14, 30
MOST_LISTED = 8
TOUCHED_HEIGHT, UNTOUCHED_HEIGHT = 52, 38  # the picture is read without scrolling much


class Picture:
    def __init__(self):
        self.items = []

    def text(self, x, y, text, size=24, weight=400, color=INK, anchor="start", width=None):
        if width:  # 0.6 of the size is a safe width for one letter of a sans-serif font
            size = min(size, max(18, int(width / (0.6 * max(1, len(text))))))
            fits = int(width / (0.6 * size))
            text = text if len(text) <= fits else text[: fits - 1] + "…"
        self.items.append(
            f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{color}" '
            f'text-anchor="{anchor}">{escape(text)}</text>'
        )

    def box(self, x, y, width, status, name, note=None, height=None):
        """Draws one part and returns its bottom. Without a status to say, it takes less height, unless told."""
        fill, line = COLORS[status]
        label = note or (status if status != UNTOUCHED else None)
        height = height or (TOUCHED_HEIGHT if label else UNTOUCHED_HEIGHT)
        self.items.append(
            f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height}" rx="6" '
            f'fill="{fill}" stroke="{line}" stroke-width="2.5"/>'
        )
        middle = x + width / 2
        self.text(middle, y + (24 if label else height / 2 + 8), name, 23, 600, anchor="middle", width=width - 16)
        if label:
            self.text(middle, y + 44, label, 18, 400, line, "middle", width - 4)
        return y + height

    def arrow(self, points, color=SOFT):
        path = "L".join(f"{x:g} {y:g}" for x, y in points)
        marker = {v[1]: k for k, v in COLORS.items()}.get(color, "plain")
        self.items.append(f'<path d="M{path}" stroke="{color}" stroke-width="3" fill="none" marker-end="url(#{marker})"/>')


def width_for(names):
    """A column's width, so that its longest name fits at the smallest size."""
    return min(WIDEST_COLUMN, max(COLUMN, int(18 * 0.6 * max(map(len, names))) + 18))


def columns_of(drawn):
    """How wide the use case is, where the column of each interface starts and how wide it is, and where they end.

    The first column is as wide as the use case, so that one line goes straight down.
    """
    first = [drawn["use case"]]
    places, x = {}, LEFT
    for need, adapters in drawn["adapters"].items():
        short = [adapter[: -len(need) - 1] for adapter in adapters]
        places[need] = (x, width_for([need, *short, *drawn["tables"][need], *first]))
        first = []
        x += places[need][1] + COLUMN_GAP
    use_case = next(iter(places.values()))[1] if places else width_for(first)
    return use_case, places, x - COLUMN_GAP


def card_right_of(modules):
    """Where every card ends: the widest map decides."""
    right = CARD_LEFT + LEAST_CARD_WIDTH
    for drawn in (drawn for module in modules for drawn in maps_of(module)[0]):
        use_case_width, _, columns_right = columns_of(drawn)
        middle = LEFT + use_case_width
        if drawn["domain"]:
            middle += PADDING + DOMAIN_GAP + PADDING + width_for(drawn["domain"])
        right = max(right, middle + PADDING + 14, columns_right + PADDING + 14)
    return right


def draw_use_case(picture, module, drawn, y, used_modules, right):
    """Draws the map of one use case, a band for each group, always in the same order. Returns its bottom.

    Every arrow goes from the middle of a box, or of a stack, to the next band.
    """

    def note_for(part):
        used, status = used_modules.get(part), module["parts"][part]
        if not used:
            return None
        return ("" if status == UNTOUCHED else f"{status} ") + "→ " + ", ".join(used)

    def height_of(kind, names):
        plain = lambda part: module["parts"][part] == UNTOUCHED and not note_for(part)  # noqa: E731
        return sum(UNTOUCHED_HEIGHT if plain((kind, name)) else TOUCHED_HEIGHT for name in names)

    def band(title, y, height, x=BAND_LEFT, end=right):
        """The background of a group, with its name on the left. Returns where its boxes start."""
        height += 2 * PADDING
        picture.items.append(f'<rect x="{x}" y="{y:g}" width="{end - x:g}" height="{height:g}" rx="8" fill="{BAND}"/>')
        words = title.split()
        for i, word in enumerate(words):
            picture.text(x + 10, y + height / 2 + 6 + 22 * (i - (len(words) - 1) / 2), word, 18, color=SOFT)
        return y + PADDING

    def stack(kind, names, x, y, width, cut=0, height=None):
        """Boxes of one kind, with no gap between them, so they read as one group. Returns their bottom."""
        for name in names:
            part = (kind, name)
            y = picture.box(x, y, width, module["parts"][part], name[: len(name) - cut], note_for(part), height)
        return y

    use_case, domain = drawn["use case"], drawn["domain"]
    use_case_width, places, _ = columns_of(drawn)
    center = LEFT + use_case_width / 2
    next_band = PADDING + BAND_GAP

    if drawn["inbound"]:
        top = band("Inbound adapters", y, height_of("inbound adapter", drawn["inbound"]))
        bottom = stack("inbound adapter", drawn["inbound"], LEFT, top, use_case_width, len(use_case) + 1)
        y = bottom + next_band
    # The domain is beside the use case, in a band of its own with the name on top.
    use_case_height, domain_height = height_of("use case", [use_case]), 26 + height_of("domain", domain)
    height = max(use_case_height, domain_height) if domain else use_case_height
    use_case_right = LEFT + use_case_width
    top = band("Use case", y, height, end=use_case_right + PADDING if domain else right)
    if drawn["inbound"]:
        picture.arrow([(center, bottom), (center, top - 3)])
    use_case_bottom = stack("use case", [use_case], LEFT, top, use_case_width)
    if domain:
        x = use_case_right + PADDING + DOMAIN_GAP
        band("", y, height, x)
        picture.text(x + PADDING, top + 14, "Domain", 18, color=SOFT)
        stack("domain", domain, x + PADDING, top + 26, min(WIDEST_COLUMN, right - x - 2 * PADDING))
        if any(a == ("use case", use_case) and b[0] == "domain" for a, b in module["links"]):
            picture.arrow([(use_case_right, top + 19), (x - 3, top + 19)])
    y = top + height + PADDING

    needs = drawn["adapters"]
    middle = {need: x + width / 2 for need, (x, width) in places.items()}
    if needs:  # the arrows share their first part, like one line that splits
        y += BAND_GAP
        height = max(height_of("need", [need]) for need in needs)
        top = band("Outbound interfaces", y, height)
        for need, (x, width) in places.items():
            split = y - BAND_GAP / 2
            points = [(center, use_case_bottom), (center, split), (middle[need], split), (middle[need], top - 3)]
            picture.arrow(points)
            stack("need", [need], x, top, width, height=height)
        interfaces_bottom = top + height
        y = interfaces_bottom + PADDING

    if any(needs.values()):
        y += BAND_GAP
        height = max(height_of("outbound adapter", names) for names in needs.values())
        top = band("Outbound adapters", y, height)
        bottoms = {}
        for need, (x, width) in places.items():
            if needs[need]:
                picture.arrow([(middle[need], top), (middle[need], interfaces_bottom + 3)])
            bottoms[need] = stack("outbound adapter", needs[need], x, top, width, len(need) + 1)
        y = top + height + PADDING

    column_of = {}  # a table is drawn once, below the first interface whose adapters use it
    for need, tables in drawn["tables"].items():
        for table in tables:
            column_of.setdefault(table, need)
    if column_of:
        y += BAND_GAP
        columns = {need: [table for table in column_of if column_of[table] == need] for need in needs}
        height = max(height_of("outbound adapter", tables) for tables in columns.values())
        top = band("Tables", y, height)
        for need, (x, width) in places.items():
            stack("outbound adapter", columns[need], x, top, width)
            for column in sorted({column_of[table] for table in drawn["tables"][need]}):
                start, end, turn = middle[need], middle[column], y - BAND_GAP / 2
                picture.arrow([(start, bottoms[need]), (start, turn), (end, turn), (end, top - 3)])
        y = top + height + PADDING
    return y


def draw_module(picture, module, y, used_modules, card_right):
    """Draws one module as a card, with a map for each use case the change touches. Returns its bottom."""
    top = y
    card = len(picture.items)
    picture.items.append("")
    maps, lines = maps_of(module)
    right = card_right - 14
    state, label = module["status"], f"{module['status'].capitalize()} module"
    if state not in (NEW, REMOVED):
        state = module["parts"].get(("index", "index"), UNTOUCHED)
        label = f"Index file {state}"
    for i, title in enumerate([f"{module['name']}: {drawn['use case']}" for drawn in maps] or [module["name"]]):
        y += 34
        picture.text(BAND_LEFT, y, title, 25, 700, width=right - BAND_LEFT)
        if i == 0 and state != UNTOUCHED:
            y += 27
            picture.text(BAND_LEFT, y, label, 20, 600, COLORS[state][1])
        y += 12
        if maps:
            y = draw_use_case(picture, module, maps[i], y, used_modules, right) + 8
    for text in lines:
        for i, line in enumerate(textwrap.wrap(text, int((right - BAND_LEFT) / (0.5 * 19)), break_on_hyphens=False)):
            y += 24
            picture.text(BAND_LEFT + (16 if i else 0), y, line, 19, color=SOFT)
        y += 4
    y += 10

    line = COLORS[module["status"]][1]
    picture.items[card] = (
        f'<rect x="{CARD_LEFT}" y="{top}" width="{card_right - CARD_LEFT}" height="{y - top:g}" rx="16" '
        f'fill="#fff" stroke="{line}" stroke-width="3"/>'
    )
    return y


def draw(change):
    picture = Picture()
    y = 4
    card_right = card_right_of(change["modules"])
    width = card_right + MARGIN

    spans = {}  # where each module's card starts and ends
    for module in change["modules"]:
        used_modules = {}
        for d in change["dependencies"]:
            for part in d["through"]:
                if d["from"] == module["name"]:
                    used_modules.setdefault(part[1:], []).append(d["to"])
        bottom = draw_module(picture, module, y, used_modules, card_right)
        spans[module["name"]] = (y, bottom)
        y = bottom + 16
    for name in change["reached"]:
        bottom = picture.box(CARD_LEFT, y, card_right - CARD_LEFT, UNTOUCHED, name)
        spans[name] = (y, bottom)
        y = bottom + 16

    # Arrows between modules run down the right side, one lane each.
    lanes = max(1, len(change["dependencies"]))
    step = min(14, (MARGIN - 14) / lanes)
    for i, d in enumerate(change["dependencies"]):
        color = COLORS[d["status"]][1]
        lane = card_right + 12 + i * step
        (start, end), (target, _) = spans[d["from"]], spans[d["to"]]
        leave = min(start + 50 + i * 12, end - 10)
        arrive = target + 11 + (i % 3) * 8
        picture.arrow([(card_right, leave), (lane, leave), (lane, arrive), (card_right + 3, arrive)], color)

    if change["modules"]:
        y += 14
        for state in (NEW, REMOVED):
            links = [d for d in change["dependencies"] if d["status"] == state]
            if links or state == NEW:
                title = f"{state.capitalize()} dependencies between modules" + ("" if links else ": none")
                picture.text(CARD_LEFT, y, title, 21, 700)
                y += 28
                for d in links:
                    picture.text(CARD_LEFT, y, f"{d['from']} → {d['to']}", 21, 600, COLORS[state][1], width=680)
                    y += 28
        y += 4

    if change["outside"]:
        y += 0 if change["modules"] else 18
        picture.text(CARD_LEFT, y, "Also touched, outside the modules", 21, 700)
        y += 10
        for state in (NEW, CHANGED, REMOVED):
            names = [path for path, s in change["outside"].items() if s == state]
            if not names:
                continue
            listed = names if len(names) <= MOST_LISTED else names[: MOST_LISTED - 1]
            lines = listed + ([f"and {len(names) - len(listed)} more"] if len(listed) < len(names) else [])
            fill, line = COLORS[state]
            height = 12 + 26 * len(lines)
            picture.items.append(
                f'<rect x="{CARD_LEFT}" y="{y}" width="{width - 2 * CARD_LEFT}" height="{height}" rx="10" '
                f'fill="{fill}" stroke="{line}" stroke-width="2"/>'
            )
            for i, text in enumerate(lines):
                picture.text(CARD_LEFT + 16, y + 25 + 26 * i, text.removeprefix("src/"), 20, width=540)
            picture.text(width - CARD_LEFT - 16, y + 25, state, 19, 600, line, "end")
            y += height + 8
        y += 8

    x = CARD_LEFT
    for state in STATUSES:
        fill, line = COLORS[state]
        picture.items.append(
            f'<rect x="{x}" y="{y}" width="24" height="18" rx="4" fill="{fill}" stroke="{line}" stroke-width="2"/>'
        )
        picture.text(x + 32, y + 16, state, 19)
        x += 150
    y += 26

    heads = {"plain": SOFT, **{state: line for state, (_, line) in COLORS.items()}}
    markers = "".join(
        f'<marker id="{name}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" '
        f'orient="auto"><path d="M0 0L10 5L0 10z" fill="{color}"/></marker>'
        for name, color in heads.items()
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{y:g}" viewBox="0 0 {width} {y:g}" '
        f'font-family="Arial, Liberation Sans, Helvetica, sans-serif"><defs>{markers}</defs>'
        f'<rect width="100%" height="100%" fill="#fff"/>{"".join(picture.items)}</svg>\n'
    )


def map_of(root, base):
    """The picture of what HEAD changes since it left base, and its description. None if no code changed."""
    config = load_config(root)
    if "listImports" not in config:
        sys.exit('architecture map: seams.json has no "listImports" command (see the stack profile)')
    base = git(root, "merge-base", base, "HEAD").strip()
    before, after = (imports_at(root, config["listImports"], commit) for commit in (base, "HEAD"))
    change = build_map(config, changed_files(root, base), before, after)
    if not change["modules"] and not change["outside"]:
        return None
    return draw(change), describe(change)


def main():
    parser = argparse.ArgumentParser(description="Draws the architecture map of a change.")
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path.cwd(), help="the project's folder")
    parser.add_argument("--base", default="origin/main", help="the branch the change goes into")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("architecture-map.svg"))
    args = parser.parse_args()

    drawn = map_of(args.root.resolve(), args.base)
    args.out.unlink(missing_ok=True)
    if drawn:
        svg, description = drawn
        args.out.write_text(svg, encoding="utf-8")
        print(description)


if __name__ == "__main__":
    main()
