"""Tests for the stack-neutral conventions gate.

Run: python3 -m unittest discover -s core/scripts/gates/tests
"""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "conventions.py"


def touch(root, rel, text=""):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def complete_use_case(root, name="process-payment", module="payments"):
    touch(root, f"src/{module}/features/{name}.feature", "Feature: x\n  Scenario: y\n    Given z\n")
    touch(root, f"src/{module}/features/steps/{name}.steps.ts")
    touch(root, f"src/{module}/interfaces/inbound/{name}-interface.ts")
    touch(root, f"src/{module}/use-cases/{name}.ts")


ALLOWED = [
    {
        "interface": "payments/PaymentGateway",
        "fake": "FakePaymentGateway",
        "reason": "third party",
        "aiModel": False,
    }
]
CONTRACT_IMPORT = 'import { suite } from "../../interfaces/outbound/%s.contract.ts";\n'


def complete_need(root, name="payment-gateway", module="payments", technology="stripe"):
    touch(root, f"src/{module}/interfaces/outbound/{name}.ts")
    touch(root, f"src/{module}/interfaces/outbound/{name}.contract.ts")
    touch(root, f"src/{module}/adapters/outbound/{technology}-{name}.ts")
    touch(root, f"src/{module}/adapters/outbound/{technology}-{name}.test.ts", CONTRACT_IMPORT % name)


def write_fakeable(root, fakes):
    touch(root, "fakeable.json", json.dumps({"fakes": fakes}))


def write_journeys(root, ids):
    body = "journeys:\n" + "".join(
        f"  - id: {i}\n    title: t\n    risk: r\n" for i in ids
    )
    touch(root, "journeys.yml", body)


def run(root, *flags):
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--root", str(root), *flags],
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout + result.stderr


