"""Tests for the architecture map.

Run: python3 -m unittest discover -s core/scripts/tests
"""

import itertools
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "gates")]

from architecture_map import build_map, describe, draw, maps_of  # noqa: E402
from conventions import DEFAULTS  # noqa: E402

PLACE_ORDER = "src/orders/use-cases/place-order.ts"
ORDER = "src/orders/domain/order.ts"
GATEWAY = "src/orders/interfaces/outbound/payment-gateway.ts"
IN_PROCESS = "src/orders/adapters/outbound/in-process-payment-gateway.ts"
PAYMENTS_INDEX = "src/payments/index.ts"
PROCESS_PAYMENT = "src/payments/use-cases/process-payment.ts"

BEFORE = ({PLACE_ORDER, ORDER, PAYMENTS_INDEX, PROCESS_PAYMENT}, {(PLACE_ORDER, ORDER)})
AFTER = (
    BEFORE[0] | {GATEWAY, IN_PROCESS},
    BEFORE[1] | {(PLACE_ORDER, GATEWAY), (IN_PROCESS, GATEWAY), (IN_PROCESS, PAYMENTS_INDEX)},
)
ORDERS_CAN_CHARGE = {PLACE_ORDER: "changed", GATEWAY: "new", IN_PROCESS: "new"}


def module(change, name):
    return next(m for m in change["modules"] if m["name"] == name)


class BuildMap(unittest.TestCase):
    def build(self, changes, before=BEFORE, after=AFTER):
        return build_map(DEFAULTS, changes, before, after)

    def test_each_part_of_a_touched_module_has_its_status(self):
        orders = module(self.build(ORDERS_CAN_CHARGE), "orders")
        self.assertEqual("changed", orders["status"])
        self.assertEqual(
            {
                ("domain", "order"): "untouched",
                ("need", "payment-gateway"): "new",
                ("outbound adapter", "in-process-payment-gateway"): "new",
                ("use case", "place-order"): "changed",
            },
            orders["parts"],
        )

    def test_a_new_dependency_names_the_module_it_reaches_and_the_part_that_uses_it(self):
        change = self.build(ORDERS_CAN_CHARGE)
        self.assertEqual(
            [
                {
                    "from": "orders",
                    "to": "payments",
                    "status": "new",
                    "through": [("orders", "outbound adapter", "in-process-payment-gateway")],
                }
            ],
            change["dependencies"],
        )
        self.assertEqual(["payments"], change["reached"])

    def test_a_dependency_that_was_already_there_is_untouched(self):
        change = self.build({PLACE_ORDER: "changed"}, before=AFTER)
        self.assertEqual(["untouched"], [d["status"] for d in change["dependencies"]])

    def test_a_dependency_and_a_part_that_go_away_are_removed(self):
        change = self.build({GATEWAY: "removed", IN_PROCESS: "removed"}, before=AFTER, after=BEFORE)
        self.assertEqual(["removed"], [d["status"] for d in change["dependencies"]])
        self.assertEqual("removed", module(change, "orders")["parts"][("need", "payment-gateway")])

    def test_a_changed_spec_changes_its_part(self):
        changes = {
            "src/orders/features/place-order.feature": "changed",
            "src/orders/interfaces/outbound/payment-gateway.contract.ts": "changed",
        }
        parts = module(self.build(changes, before=AFTER), "orders")["parts"]
        self.assertEqual("changed", parts[("use case", "place-order")])
        self.assertEqual("changed", parts[("need", "payment-gateway")])

    def test_tests_and_support_files_are_not_parts(self):
        changes = {
            "src/orders/domain/order.test.ts": "changed",
            "src/orders/adapters/outbound/in-process-payment-gateway.test.ts": "new",
            "src/orders/features/support/world.ts": "changed",
            "README.md": "changed",
        }
        change = self.build(changes, before=AFTER)
        self.assertEqual(([], {}), (change["modules"], change["outside"]))

    def test_a_contract_suite_kept_outside_the_modules_still_changes_its_need(self):
        config = {**DEFAULTS, "paths": {**DEFAULTS["paths"], "contract": "spec/{module}/contracts/{name}{ext}"}}
        change = build_map(config, {"spec/orders/contracts/payment-gateway.ts": "changed"}, AFTER, AFTER)
        self.assertEqual("changed", module(change, "orders")["parts"][("need", "payment-gateway")])

    def test_code_outside_the_modules_is_listed_apart(self):
        before = (BEFORE[0] | {"src/main.ts", "src/shared/log.ts"}, BEFORE[1])
        change = self.build({"src/main.ts": "changed", "src/shared/log.ts": "removed"}, before=before)
        self.assertEqual({"src/main.ts": "changed", "src/shared/log.ts": "removed"}, change["outside"])

    def test_the_description_says_what_the_picture_shows(self):
        self.assertEqual(
            "Changed modules: orders. In orders: new need payment-gateway, new outbound adapter "
            "in-process-payment-gateway, changed use case place-order. "
            "New dependencies between modules: orders to payments.",
            describe(self.build(ORDERS_CAN_CHARGE)),
        )


