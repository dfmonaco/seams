"""Tests for the step that puts the architecture map in a pull request.

Run: python3 -m unittest discover -s core/scripts/tests
"""

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

from publish_architecture_map import BLOCK as BLOCK_PATTERN, block_for, with_block, with_size  # noqa: E402

BODY = "## What changes\n\nA thing.\n\n## Architecture impact\n\nNone.\n"
BLOCK = block_for("the map", "abc", "c1")


class WithBlock(unittest.TestCase):
    def test_the_map_goes_under_the_architecture_heading_and_above_the_note(self):
        body = with_block(BODY, BLOCK)
        order = [body.index(text) for text in ("## Architecture impact", "the map", "None.")]
        self.assertEqual(sorted(order), order)

    def test_a_new_map_replaces_the_old_one_and_nothing_else(self):
        first = with_block(BODY, BLOCK) + "\nEdited later.\n"
        second = with_block(first, block_for("another map", "def", "c2"))
        self.assertEqual(first.replace(BLOCK, ""), second.replace(block_for("another map", "def", "c2"), ""))

    def test_a_description_without_the_heading_gets_one_and_keeps_its_spaces(self):
        body = "    indented code\n\nHello  \n"
        self.assertEqual(f"{body}\n\n## Architecture impact\n\n{BLOCK}\n", with_block(body, BLOCK))

    def test_an_empty_description_works(self):
        self.assertTrue(with_block("", BLOCK).startswith("## Architecture impact"))

    def test_windows_line_ends_are_understood(self):
        windows = with_block(BODY, BLOCK).replace("\n", "\r\n")
        self.assertEqual(1, with_block(windows, block_for("another map", "def", "c2")).count("architecture-map:start"))


class WithSize(unittest.TestCase):
    def test_only_the_map_gets_a_size(self):
        body = "![mine](https://a)\n\n" + with_block(BODY, block_for("![The map](https://b)", "abc", "c1"))
        sized = with_size(body)
        self.assertIn("![mine](https://a)", sized)
        self.assertIn('<img width="480" alt="The map" src="https://b">', sized)

    def test_a_wider_map_is_shown_wider(self):
        self.assertIn('<img width="754"', with_size(block_for("![The map](https://b)", "abc", "c1", 754)))

    def test_a_map_from_before_the_width_was_saved_still_gets_one(self):
        old = block_for("![The map](https://b)", "abc", "c1").replace("c1 480 -->", "c1 -->")
        self.assertIn('<img width="480"', with_size(old))

    def test_quotes_stay_inside_the_text_and_markdown_starts_again_after_the_image(self):
        sized = with_size(block_for('![A "b" map](https://b)', "abc", "c1"))
        self.assertIn('alt="A &quot;b&quot; map"', sized)
        self.assertIn('src="https://b">\n\n<!-- architecture-map:end -->', sized)
        self.assertEqual(sized, with_size(sized))


