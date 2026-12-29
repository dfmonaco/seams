"""Tests for the TypeScript profile, on a fresh install in a temporary folder.

The reference module passes every fast gate, and each main rule of core/reference/architecture.md
rejects a file that breaks it. The bad files exist only here and in that temporary folder, so they
never reach a project that installs seams.

Run: python3 -m unittest discover -s stacks/typescript/tests   (needs Node and the network)
"""

import pathlib
import shutil
import subprocess
import tempfile
import unittest

PROFILE = pathlib.Path(__file__).resolve().parents[1] / "files"
CORE = PROFILE.parents[2] / "core"

# What the bad file does, the rule that must reject it, the file, and the line it adds.
BAD_IMPORTS = [
    (
        "the domain imports a package",
        "domain-imports-nothing",
        "src/payments/domain/bad.ts",
        'import "zod";',
    ),
    (
        "an interface imports a use case",
        "interfaces-import-only-domain",
        "src/payments/interfaces/inbound/bad-interface.ts",
        'import "../../use-cases/process-payment.ts";',
    ),
    (
        "a use case imports an adapter",
        "use-cases-import-only-interfaces-and-domain",
        "src/payments/use-cases/bad.ts",
        'import "../adapters/outbound/stripe-payment-gateway.ts";',
    ),
    (
        "an adapter imports a use case",
        "adapters-see-only-interfaces",
        "src/payments/adapters/inbound/bad.ts",
        'import "../../use-cases/process-payment.ts";',
    ),
    (
        "a step definition reaches inside the module",
        "steps-call-the-inbound-interface",
        "src/payments/features/steps/bad.steps.ts",
        'import "../../use-cases/process-payment.ts";',
    ),
    (
        "a use case imports another module",
        "only-adapters-import-another-module",
        "src/orders/use-cases/bad.ts",
        'import "../../payments/index.ts";',
    ),
    (
        "an adapter reaches inside another module",
        "modules-connect-through-index",
        "src/orders/adapters/outbound/bad.ts",
        'import "../../../payments/domain/money.ts";',
    ),
    (
        "an index file exports an adapter",
        "index-exports-only-what-the-module-offers",
        "src/payments/index.ts",
        'export * from "./adapters/outbound/stripe-payment-gateway.ts";',
    ),
    (
        "shared code imports a module",
        "shared-imports-no-module",
        "src/shared/bad.ts",
        'import "../payments/index.ts";',
    ),
    (
        "production code imports a fake",
        "no-fakes-in-production",
        "src/bad.ts",
        'import "./payments/adapters/outbound/fake-payment-gateway.ts";',
    ),
    (
        "the full wiring reaches a fake through another file",
        "full-wiring-is-real",
        "src/orders/features/support/wiring/full.ts",
        'import "../../../../payments/features/support/wiring/fast.ts";',
    ),
    (
        "an end-to-end test imports source code",
        "e2e-is-black-box",
        "tests/e2e/bad.e2e.test.ts",
        'import "../../src/payments/index.ts";',
    ),
    (
        "a file is part of a cycle",
        "no-circular",
        "src/payments/domain/bad.ts",
        'import "./bad.ts";',
    ),
]


class TypeScriptProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.project = pathlib.Path(folder.name).resolve() / "project"
        shutil.copytree(PROFILE, cls.project, ignore=shutil.ignore_patterns("node_modules", "package-lock.json"))
        shutil.copytree(
            CORE / "scripts",
            cls.project / "scripts",
            ignore=shutil.ignore_patterns("tests", "__pycache__"),
            dirs_exist_ok=True,
        )
        status, output = cls.run_in_project("npm", "install", "--no-audit", "--no-fund")
        if status != 0:
            raise RuntimeError(f"npm install failed:\n{output}")

    @classmethod
    def run_in_project(cls, *command):
        result = subprocess.run(
            command, cwd=cls.project, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        return result.returncode, result.stdout

    def run_with_file(self, path, text, *command):
        """Adds the text to the file, or creates it, only while the command runs."""
        file = self.project / path
        before = file.read_text() if file.exists() else None
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text((before or "") + text + "\n")
        try:
            return self.run_in_project(*command)
        finally:
            if before is None:
                file.unlink()
            else:
                file.write_text(before)

    def test_the_reference_module_passes_the_fast_gates(self):
        status, output = self.run_in_project("npm", "run", "gates")
        self.assertEqual(status, 0, output)

    def test_the_architecture_gate_rejects_each_bad_import(self):
        for what, rule, path, text in BAD_IMPORTS:
            with self.subTest(what):
                status, output = self.run_with_file(path, text, "npm", "run", "arch")
                self.assertNotEqual(status, 0, output)
                self.assertIn(f"error {rule}: {path}", output)

    def test_the_architecture_gate_rejects_two_modules_that_need_each_other(self):
        orders = self.project / "src/orders"
        self.addCleanup(shutil.rmtree, orders)
        (orders / "adapters/outbound").mkdir(parents=True, exist_ok=True)
        (orders / "index.ts").write_text("export {};\n")
        (orders / "adapters/outbound/payments.ts").write_text('import "../../../payments/index.ts";\n')
        status, output = self.run_in_project("npm", "run", "arch")
        self.assertEqual(status, 0, output)
        path = "src/payments/adapters/outbound/orders.ts"
        status, output = self.run_with_file(path, 'import "../../../orders/index.ts";', "npm", "run", "arch")
        self.assertNotEqual(status, 0, output)
        self.assertIn("error no-cycle-between-modules: src/payments", output)

    def test_lint_rejects_a_built_in_that_reaches_outside(self):
        path = "src/payments/use-cases/bad.ts"
        text = 'export const bad = () => fetch("https://example.com");'
        status, output = self.run_with_file(path, text, "npm", "run", "lint")
        self.assertNotEqual(status, 0, output)
        self.assertIn("'fetch' is not defined", output)


if __name__ == "__main__":
    unittest.main()