class Draw(unittest.TestCase):
    def test_the_picture_names_every_touched_part(self):
        svg = draw(build_map(DEFAULTS, ORDERS_CAN_CHARGE, BEFORE, AFTER))
        for text in ("orders: place-order", "place-order", "payment-gateway", "in-process", "new → payments", "orders → payments"):
            self.assertIn(f">{text}<", svg)

    def with_interfaces(self, count):
        needs = [f"src/orders/interfaces/outbound/need-{i}.ts" for i in range(count)]
        adapters = [f"src/orders/adapters/outbound/{kind}-need-{i}.ts" for i in range(count) for kind in ("fake", "real")]
        imports = {(PLACE_ORDER, need) for need in needs}
        files = {PLACE_ORDER, *needs, *adapters}
        return draw(build_map(DEFAULTS, {path: "new" for path in files}, (set(), set()), (files, imports)))

    def test_every_interface_has_an_arrow_from_the_use_case_and_one_from_its_adapters(self):
        self.assertEqual(2 * 5, self.with_interfaces(5).count("marker-end"))

    def test_the_real_adapter_is_above_the_fake(self):
        svg = self.with_interfaces(1)
        self.assertLess(svg.index(">real<"), svg.index(">fake<"))

    def test_the_picture_gets_wider_only_after_two_interfaces(self):
        one, two, three = (int(self.with_interfaces(n).split('width="')[1].split('"')[0]) for n in (1, 2, 3))
        self.assertEqual(one, two)
        self.assertGreater(three, two)

    def test_a_long_name_is_cut_instead_of_leaving_its_box(self):
        name = "a-very-long-name-" * 6
        path = f"src/orders/use-cases/{name[:-1]}.ts"
        svg = draw(build_map(DEFAULTS, {path: "new"}, (set(), set()), ({path}, set())))
        self.assertIn("…", svg)


