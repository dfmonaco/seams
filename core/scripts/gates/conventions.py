#!/usr/bin/env python3
"""seams conventions gate, the part that works in any stack.

Checks, by file name only:
  - Tree: every file of a module sits in a folder of docs/seams/architecture.md.
  - Inbound set: every use case has its feature file, steps, interface and use
    case, under one name. Every inbound adapter is named <channel>-<use case>
    and has a test.
  - Outbound set: every outbound interface has its contract suite and a real
    adapter. Every outbound adapter, the fakes included, is named
    <technology>-<need> and has a test that names the need's contract suite. A file
    named <name>-table holds only a table definition, so it needs neither.
  - Fakes: every fake is listed in fakeable.json, and every entry is well formed.
  - Evals: every entry says if an AI model answers the need. If one does, the need
    has files in evals/<module>/<need>/. This gate never runs them or reads their results.
  - Journeys: every journey in journeys.yml has one end-to-end test, and every
    end-to-end test belongs to a journey.
  - Names: a file name the templates can't parse (a dot in a name, for example)
    is reported instead of escaping the checks above.

An approved spec is committed before any code, so its set isn't complete yet. With
--allow-unbuilt-specs (the pre-commit hook), a feature file alone, or a need with
only its interface and contract suite, is reported as a note instead of a problem.
A half-built set still fails, and the full check never passes the flag.

It can't tell which domain files need a test, because some hold only types;
the mutation gate covers the domain. Checks that read imports belong to the
stack profile's architecture gate.

Paths come from seams.json at the project root, falling back to the defaults
below (TypeScript, src/<module>/). Python 3.9+, standard library only.

Exit code: 0 when clean, 1 when anything is missing (each gap is listed).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

DEFAULTS = {
    "case": "kebab",
    "ext": ".ts",
    "fakeable": "fakeable.json",
    "evals": "evals",
    "journeys": "journeys.yml",
    # How an adapter's test names the contract suite it runs; {interface} is the need's
    # file name in the configured case (payment-gateway). Ruby might use "{interface}_contract".
    "contractRef": "{interface}.contract",
    # Where modules live, and the folders there that are not modules. In an existing
    # application that list also holds the legacy folders, and it only shrinks.
    "moduleRoot": "src/{module}",
    "notModules": ["shared"],
    # The folders of a module. Only domain/ and features/support/ may have folders inside.
    "folders": [
        "domain/**",
        "use-cases",
        "interfaces/inbound",
        "interfaces/outbound",
        "adapters/inbound",
        "adapters/outbound",
        "features",
        "features/steps",
        "features/support/**",
    ],
    "paths": {
        "feature": "src/{module}/features/{name}.feature",
        "steps": "src/{module}/features/steps/{name}.steps{ext}",
        "inbound": "src/{module}/interfaces/inbound/{name}-interface{ext}",
        "useCase": "src/{module}/use-cases/{name}{ext}",
        "inboundAdapter": "src/{module}/adapters/inbound/{name}{ext}",
        "inboundAdapterTest": "src/{module}/adapters/inbound/{name}.test{ext}",
        "outbound": "src/{module}/interfaces/outbound/{name}{ext}",
        "contract": "src/{module}/interfaces/outbound/{name}.contract{ext}",
        "outboundAdapter": "src/{module}/adapters/outbound/{name}{ext}",
        "outboundAdapterTest": "src/{module}/adapters/outbound/{name}.test{ext}",
        "e2e": "tests/e2e/{id}.e2e.test{ext}",
    },
}

INTERFACE_RE = re.compile(r"^[a-z0-9_-]+/[A-Z][A-Za-z0-9]*$")
# A journey id line: "- id: x" or "  id: x" (id not first in its item), quotes and an
# inline comment allowed. Any other line mentioning "id:" is reported as unsupported.
JOURNEY_ID_RE = re.compile(r"^\s*(?:-\s+)?id:\s*['\"]?([A-Za-z0-9_-]+)['\"]?\s*(?:#.*)?$")
SCENARIO_RE = re.compile(r"^\s*(Scenario|Scenario Outline|Scenario Template|Example):", re.MULTILINE)
JOURNEY_ID_MENTION_RE = re.compile(r"^\s*(?:-\s+)?id\s*:")


def load_config(root: pathlib.Path) -> dict:
    config = json.loads(json.dumps(DEFAULTS))
    path = root / "seams.json"
    if path.exists():
        user = json.loads(path.read_text())
        config.update({k: v for k, v in user.items() if k != "paths"})
        config["paths"].update(user.get("paths", {}))
    return config


class Template:
    """A path template such as 'src/{module}/features/{name}.feature'."""

    def __init__(self, template: str, ext: str):
        self.template = template.replace("{ext}", ext)
        pattern = re.escape(self.template)
        pattern = pattern.replace(re.escape("{module}"), r"(?P<module>[^/]+)")
        for key in ("name", "id"):
            pattern = pattern.replace(re.escape("{" + key + "}"), rf"(?P<{key}>[A-Za-z0-9_-]+)")
        self.regex = re.compile("^" + pattern + "$")
        self.glob = re.sub(r"\{(module|name|id)\}", "*", self.template)

    def fill(self, **values: str) -> str:
        out = self.template
        for key, value in values.items():
            out = out.replace("{" + key + "}", value)
        return out

    def matches(self, root: pathlib.Path):
        for path in sorted(root.glob(self.glob)):
            rel = path.relative_to(root).as_posix()
            match = self.regex.match(rel)
            if match:
                yield match.groupdict()

    def unsupported(self, root: pathlib.Path, companions: "list[Template]" = ()):
        """Files the glob finds that the template cannot parse (e.g. a dot in the name).

        They would otherwise escape every check. Files that match a companion template
        (a fake's own test file, for example) are legitimate and skipped.
        """
        for path in sorted(root.glob(self.glob)):
            rel = path.relative_to(root).as_posix()
            if self.regex.match(rel) or any(other.regex.match(rel) for other in companions):
                continue
            yield rel


def file_name(pascal: str, case: str) -> str:
    sep = "_" if case == "snake" else "-"
    return re.sub(r"(?<!^)(?=[A-Z])", sep, pascal).lower()


def module_names(root, config):
    """Every folder where modules live, except the ones listed as not modules."""
    base, _, _ = config["moduleRoot"].partition("{module}")
    folder = root / base
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir() if p.is_dir() and p.name not in config["notModules"])


def names(t, role, root, config):
    """The (module, name) pairs that a role's files hold, for modules only."""
    return {
        (m["module"], m["name"]) for m in t[role].matches(root) if m["module"] not in config["notModules"]
    }


def check_tree(root, config, modules, problems):
    exact = {f for f in config["folders"] if not f.endswith("/**")}
    nested = tuple(f[: -len("/**")] for f in config["folders"] if f.endswith("/**"))
    for module in modules:
        # The other gates put this name in patterns, where a character such as "+" would hide the module.
        if not re.fullmatch(r"[A-Za-z0-9_-]+", module):
            problems.append(f"module '{module}': unsupported folder name (use letters, digits, '-' or '_')")
        module_root = root / config["moduleRoot"].replace("{module}", module)
        for path in sorted(p for p in module_root.rglob("*") if p.is_file()):
            rel = path.relative_to(module_root)
            folder = rel.parent.as_posix()
            if folder == ".":
                known = rel.name == "index" + config["ext"]
            else:
                known = folder in exact or any(folder == n or folder.startswith(n + "/") for n in nested)
            if not known:
                problems.append(f"{path.relative_to(root).as_posix()}: not a place in the module tree")


def check_file_names(root, config, t, problems):
    not_modules = tuple(config["moduleRoot"].replace("{module}", name) + "/" for name in config["notModules"])
    companions = {
        "feature": [],
        "steps": [],
        "inbound": [],
        "useCase": [],
        "inboundAdapter": [t["inboundAdapterTest"]],
        "outbound": [t["contract"]],
        "outboundAdapter": [t["outboundAdapterTest"]],
        "e2e": [],
    }
    for role, others in companions.items():
        for rel in t[role].unsupported(root, others):
            if rel.startswith(not_modules):
                continue
            problems.append(f"{rel}: unsupported file name for {role} (use letters, digits, '-' or '_')")


def check_inbound(root, config, t, problems, unbuilt=None):
    roles = ("feature", "steps", "inbound", "useCase")
    found = {role: names(t, role, root, config) for role in roles}
    for module, name in sorted(set().union(*found.values())):
        only_the_spec = [role for role in roles if (module, name) in found[role]] == ["feature"]
        if only_the_spec and unbuilt is not None:
            unbuilt.append(t["feature"].fill(module=module, name=name))
            continue
        for role in roles:
            if (module, name) not in found[role]:
                problems.append(f"use case '{name}': missing {t[role].fill(module=module, name=name)}")
    for module, name in sorted(found["feature"]):
        feature = t["feature"].fill(module=module, name=name)
        if not SCENARIO_RE.search((root / feature).read_text()):
            problems.append(f"{feature}: no scenario (a feature with no scenarios proves nothing)")

    check_adapters(root, config, t, "inboundAdapter", found["useCase"], "<channel>-<use case>", problems)


def check_outbound(root, config, t, problems, unbuilt=None):
    needs = names(t, "outbound", root, config)
    contracts = names(t, "contract", root, config)
    for module, name in sorted(needs - contracts):
        problems.append(f"need '{name}': missing {t['contract'].fill(module=module, name=name)}")
    for module, name in sorted(needs):
        if is_table(name, config):
            problems.append(f"need '{name}' in {module}: names that end in 'table' are for table files")
    for module, name in sorted(contracts - needs):
        problems.append(f"need '{name}': missing {t['outbound'].fill(module=module, name=name)}")

    adapters = check_adapters(root, config, t, "outboundAdapter", needs, "<technology>-<need>", problems)
    real = {(module, need) for (module, name), need in adapters.items() if not is_fake(name, config)}
    started = {(module, need) for (module, _), need in adapters.items()}
    for module, name in sorted(needs - real):
        if unbuilt is not None and (module, name) in contracts - started:
            unbuilt.append(t["contract"].fill(module=module, name=name))
            continue
        problems.append(f"need '{name}' in {module}: no real adapter in adapters/outbound")
    for (module, name), need in sorted(adapters.items()):
        test = t["outboundAdapterTest"].fill(module=module, name=name)
        contract = config["contractRef"].replace("{interface}", need)
        # A plain text check that works in every language. The quote or slash in front keeps
        # "payment-gateway.contract" from matching "refund-payment-gateway.contract".
        runs = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(contract))
        if (root / test).exists() and not runs.search((root / test).read_text()):
            problems.append(f"{test}: does not run {contract}, the contract suite of its need")


