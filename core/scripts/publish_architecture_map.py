#!/usr/bin/env python3
"""Puts the architecture map in the description of the current branch's pull request, as an image.

    python3 scripts/publish_architecture_map.py            # refresh it; the pre-push hook runs this
    python3 scripts/publish_architecture_map.py --ready    # refresh it, then mark the pull request ready
    python3 scripts/publish_architecture_map.py --check    # does it show the last commit? changes nothing

It runs on a person's machine, not in CI: GitHub takes images only from a person's login. It
needs gh 2.99 or later, logged in, and Chrome or Chromium, which turns the picture into a PNG
that every GitHub app can show.

It owns only the lines between its two markers, under the "Architecture impact" heading. The
rest of the description stays as it is. Without an open pull request, the refresh does nothing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from html import escape

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from architecture_map import git, map_of  # noqa: E402

HEADING = "## Architecture impact"
LEAST_WIDTH = 480  # GitHub shows an image as wide as the page unless the description says otherwise
END = "<!-- architecture-map:end -->"
BLOCK = re.compile(
    r"<!-- architecture-map:start (?P<picture>\w+) (?P<commit>\w+)(?: (?P<width>\d+))? -->\r?\n(?P<content>.*?)\r?\n" + re.escape(END),
    re.DOTALL,
)
BROWSERS = [
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "chrome",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def fail(message):
    sys.exit(f"architecture map: {message}")


def block_for(content, picture, commit, width=LEAST_WIDTH):
    """The lines this script owns. The first marker says which picture it is, of which commit, and how wide to show it."""
    return f"<!-- architecture-map:start {picture} {commit} {width} -->\n{content}\n{END}"


def with_block(body, block):
    """The description with the map in it, in place of an older one."""
    current = BLOCK.search(body)
    if current:
        return body[: current.start()] + block + body[current.end() :]
    heading = re.search(rf"^{re.escape(HEADING)}[ \t]*\r?$", body, re.MULTILINE)
    if heading:
        return f"{body[: heading.end()]}\n\n{block}{body[heading.end() :]}"
    section = f"{HEADING}\n\n{block}\n"
    return f"{body}\n\n{section}" if body.strip() else section


def size_of(svg):
    return [int(number) for number in re.search(r'width="(\d+)" height="(\d+)', svg).groups()]


def to_png(svg, png):
    names = [os.environ.get("CHROME"), *BROWSERS]
    browser = next((found for name in names if name and (found := shutil.which(name))), None)
    if browser is None:
        fail("Chrome not found (set CHROME to its path)")
    source = png.with_suffix(".svg")
    source.write_text(svg, encoding="utf-8")
    width, height = size_of(svg)
    options = ["--headless", "--hide-scrollbars", "--force-device-scale-factor=2"]
    options += [f"--user-data-dir={png.parent / 'browser'}", f"--window-size={width},{height}"]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        options.append("--no-sandbox")  # Chrome refuses to start as root with it
    subprocess.run([browser, *options, f"--screenshot={png}", source.as_uri()], capture_output=True, timeout=60)
    if not png.exists():
        fail(f"{browser} wrote no picture")


def with_size(body):
    """The description with the map as an HTML image, which can say how wide to show it."""

    def sized(block):
        def tag(image):  # the empty line after it lets Markdown start again
            alt, address = escape(image["alt"]), escape(image["address"])
            return f'<img width="{block["width"] or LEAST_WIDTH}" alt="{alt}" src="{address}">\n'

        return re.sub(r"!\[(?P<alt>[^\]]*)\]\((?P<address>[^)\s]+)\)", tag, block[0])

    return BLOCK.sub(sized, body, count=1)


def edit_description(command, body):
    if subprocess.run(command, input=body, text=True, stdout=subprocess.DEVNULL).returncode != 0:
        fail("gh could not update the description")


def pull_request(branch):
    """The branch's open pull request, or None."""
    fields = "number,body,isDraft,baseRefName,headRefOid"
    command = ["gh", "pr", "list", "--head", branch, "--state", "open", "--json", fields]
    found = subprocess.run(command, stdout=subprocess.PIPE, text=True)
    if found.returncode != 0:
        fail("gh could not read the pull request")
    return next(iter(json.loads(found.stdout)), None)


def refresh(root, request, commit):
    """Draws the map of the last commit and puts it in the description, unless it is there already."""
    current = BLOCK.search(request["body"])
    if current and current["commit"] == commit:
        sized = with_size(request["body"])
        if sized != request["body"]:  # the last run stopped between the upload and the size
            edit_description(["gh", "pr", "edit", str(request["number"]), "--body-file", "-"], sized)
        return
    git(root, "fetch", "--quiet", "origin", request["baseRefName"])
    drawn = map_of(root, "FETCH_HEAD")
    svg, description = drawn or ("", "")
    picture = hashlib.sha256(svg.encode()).hexdigest()[:12]
    width = size_of(svg)[0] * 2 // 3 if svg else LEAST_WIDTH  # the same text size in every map
    number = str(request["number"])
    with tempfile.TemporaryDirectory() as folder:
        edit = ["gh", "pr", "edit", number, "--body-file", "-"]
        if svg and current and current["picture"] == picture:
            content = current["content"]  # the same picture: only the commit in the marker changes
        elif svg:
            png = pathlib.Path(folder) / "architecture-map.png"
            to_png(svg, png)
            content = f"![Architecture map. {description}]({png})"
            edit += ["--attach", str(png)]  # gh uploads it and points the description at the upload
        else:
            content = "No application code changed, so there is no map."
        body = with_block(request["body"], block_for(content, picture, commit, width))
        edit_description(edit, body if "--attach" in edit else with_size(body))
        if "--attach" in edit:  # gh only finds pictures in Markdown, which has no way to say the size
            view = ["gh", "pr", "view", number, "--json", "body"]
            uploaded = json.loads(subprocess.run(view, check=True, stdout=subprocess.PIPE, text=True).stdout)["body"]
            edit_description(edit[: edit.index("--attach")], with_size(uploaded))
    print(f"Architecture map of pull request {number}: updated.")


def main():
    parser = argparse.ArgumentParser(description="Puts the architecture map in the pull request.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ready", action="store_true", help="then mark the pull request ready for review")
    mode.add_argument("--check", action="store_true", help="only say whether the map shows the last commit")
    args = parser.parse_args()

    root = pathlib.Path.cwd()
    commit = git(root, "rev-parse", "HEAD").strip()
    request = pull_request(git(root, "rev-parse", "--abbrev-ref", "HEAD").strip())
    if request is None:
        if args.ready or args.check:
            fail("this branch has no open pull request")
        return
    pushed = request["headRefOid"]
    if (args.ready or args.check) and pushed != commit:
        fail("the pull request and this branch are at different commits: push or pull first")

    if args.check:
        current = BLOCK.search(request["body"])
        if not current:
            fail("the description has no map")
        if current["commit"] != commit:
            fail("the map in the description is of an older commit")
        print("The map in the description shows the last commit.")
        return

    refresh(root, request, commit)
    if args.ready and request["isDraft"]:
        if subprocess.run(["gh", "pr", "ready", str(request["number"])]).returncode != 0:
            fail("gh could not mark the pull request ready")


if __name__ == "__main__":
    main()