class Maps(unittest.TestCase):
    """Which use cases get a map, and what each one shows: three use cases that share one interface and one concept."""

    CANCEL, EXPIRE = "src/orders/use-cases/cancel-order.ts", "src/orders/use-cases/expire-order.ts"
    HTTP = "src/orders/adapters/inbound/http-cancel-order.ts"
    PRICE, CLOCK = "src/orders/domain/price.ts", "src/orders/interfaces/outbound/clock.ts"
    ORDERS, POSTGRES = "src/orders/interfaces/outbound/orders.ts", "src/orders/adapters/outbound/postgres-orders.ts"
    TABLE = "src/orders/adapters/outbound/orders-table.ts"
    IMPORTS = {
        (PLACE_ORDER, ORDER),
        (PLACE_ORDER, ORDERS),
        (CANCEL, ORDER),
        (CANCEL, ORDERS),
        (EXPIRE, ORDER),
        (EXPIRE, ORDERS),
        (CANCEL, CLOCK),
        (ORDER, PRICE),
        (POSTGRES, ORDERS),
        (POSTGRES, TABLE),
    }
    CODE = ({*itertools.chain(*IMPORTS), HTTP}, IMPORTS)

    def maps(self, changes, before=CODE, after=CODE):
        return maps_of(module(build_map(DEFAULTS, changes, before, after), "orders"))

    def drawn(self, changes):
        return [drawn["use case"] for drawn in self.maps(changes)[0]]

    def test_a_map_shows_only_what_its_use_case_needs(self):
        (drawn,), _ = self.maps({self.CANCEL: "changed"})
        self.assertEqual(
            {
                "use case": "cancel-order",
                "inbound": ["http-cancel-order"],
                "domain": ["order", "price"],
                "adapters": {"clock": [], "orders": ["postgres-orders"]},
                "tables": {"clock": [], "orders": ["orders-table"]},
            },
            drawn,
        )
        (drawn,), _ = self.maps({PLACE_ORDER: "changed"})
        self.assertEqual(([], ["orders"]), (drawn["inbound"], list(drawn["adapters"])))

    def test_each_touched_use_case_has_a_map_also_when_only_its_inbound_adapter_changed(self):
        self.assertEqual(["cancel-order", "place-order"], self.drawn({self.HTTP: "changed", PLACE_ORDER: "changed"}))

    def test_a_changed_part_names_the_other_use_cases_that_use_it(self):
        _, lines = self.maps({PLACE_ORDER: "changed", self.PRICE: "changed"})
        self.assertEqual(
            ["price: also used by cancel-order, expire-order", "Untouched use cases: cancel-order, expire-order"], lines
        )

    def test_a_shared_part_that_changed_alone_is_drawn_in_one_use_case(self):
        self.assertEqual(["cancel-order"], self.drawn({self.TABLE: "changed"}))

    def test_a_concept_that_only_an_inbound_adapter_imports_belongs_to_its_use_case(self):
        reason = "src/orders/domain/reason.ts"
        code = (self.CODE[0] | {reason}, self.IMPORTS | {(self.HTTP, reason)})
        self.assertEqual(["cancel-order"], [m["use case"] for m in self.maps({reason: "changed"}, code, code)[0]])

    def test_a_changed_part_that_no_use_case_uses_is_named(self):
        lost = "src/orders/adapters/inbound/http-lost.ts"
        _, lines = self.maps({lost: "new"}, after=(self.CODE[0] | {lost}, self.IMPORTS))
        self.assertIn("Used by no use case: new inbound adapter http-lost", lines)

    def test_an_interface_the_use_case_stopped_using_leaves_its_map(self):
        after = (self.CODE[0], self.IMPORTS - {(self.CANCEL, self.CLOCK)})
        (drawn,), _ = self.maps({self.CANCEL: "changed"}, after=after)
        self.assertEqual(["orders"], list(drawn["adapters"]))


class CommandLine(unittest.TestCase):
    """The whole script, on a small repository whose project lives in a subfolder."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = pathlib.Path(folder.name)
        self.project = self.repo / "app"
        self.git("init", "-q", "-b", "main")
        self.write("list.py", LIST_IMPORTS)
        self.write("seams.json", json.dumps({"listImports": f"{sys.executable} list.py"}))
        self.write(PLACE_ORDER, "")
        self.write(PAYMENTS_INDEX, "")
        self.commit()
        self.git("switch", "-q", "-c", "change")

    def git(self, *args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        return subprocess.run(["git", *identity, *args], cwd=self.repo, check=True, capture_output=True, text=True)

    def write(self, path, text):
        file = self.project / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def run_script(self):
        command = [sys.executable, str(SCRIPTS / "architecture_map.py"), "--base", "main"]
        return subprocess.run(command, cwd=self.project, check=True, capture_output=True, text=True).stdout

    def test_it_compares_with_the_target_branch_and_leaves_no_worktree_behind(self):
        self.write(PLACE_ORDER, PAYMENTS_INDEX)
        self.commit()
        self.assertIn("New dependencies between modules: orders to payments.", self.run_script())
        self.assertTrue((self.project / "architecture-map.svg").exists())
        self.assertEqual(1, len(self.git("worktree", "list").stdout.splitlines()))

    def test_a_change_without_code_draws_nothing_and_removes_an_old_picture(self):
        self.write("notes.md", "x")
        self.write("architecture-map.svg", "old")
        self.git("add", "app/notes.md")
        self.git("commit", "-q", "-m", "x")
        self.assertEqual("", self.run_script())
        self.assertFalse((self.project / "architecture-map.svg").exists())


# A stand-in for the stack's command: a file's text is the path it imports.
LIST_IMPORTS = """
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
files = {p.relative_to(root).as_posix(): p.read_text().strip() for p in root.glob("src/**/*.ts")}
print(json.dumps({"files": list(files), "imports": [[a, b] for a, b in files.items() if b]}))
"""

if __name__ == "__main__":
    unittest.main()