def check_adapters(root, config, t, role, targets, rule, problems):
    """Every adapter has a test, and its name ends with what it connects. Returns adapter -> that name."""
    separator = "_" if config["case"] == "snake" else "-"
    connected = {}
    for module, name in sorted(names(t, role, root, config)):
        if role == "outboundAdapter" and is_table(name, config):
            continue
        adapter = t[role].fill(module=module, name=name)
        test = t[role + "Test"].fill(module=module, name=name)
        if not (root / test).exists():
            problems.append(f"{adapter}: missing its test, {test}")
        matching = [n for m, n in targets if m == module and name.endswith(separator + n)]
        if matching:
            connected[(module, name)] = max(matching, key=len)
        else:
            problems.append(f"{adapter}: must be named {rule}, for one that this module has")
    return connected


def is_fake(name, config):
    return name.startswith("fake_" if config["case"] == "snake" else "fake-")


def is_table(name, config):
    """A table file (payments-table): the definition of a table that the module owns."""
    return name.endswith("_table" if config["case"] == "snake" else "-table")


def check_fakes(root, config, t, problems):
    path = root / config["fakeable"]
    if not path.exists():
        problems.append(f"missing {config['fakeable']}")
        return
    try:
        entries = json.loads(path.read_text()).get("fakes", [])
    except json.JSONDecodeError as error:
        problems.append(f"{config['fakeable']} is not valid JSON: {error}")
        return

    allowed = set()
    for i, entry in enumerate(entries):
        where = f"{config['fakeable']} entry {i + 1}"
        interface, fake, reason = entry.get("interface"), entry.get("fake"), entry.get("reason")
        if not isinstance(interface, str) or not INTERFACE_RE.match(interface):
            problems.append(f"{where}: 'interface' must be <module>/<InterfaceName>")
            continue
        module, need = interface.split("/")
        if fake != "Fake" + need:
            problems.append(f"{where}: 'fake' must be Fake{need}")
            continue
        if not isinstance(reason, str) or len(reason.strip()) < 10:
            problems.append(f"{where}: a written 'reason' is required")
        ai_model = entry.get("aiModel")
        if not isinstance(ai_model, bool):
            problems.append(f"{where}: 'aiModel' must be true or false: does an AI model answer {need}?")
        elif ai_model:
            folder = f"{config['evals']}/{module}/{file_name(need, config['case'])}"
            if not any(file.is_file() for file in (root / folder).rglob("*")):
                problems.append(f"{where}: an AI model answers {need}, so it needs an eval in {folder}/")
        allowed.add((module, file_name(fake, config["case"])))

    for module, name in sorted(names(t, "outboundAdapter", root, config)):
        if is_fake(name, config) and (module, name) not in allowed:
            problems.append(
                f"{t['outboundAdapter'].fill(module=module, name=name)}: fake is not in {config['fakeable']}"
            )


