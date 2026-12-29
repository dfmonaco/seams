#!/usr/bin/env python3
"""Draws the architecture map of a change: the modules it touches and their parts.

It comes from the file names and the imports, never from the agent, so the human can
compare it with the agent's note in the pull request. It informs and never blocks.

    python3 scripts/architecture_map.py --base origin/main --out architecture-map.svg

It draws parts, not files: a use case is its feature file, interface and use case; a need
is its interface and contract suite. A part is new, changed, removed or untouched. A
module the change only reaches, through a dependency, is drawn as a title.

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
                "links": {(a[1:], b[1:]) for a, b in links_after | links_before if a[0] == b[0] == name},
            }
            for name in touched
        ],
        "reached": reached,
        "dependencies": dependencies,
        "outside": outside,
    }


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
# A phone shows a map of up to three interfaces in a row at half its size, so no text goes below size 18.
CARD_LEFT, LEAST_CARD_WIDTH = 20, 640  # a card grows with its interfaces, which stay in one row
MARGIN = 60  # to the right of the cards, for arrows between modules
LEFT = CARD_LEFT + 18
STACK_WIDTH, DOMAIN_WIDTH = 340, 218
INTERFACE_WIDTH, INTERFACE_GAP = 192, 14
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

    def box(self, x, y, width, status, name, note=None):
        """Draws one part and returns its bottom. Without a status to say, it takes less height."""
        fill, line = COLORS[status]
        label = note or (status if status != UNTOUCHED else None)
        height = TOUCHED_HEIGHT if label else UNTOUCHED_HEIGHT
        self.items.append(
            f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height}" rx="6" '
            f'fill="{fill}" stroke="{line}" stroke-width="2.5"/>'
        )
        middle = x + width / 2
        self.text(middle, y + (24 if label else 27), name, 23, 600, anchor="middle", width=width - 16)
        if label:
            self.text(middle, y + 44, label, 18, 400, line, "middle", width - 16)
        return y + height

    def arrow(self, points, color=SOFT):
        path = "L".join(f"{x:g} {y:g}" for x, y in points)
        marker = {v[1]: k for k, v in COLORS.items()}.get(color, "plain")
        self.items.append(f'<path d="M{path}" stroke="{color}" stroke-width="3" fill="none" marker-end="url(#{marker})"/>')


def shown(parts):
    """The touched parts, and a word about the rest when there are many."""
    if len(parts) <= MOST_LISTED:
        return parts, 0
    touched = {k: v for k, v in parts.items() if v != UNTOUCHED}
    return touched, len(parts) - len(touched)


def interfaces_of(module):
    """The outbound interfaces to draw, how many are left out, the adapters of each one, and the tables."""
    of_kind = lambda kind: {name: s for (k, name), s in module["parts"].items() if k == kind}  # noqa: E731
    interfaces, tables = of_kind("need"), of_kind("outbound adapter")
    adapters = {interface: {} for interface in interfaces}
    for name in sorted(tables, key=lambda name: (name.startswith(("fake-", "fake_")), name)):  # the fake goes last
        ends = [i for i in interfaces if name.endswith(("-" + i, "_" + i))]
        if ends:
            adapters[max(ends, key=len)][name] = tables.pop(name)
    listed = interfaces
    if len(interfaces) > 6:
        listed = {i: s for i, s in interfaces.items() if {s, *adapters[i].values()} != {UNTOUCHED}}
    return listed, len(interfaces) - len(listed), adapters, tables


def card_right_of(modules):
    """Where every card ends: the module with the most interfaces decides."""
    most = max((len(interfaces_of(module)[0]) for module in modules), default=0)
    row = most * (INTERFACE_WIDTH + INTERFACE_GAP) - INTERFACE_GAP
    return CARD_LEFT + max(LEAST_CARD_WIDTH, row + 2 * (LEFT - CARD_LEFT))


def draw_module(picture, module, y, users, card_right):
    """Draws one module as a card. Returns its bottom."""
    of_kind = lambda kind: {name: s for (k, name), s in module["parts"].items() if k == kind}  # noqa: E731
    linked = lambda a, b: any(x[0] == a and y[0] == b for x, y in module["links"])  # noqa: E731
    top = y
    card = len(picture.items)
    picture.items.append("")
    picture.text(LEFT, y + 32, module["name"], 26, 700, width=360)
    index = of_kind("index").get("index", UNTOUCHED)
    label = module["status"] if module["status"] in (NEW, REMOVED) else ""
    if not label and index != UNTOUCHED:
        label = f"index file {index}"
    if label:
        state = module["status"] if module["status"] in (NEW, REMOVED) else index
        picture.text(card_right - 18, y + 31, label, 20, 600, COLORS[state][1], "end")
    y += 44

    def note_for(kind, name):
        used, status = users.get((kind, name)), module["parts"][(kind, name)]
        if not used:
            return None
        return ("" if status == UNTOUCHED else f"{status} ") + "→ " + ", ".join(used)

    def stack(kind, parts, x, y, width, cut=0):
        """Boxes of one kind, with no gap between them, so they read as one group. Returns their bottom."""
        for name, status in parts.items():
            y = picture.box(x, y, width, status, name[: len(name) - cut], note_for(kind, name))
        return y

    def group(title, kind, parts, x, y, width):
        """A stack with its title. Returns its bottom."""
        listed, hidden = shown(parts)
        picture.text(x, y + 16, title, 19, color=SOFT)
        y = stack(kind, listed, x, y + 24, width)
        if hidden:
            picture.text(x, y + 22, f"and {hidden} untouched", 19, color=SOFT)
            y += 28
        return y

    inbound, use_cases, domain = of_kind("inbound adapter"), of_kind("use case"), of_kind("domain")
    interfaces, left_out, adapters, tables = interfaces_of(module)
    down = LEFT + 250  # where the arrows go down, clear of the titles

    if inbound:
        y = group("Inbound adapters", "inbound adapter", inbound, LEFT, y, STACK_WIDTH)
        if linked("inbound adapter", "use case"):
            picture.arrow([(down, y), (down, y + 35)])
        y += 14
    middle = y
    if use_cases:
        y = group("Use cases", "use case", use_cases, LEFT, y, STACK_WIDTH)
    use_cases_bottom = y
    if domain:
        x = LEFT + STACK_WIDTH + 46
        y = max(y, group("Domain", "domain", domain, x, middle, DOMAIN_WIDTH))
        if linked("use case", "domain") and shown(domain)[0]:
            picture.arrow([(LEFT + STACK_WIDTH, middle + 43), (x - 3, middle + 43)])
    y += 14

    columns = {name: LEFT + i * (INTERFACE_WIDTH + INTERFACE_GAP) for i, name in enumerate(interfaces)}
    if interfaces:
        picture.text(LEFT, y + 16, "Outbound interfaces", 19, color=SOFT)
        y += 26
        if linked("use case", "need"):  # the arrows share their first part, so they look like one line that splits
            for x in columns.values():
                middle = x + INTERFACE_WIDTH / 2
                picture.arrow([(down, use_cases_bottom), (down, y), (middle, y), (middle, y + 21)])
        y += 24
        bottoms = {name: picture.box(x, y, INTERFACE_WIDTH, interfaces[name], name) for name, x in columns.items()}
        y = max(bottoms.values()) + 14
        if any(adapters[name] for name in interfaces):
            picture.text(LEFT, y + 16, "Outbound adapters", 19, color=SOFT)
            y += 24
            below = y
            for name, x in columns.items():
                if adapters[name]:
                    up = x + INTERFACE_WIDTH - 14  # clear of the title
                    picture.arrow([(up, y), (up, bottoms[name] + 3)])
                    cut = len(name) + 1  # "postgres", not "postgres-orders"
                    below = max(below, stack("outbound adapter", adapters[name], x, y, INTERFACE_WIDTH, cut))
            y = below + 14
    if left_out:
        picture.text(LEFT, y + 14, f"and {left_out} untouched interfaces", 19, color=SOFT)
        y += 30
    if tables:
        y = group("Tables", "outbound adapter", tables, LEFT, y, STACK_WIDTH) + 14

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
        users = {}
        for d in change["dependencies"]:
            for part in d["through"]:
                if d["from"] == module["name"]:
                    users.setdefault(part[1:], []).append(d["to"])
        bottom = draw_module(picture, module, y, users, card_right)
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