class CommandLine(unittest.TestCase):
    """The whole script on a small repository, with stand-ins for gh and the browser."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = pathlib.Path(folder.name)
        self.project = self.folder / "project"
        self.project.mkdir()
        self.command("gh", GH)
        self.command("browser", 'for a in "$@"; do case $a in --screenshot=*) echo png > "${a#--screenshot=}";; esac; done')
        self.git("init", "-q", "-b", "main")
        self.write("list.py", LIST_IMPORTS)
        self.write("seams.json", json.dumps({"listImports": f"{sys.executable} list.py"}))
        self.commit()
        self.git("remote", "add", "origin", str(self.project))
        self.git("switch", "-q", "-c", "change")
        self.write("src/orders/use-cases/place-order.ts", "")
        self.commit()
        self.pull_request(BODY)

    def command(self, name, script):
        path = self.folder / name
        path.write_text(f"#!/bin/sh\n{script}\n")
        path.chmod(0o755)

    def git(self, *args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        run = subprocess.run(["git", *identity, *args], cwd=self.project, check=True, capture_output=True, text=True)
        return run.stdout.strip()

    def write(self, path, text):
        file = self.project / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def pull_request(self, body, **fields):
        head = self.git("rev-parse", "HEAD")
        request = {"number": 12, "body": body, "isDraft": True, "baseRefName": "main", "headRefOid": head, **fields}
        (self.folder / "requests.json").write_text(json.dumps([request]))

    def run_script(self, *args, **env):
        for name in ("calls.txt", "body.md"):
            (self.folder / name).unlink(missing_ok=True)
        path = f"{self.folder}:{os.environ['PATH']}"
        env = {**os.environ, "PATH": path, "CHROME": "browser", "STANDIN": str(self.folder), "UPLOAD": UPLOAD, **env}
        command = [sys.executable, str(SCRIPTS / "publish_architecture_map.py"), *args]
        return subprocess.run(command, cwd=self.project, env=env, capture_output=True, text=True)

    def picture(self):
        """The fingerprint of the map of this change."""
        self.run_script()
        return BLOCK_PATTERN.search(self.body())["picture"]

    def calls(self):
        file = self.folder / "calls.txt"
        return file.read_text().splitlines() if file.exists() else []

    def body(self):
        return (self.folder / "body.md").read_text()

    def test_ready_adds_the_picture_first_and_then_marks_it_ready(self):
        result = self.run_script("--ready")
        self.assertEqual(0, result.returncode, result.stderr)
        edit, resize, ready = self.calls()
        self.assertRegex(edit, r"^pr edit 12 --body-file - --attach (\S+)$")
        self.assertEqual("pr edit 12 --body-file -", resize)
        self.assertIn('<img width="480" alt="Architecture map. New modules: orders.', self.body())
        self.assertIn('src="https://uploaded">', self.body())
        self.assertEqual("pr ready 12", ready)

    def test_ready_stops_when_the_last_commit_is_not_pushed(self):
        self.pull_request(BODY, headRefOid="older")
        result = self.run_script("--ready")
        self.assertEqual(1, result.returncode)
        self.assertEqual([], self.calls())

    def test_ready_does_not_mark_it_ready_when_the_upload_fails(self):
        self.assertEqual(1, self.run_script("--ready", FAIL="edit").returncode)
        self.assertEqual(1, len(self.calls()))

    def test_a_run_that_stopped_before_the_size_is_finished_by_the_next_one(self):
        unsized = "![The map](https://uploaded)"
        for commit in (self.git("rev-parse", "HEAD"), "older"):
            self.pull_request(with_block(BODY, block_for(unsized, self.picture(), commit)))
            self.run_script()
            self.assertEqual(["pr edit 12 --body-file -"], self.calls())
            self.assertIn('<img width="480" alt="The map" src="https://uploaded">', self.body())

    def test_a_map_of_this_commit_is_left_alone(self):
        self.run_script()
        self.pull_request(self.body())
        self.run_script()
        self.assertEqual([], self.calls())

    def test_the_same_picture_of_a_new_commit_is_not_uploaded_again(self):
        self.run_script()
        first = self.body()
        self.write("notes.md", "x")
        self.commit()
        self.pull_request(first)
        self.run_script()
        self.assertEqual(["pr edit 12 --body-file -"], self.calls())
        self.assertIn("uploaded", self.body())
        self.assertIn(self.git("rev-parse", "HEAD"), self.body())

    def test_uncommitted_work_is_not_in_the_map(self):
        self.write("src/orders/use-cases/cancel-order.ts", "")
        self.run_script()
        self.assertNotIn("cancel-order", self.body())

    def test_it_works_inside_a_git_hook(self):
        result = self.run_script(GIT_DIR=".git", GIT_INDEX_FILE=".git/index")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("<img", self.body())

    def test_a_change_without_code_says_so(self):
        self.git("switch", "-q", "-c", "words", "main")
        self.write("notes.md", "x")
        self.commit()
        self.pull_request(BODY)
        self.run_script()
        self.assertIn("No application code changed", self.body())

    def test_without_a_pull_request_the_refresh_does_nothing(self):
        (self.folder / "requests.json").write_text("[]")
        self.assertEqual((0, ""), (self.run_script().returncode, self.run_script().stdout))
        self.assertEqual(1, self.run_script("--ready").returncode)

    def test_check_tells_a_missing_an_old_and_a_current_map_apart(self):
        self.assertIn("has no map", self.run_script("--check").stderr)
        self.pull_request(with_block(BODY, BLOCK))
        self.assertIn("older commit", self.run_script("--check").stderr)
        self.pull_request(with_block(BODY, block_for("the map", "abc", self.git("rev-parse", "HEAD"))))
        self.assertEqual(0, self.run_script("--check").returncode)


# What gh does with --attach: the description points at the upload instead of the file.
UPLOAD = """
import pathlib, sys
body = pathlib.Path(sys.argv[1])
body.write_text(body.read_text().replace(f"({sys.argv[2]})", "(https://uploaded)"))
"""

GH = """
if [ "$2" = list ]; then cat "$STANDIN/requests.json"; exit; fi
if [ "$2" = view ]; then python3 -c 'import json,sys; print(json.dumps({"body": sys.stdin.read()}))' < "$STANDIN/body.md"; exit; fi
echo "$@" >> "$STANDIN/calls.txt"
if [ "$2" = edit ]; then cat > "$STANDIN/body.md"; fi
if [ "$6" = "--attach" ]; then python3 -c "$UPLOAD" "$STANDIN/body.md" "$7"; fi
[ "$2" != "$FAIL" ]
"""

# A stand-in for the stack's command.
LIST_IMPORTS = """
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
print(json.dumps({"files": [p.relative_to(root).as_posix() for p in root.glob("src/**/*.ts")], "imports": []}))
"""

if __name__ == "__main__":
    unittest.main()