def check_journeys(root, config, t, problems):
    path = root / config["journeys"]
    if not path.exists():
        problems.append(f"missing {config['journeys']}")
        return
    ids = []
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        match = JOURNEY_ID_RE.match(line)
        if match:
            ids.append(match.group(1))
        elif JOURNEY_ID_MENTION_RE.match(line):
            problems.append(f"{config['journeys']}:{number}: unsupported journey id line (use 'id: <letters, digits, - or _>')")
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append(f"{config['journeys']}: journey '{dup}' is listed twice")

    tested = {m["id"] for m in t["e2e"].matches(root)}
    for journey in ids:
        if journey not in tested:
            problems.append(f"journey '{journey}': missing {t['e2e'].fill(id=journey)}")
    for extra in sorted(tested - set(ids)):
        problems.append(
            f"{t['e2e'].fill(id=extra)}: end-to-end test has no journey '{extra}' in {config['journeys']}"
        )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="project root (default: current directory)")
    parser.add_argument(
        "--allow-unbuilt-specs",
        action="store_true",
        help="accept a spec that has no code yet (for the pre-commit hook only)",
    )
    args = parser.parse_args(argv)

    root = pathlib.Path(args.root).resolve()
    config = load_config(root)
    t = {role: Template(tpl, config["ext"]) for role, tpl in config["paths"].items()}

    problems: list[str] = []
    unbuilt = [] if args.allow_unbuilt_specs else None
    check_tree(root, config, module_names(root, config), problems)
    check_file_names(root, config, t, problems)
    check_inbound(root, config, t, problems, unbuilt)
    check_outbound(root, config, t, problems, unbuilt)
    check_fakes(root, config, t, problems)
    check_journeys(root, config, t, problems)

    for spec in unbuilt or []:
        print(f"conventions gate: note, {spec} has no code yet")
    if problems:
        print(f"conventions gate: {len(problems)} problem(s)")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("conventions gate: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