class ConventionsGate(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        write_fakeable(self.root, [])
        write_journeys(self.root, [])

    def tearDown(self):
        self._tmp.cleanup()

    def test_passes_on_complete_project(self):
        complete_use_case(self.root)
        code, out = run(self.root)
        self.assertEqual(code, 0, out)

    def test_fails_when_use_case_file_missing(self):
        complete_use_case(self.root)
        (self.root / "src/payments/features/steps/process-payment.steps.ts").unlink()
        code, out = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("process-payment.steps.ts", out)

    def test_a_spec_without_code_passes_only_with_the_flag(self):
        touch(self.root, "src/orders/features/cancel-order.feature", "Feature: x\n  Scenario: y\n")
        touch(self.root, "src/orders/interfaces/outbound/order-repository.ts")
        touch(self.root, "src/orders/interfaces/outbound/order-repository.contract.ts")
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("cancel-order.steps.ts", out)
        self.assertIn("no real adapter", out)
        code, out = run(self.root, "--allow-unbuilt-specs")
        self.assertEqual(code, 0, out)
        self.assertIn("cancel-order.feature has no code yet", out)
        self.assertIn("order-repository.contract.ts has no code yet", out)

    def test_the_flag_does_not_accept_a_half_built_set(self):
        touch(self.root, "src/orders/features/cancel-order.feature", "Feature: x\n  Scenario: y\n")
        touch(self.root, "src/orders/features/steps/cancel-order.steps.ts")
        touch(self.root, "src/orders/interfaces/outbound/clock.ts")
        complete_need(self.root)
        (self.root / "src/payments/adapters/outbound/stripe-payment-gateway.ts").rename(
            self.root / "src/payments/adapters/outbound/fake-payment-gateway.ts"
        )
        code, out = run(self.root, "--allow-unbuilt-specs")
        self.assertEqual(code, 1, out)
        self.assertIn("missing src/orders/use-cases/cancel-order.ts", out)
        self.assertIn("missing src/orders/interfaces/outbound/clock.contract.ts", out)
        self.assertIn("need 'payment-gateway' in payments: no real adapter", out)

    def test_the_flag_does_not_accept_a_feature_without_scenarios(self):
        touch(self.root, "src/orders/features/cancel-order.feature", "Feature: x\n")
        code, out = run(self.root, "--allow-unbuilt-specs")
        self.assertEqual(code, 1, out)
        self.assertIn("no scenario", out)

    def test_fails_when_use_case_has_no_feature(self):
        touch(self.root, "src/orders/use-cases/cancel-order.ts")
        code, out = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("cancel-order.feature", out)

    def assert_fails(self, text):
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn(text, out)

    def add_fake(self, contract="payment-gateway"):
        touch(self.root, "src/payments/adapters/outbound/fake-payment-gateway.ts")
        if contract:
            test = "src/payments/adapters/outbound/fake-payment-gateway.test.ts"
            touch(self.root, test, CONTRACT_IMPORT % contract)

    def test_passes_on_complete_need_with_listed_fake(self):
        complete_need(self.root)
        write_fakeable(self.root, ALLOWED)
        self.add_fake()
        code, out = run(self.root)
        self.assertEqual(code, 0, out)

    def test_fails_on_fake_not_in_the_list(self):
        complete_need(self.root)
        self.add_fake()
        self.assert_fails("not in fakeable.json")

    def test_fails_on_fake_without_test(self):
        complete_need(self.root)
        write_fakeable(self.root, ALLOWED)
        self.add_fake(contract=None)
        self.assert_fails("fake-payment-gateway.test.ts")

    def test_fails_when_the_test_runs_another_contract(self):
        complete_need(self.root)
        write_fakeable(self.root, ALLOWED)
        for other in ("refund-gateway", "refund-payment-gateway"):
            self.add_fake(contract=other)
            self.assert_fails("does not run payment-gateway.contract")

    def test_fails_when_the_fake_is_not_named_after_its_interface(self):
        write_fakeable(self.root, [{**ALLOWED[0], "fake": "FakeStripe"}])
        self.assert_fails("must be FakePaymentGateway")

    def test_fails_on_need_without_contract_suite(self):
        complete_need(self.root)
        (self.root / "src/payments/interfaces/outbound/payment-gateway.contract.ts").unlink()
        self.assert_fails("missing src/payments/interfaces/outbound/payment-gateway.contract.ts")

    def test_fails_on_need_with_only_a_fake(self):
        complete_need(self.root)
        write_fakeable(self.root, ALLOWED)
        self.add_fake()
        for suffix in (".ts", ".test.ts"):
            (self.root / f"src/payments/adapters/outbound/stripe-payment-gateway{suffix}").unlink()
        self.assert_fails("no real adapter")

    def test_fails_on_outbound_adapter_without_test(self):
        complete_need(self.root)
        (self.root / "src/payments/adapters/outbound/stripe-payment-gateway.test.ts").unlink()
        self.assert_fails("missing its test")

    def test_fails_on_outbound_adapter_not_named_after_its_need(self):
        complete_need(self.root)
        touch(self.root, "src/payments/adapters/outbound/stripe-gateway.ts")
        touch(self.root, "src/payments/adapters/outbound/stripe-gateway.test.ts")
        self.assert_fails("must be named <technology>-<need>")

    def test_a_table_file_needs_no_need_and_no_test(self):
        complete_need(self.root)
        touch(self.root, "src/payments/adapters/outbound/payments-table.ts")
        code, out = run(self.root)
        self.assertEqual(code, 0, out)

    def test_fails_on_a_need_named_like_a_table_file(self):
        complete_need(self.root, name="price-table", technology="sql")
        self.assert_fails("names that end in 'table' are for table files")

    def test_fails_on_a_table_file_among_the_inbound_adapters(self):
        complete_use_case(self.root)
        touch(self.root, "src/payments/adapters/inbound/payments-table.ts")
        self.assert_fails("must be named <channel>-<use case>")

    def test_fails_on_inbound_adapter_without_test(self):
        complete_use_case(self.root)
        touch(self.root, "src/payments/adapters/inbound/http-process-payment.ts")
        self.assert_fails("missing its test")

    def test_fails_on_inbound_adapter_not_named_after_its_use_case(self):
        complete_use_case(self.root)
        touch(self.root, "src/payments/adapters/inbound/payment-controller.ts")
        touch(self.root, "src/payments/adapters/inbound/payment-controller.test.ts")
        self.assert_fails("must be named <channel>-<use case>")

    def test_fails_on_steps_or_interface_without_use_case(self):
        touch(self.root, "src/payments/interfaces/inbound/refund-interface.ts")
        self.assert_fails("missing src/payments/use-cases/refund.ts")

    def test_fails_on_file_outside_the_tree(self):
        for rel in ("services/order-service.ts", "helpers.ts", "use-cases/deep/x.ts"):
            touch(self.root, f"src/payments/{rel}")
            self.assert_fails(f"src/payments/{rel}: not a place in the module tree")

    def test_fails_on_a_module_name_that_other_gates_would_read_as_a_pattern(self):
        for name in ("billing+vat", "billing[us]"):
            with self.subTest(name):
                touch(self.root, f"src/{name}/domain/vat.ts")
                self.assert_fails(f"module '{name}': unsupported folder name")

    def test_allows_nested_domain_and_folders_that_are_not_modules(self):
        touch(self.root, "seams.json", json.dumps({"notModules": ["shared", "legacy"]}))
        for rel in ("payments/domain/money/money.ts", "payments/index.ts", "shared/x.ts", "legacy/any/y.ts"):
            touch(self.root, f"src/{rel}")
        code, out = run(self.root)
        self.assertEqual(code, 0, out)

    def test_fails_on_allowlist_entry_without_reason(self):
        write_fakeable(self.root, [{"interface": "payments/PaymentGateway", "fake": "FakePaymentGateway"}])
        code, out = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("reason", out)

    def test_fails_when_an_entry_does_not_say_if_an_ai_model_answers(self):
        for answer in ({}, {"aiModel": "no"}):
            entry = {key: value for key, value in ALLOWED[0].items() if key != "aiModel"}
            write_fakeable(self.root, [{**entry, **answer}])
            self.assert_fails("'aiModel' must be true or false")

    def test_a_need_that_an_ai_model_answers_has_an_eval(self):
        write_fakeable(self.root, [{**ALLOWED[0], "aiModel": True}])
        self.assert_fails("needs an eval in evals/payments/payment-gateway/")
        (self.root / "evals/payments/payment-gateway").mkdir(parents=True)
        self.assert_fails("needs an eval in evals/payments/payment-gateway/")
        touch(self.root, "evals/orders/payment-gateway/cases.json")
        self.assert_fails("needs an eval in evals/payments/payment-gateway/")
        touch(self.root, "evals/payments/payment-gateway/cases.json")
        code, out = run(self.root)
        self.assertEqual(code, 0, out)

    def test_fails_when_journey_has_no_e2e_test(self):
        write_journeys(self.root, ["checkout"])
        code, out = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("checkout.e2e.test.ts", out)

    def test_fails_when_e2e_test_has_no_journey(self):
        touch(self.root, "tests/e2e/refund.e2e.test.ts")
        code, out = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("refund", out)

    def test_passes_when_journeys_match_e2e_tests(self):
        write_journeys(self.root, ["checkout"])
        touch(self.root, "tests/e2e/checkout.e2e.test.ts")
        code, out = run(self.root)
        self.assertEqual(code, 0, out)

    def test_snake_case_config(self):
        module = "app/modules/{module}"
        spec = "spec/{module}/adapters"
        config = {
            "case": "snake",
            "ext": ".rb",
            "contractRef": "{interface}_contract",
            "moduleRoot": module,
            "folders": ["use_cases", "interfaces/inbound", "interfaces/outbound", "adapters/outbound"]
            + ["features", "features/step_definitions"],
            "paths": {
                "feature": module + "/features/{name}.feature",
                "steps": module + "/features/step_definitions/{name}_steps{ext}",
                "inbound": module + "/interfaces/inbound/{name}_interface{ext}",
                "useCase": module + "/use_cases/{name}{ext}",
                "inboundAdapter": module + "/adapters/inbound/{name}{ext}",
                "inboundAdapterTest": spec + "/inbound/{name}_spec{ext}",
                "outbound": module + "/interfaces/outbound/{name}{ext}",
                "contract": "spec/{module}/contracts/{name}_contract{ext}",
                "outboundAdapter": module + "/adapters/outbound/{name}{ext}",
                "outboundAdapterTest": spec + "/outbound/{name}_spec{ext}",
                "e2e": "spec/e2e/{id}_e2e_spec{ext}",
            },
        }
        touch(self.root, "seams.json", json.dumps(config))
        orders = "app/modules/orders"
        touch(self.root, f"{orders}/features/cancel_order.feature", "Feature: x\n  Scenario: y\n")
        touch(self.root, f"{orders}/features/step_definitions/cancel_order_steps.rb")
        touch(self.root, f"{orders}/interfaces/inbound/cancel_order_interface.rb")
        touch(self.root, f"{orders}/use_cases/cancel_order.rb")
        touch(self.root, f"{orders}/interfaces/outbound/clock.rb")
        touch(self.root, "spec/orders/contracts/clock_contract.rb")
        reason = "deterministic time"
        write_fakeable(self.root, [{"interface": "orders/Clock", "fake": "FakeClock", "reason": reason, "aiModel": False}])
        for adapter in ("fake_clock", "system_clock"):
            touch(self.root, f"{orders}/adapters/outbound/{adapter}.rb")
            test = f"spec/orders/adapters/outbound/{adapter}_spec.rb"
            touch(self.root, test, 'it_behaves_like "clock_contract"\n')
        code, out = run(self.root)
        self.assertEqual(code, 0, out)

    def test_fails_on_unsupported_file_names(self):
        touch(self.root, "src/payments/adapters/outbound/fake-payment.gateway.ts")
        touch(self.root, "tests/e2e/checkout.extra.e2e.test.ts")
        code, out = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("fake-payment.gateway.ts: unsupported file name", out)
        self.assertIn("checkout.extra.e2e.test.ts: unsupported file name", out)

    def test_leaves_file_names_alone_in_folders_that_are_not_modules(self):
        touch(self.root, "seams.json", json.dumps({"notModules": ["shared", "legacy"]}))
        touch(self.root, "src/legacy/adapters/outbound/old.gateway.ts")
        self.assertEqual(run(self.root), (0, "conventions gate: ok\n"))
        touch(self.root, "src/legacy2/adapters/outbound/old.gateway.ts")
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("unsupported file name", out)

    def test_reads_journey_ids_with_comments_or_not_first(self):
        touch(self.root, "journeys.yml", "journeys:\n  - title: Checkout\n    id: checkout # critical\n")
        code, out = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("journey 'checkout': missing", out)

    def test_fails_on_unsupported_journey_id_line(self):
        touch(self.root, "journeys.yml", "journeys:\n  - id: check out\n")
        code, out = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("unsupported journey id line", out)

    def test_fails_on_feature_without_scenarios(self):
        complete_use_case(self.root)
        touch(self.root, "src/payments/features/process-payment.feature", "Feature: only a header\n")
        code, out = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("no scenario", out)


if __name__ == "__main__":
    unittest.main()
