# Stack-neutral scripts

Copied by `seams-init` to `scripts/` in the project, and protected by CODEOWNERS.

## `gates/conventions.py` (the conventions gate, by file name)

Checks what can be decided from file names alone, so it works for any language:

1. **Tree.** Every file of a module sits in a folder of the module tree.
2. **Inbound set.** Every use case has its feature file, steps, interface and use case. Every inbound adapter is named `<channel>-<use case>` and has a test.
3. **Outbound set.** Every need has its interface, its contract suite and a real adapter. Every outbound adapter, the fakes included, is named `<technology>-<need>` and has a test that names the need's contract suite.
4. **Fakes.** Every fake is listed in `fakeable.json`, with a written reason.
5. **Journeys.** Every journey in `journeys.yml` has one end-to-end test, and every end-to-end test belongs to a journey.

It lists every gap and exits 1, or prints `ok` and exits 0.

```
python3 scripts/gates/conventions.py            # from the project root
python3 scripts/gates/conventions.py --root path/to/project
```

Paths are templates in `seams.json` at the project root (see `seams.example.json`). `{module}` matches one folder, `{name}` a use case, need or adapter, `{id}` a journey id, `{ext}` the configured extension. `case` is `kebab` or `snake` and controls how `FakePaymentGateway` becomes `fake-payment-gateway` or `fake_payment_gateway`. `notModules` lists the folders next to the modules that are not modules: `shared`, and the legacy folders of an existing application. That list only shrinks. Without `seams.json`, the TypeScript module-first defaults apply.

What it can't check, because it would have to read code: what each folder imports, and that the full wiring reaches no fake. The stack profile's architecture gate checks those. It also can't tell which domain files need a test, because some hold only types; the mutation gate covers them.

Python 3.9+ and the standard library only, so it runs in any CI image. Its tests live in the seams repository: `python3 -m unittest discover -s core/scripts/gates/tests`.

## `architecture_map.py` and `publish_architecture_map.py` (the picture in the pull request)

The first draws the modules a change touches, with the status of each part (new, changed, removed, untouched) and the dependencies between modules. It compares the file names and imports with the target branch. The second puts the picture in the pull request's description, under "Architecture impact". It informs and never blocks.

Each use case the change touches has a map of its own, and an arrow means "depends on". A band holds each group, always in this order: inbound adapters, use case with its domain beside it, outbound interfaces, outbound adapters with the fake last, tables. A group with nothing in it is left out: a use case without inbound adapters is called by other modules, or by nothing yet.

A map shows only what its use case needs: its inbound adapters, the interfaces it imports, their adapters and tables, and the domain concepts that any of them imports. An adapter's box says only its channel or its technology, because its place says the rest.

Below the maps of a module, a line names the other use cases that a changed part also affects, and another the use cases the change doesn't touch. When only a shared part changed, one use case that uses it is drawn. A changed part that no use case uses is named in a line too.

The outbound interfaces are in one row, so the picture gets wider with them. The description shows it wider too, with text of the same size. The picture is as tall as its parts need, and a phone shrinks it to its screen.

```
python3 scripts/architecture_map.py --base origin/main      # only draws: writes architecture-map.svg
python3 scripts/publish_architecture_map.py                 # updates the map in the open pull request
python3 scripts/publish_architecture_map.py --ready         # the same, then marks it ready for review
python3 scripts/publish_architecture_map.py --check         # fails if the map isn't of the last commit
```

It needs `gh` 2.99 or later, logged in, and Chrome or Chromium (`CHROME` can hold its path).

**Why not in CI.** GitHub takes images only from a person's login, so CI would need a personal token in every project. The machine where the agent works is already logged in. The ready command makes sure the map is there when the human is asked to look, and the pre-push hook keeps it up to date.

Only one thing depends on the stack: `listImports` in `seams.json`, a command that takes a project folder and prints `{"files": [...], "imports": [[from, to], ...]}`.

Tests: `python3 -m unittest discover -s core/scripts/tests`.

## `setup-branch-protection.sh` (the protected files gate)

Protects the main branch: pull request required, code-owner review, required checks `fast-lane` and `merge-lane`, no force push, no admin bypass. Dry run by default; `--apply` sends it. A human runs it with an admin token. Branch protection on private repositories needs a paid GitHub plan.

```
scripts/setup-branch-protection.sh                       # current repo, main, dry run
scripts/setup-branch-protection.sh owner/repo main --apply
```
