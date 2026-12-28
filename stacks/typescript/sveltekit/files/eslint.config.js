// seams lint gate. Protected by CODEOWNERS.
// Ratchet: strictTypeChecked and complexity apply to every folder in src/lib/server/, except the
// legacy ones that notModules in seams.json lists. Legacy code gets the recommended rules plus the
// escape-hatch rules.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import js from "@eslint/js";
import tseslint from "typescript-eslint";
import svelte from "eslint-plugin-svelte";
import vitest from "@vitest/eslint-plugin";
import comments from "@eslint-community/eslint-plugin-eslint-comments/configs";
import prettier from "eslint-config-prettier";
import globals from "globals";
import svelteConfig from "./svelte.config.js";

const { notModules } = JSON.parse(readFileSync(path.join(import.meta.dirname, "seams.json"), "utf8"));
/** Every folder in src/lib/server/, except the ones that seams.json lists as not modules. */
const SERVER_FOLDER = path.join(import.meta.dirname, "src/lib/server");
const MODULES = !existsSync(SERVER_FOLDER)
  ? []
  : readdirSync(SERVER_FOLDER, { withFileTypes: true })
      .filter((entry) => entry.isDirectory() && !notModules.includes(entry.name))
      .map((entry) => entry.name);
/** New shared code is held to the module rules from day one. */
const SHARED_FILES = ["src/lib/server/shared/**/*.ts"];
const moduleFiles = [...MODULES.map((moduleName) => `src/lib/server/${moduleName}/**/*.ts`), ...SHARED_FILES];
const moduleLayerFiles = (layers) =>
  MODULES.flatMap((moduleName) => layers.map((layer) => `src/lib/server/${moduleName}/${layer}/**/*.ts`));

/** Prefer composition over inheritance. QuickPickle asks for a world that extends its own. */
const NO_INHERITANCE = {
  selector:
    ":matches(ClassDeclaration, ClassExpression)[superClass]:not([superClass.name=/(Error|^QuickPickleWorld)$/])",
  message: "Compose with a function that returns an object; only errors extend a class.",
};

/** Vitest exports the same object under both names. */
const VITEST_NAMES = ["vi", "vitest"];

/** A module is never replaced: use a fake listed in fakeable.json. */
const NO_MODULE_MOCKS = ["mock", "doMock"].flatMap((property) =>
  VITEST_NAMES.map((object) => ({
    object,
    property,
    message: "Use a fake listed in fakeable.json, never a replaced module.",
  })),
);

/** Domain and use case tests use listed fakes, never a mocking library. */
const NO_SPIES = VITEST_NAMES.map((object) => ({
  object,
  property: "spyOn",
  message: "Use a fake listed in fakeable.json, not a spy.",
}));

/** The common ways to read the clock or a random value. Rarer ones are left to the review. */
const NO_CLOCK_OR_RANDOMNESS = [
  "NewExpression[callee.name='Date'][arguments.length=0]",
  "MemberExpression[object.name='Date'][property.name='now']",
  "MemberExpression[object.name='Math'][property.name='random']",
].map((selector) => ({
  selector,
  message: "Get the time and random values through an outbound interface.",
}));

/** Names from outside the language that only turn one value into another. */
const ONLY_CONVERT = {
  TextDecoder: "readonly",
  TextEncoder: "readonly",
  URL: "readonly",
  URLSearchParams: "readonly",
};

/** Takes back the browser and Node.js names that the rest of the app may use. */
const NO_HOST_GLOBALS = Object.fromEntries(
  Object.keys({ ...globals.browser, ...globals.node }).map((name) => [name, "off"]),
);

export default tseslint.config(
  {
    ignores: [
      ".svelte-kit/",
      "build/",
      "coverage/",
      "reports/",
      "node_modules/",
      ".stryker-tmp/",
      "playwright-report/",
      "test-results/",
    ],
  },
  js.configs.recommended,
  ...tseslint.configs.recommendedTypeChecked,
  ...svelte.configs.recommended,
  comments.recommended,
  {
    languageOptions: {
      globals: { ...globals.browser, ...globals.node },
      parserOptions: {
        projectService: { allowDefaultProject: ["scripts/gates/*.mjs"] },
        tsconfigRootDir: import.meta.dirname,
        extraFileExtensions: [".svelte"],
      },
    },
    rules: {
      // Escape hatches, everywhere: every disable comment needs a written reason.
      "@eslint-community/eslint-comments/require-description": "error",
      "@eslint-community/eslint-comments/no-unlimited-disable": "error",
      "@typescript-eslint/ban-ts-comment": ["error", { "ts-expect-error": "allow-with-description" }],
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
    },
  },
  {
    // Legacy relaxations (existing apps only): rules from recommendedTypeChecked that legacy
    // code fails at adoption, each with its count. Migrated modules get them back through
    // strictTypeChecked below. Never add a rule here; remove them as legacy shrinks.
    rules: {},
  },
  {
    files: ["**/*.svelte", "**/*.svelte.ts"],
    languageOptions: { parserOptions: { parser: tseslint.parser, svelteConfig } },
  },
  ...(moduleFiles.length === 0
    ? []
    : [
        ...tseslint.configs.strictTypeChecked.map((config) => ({ ...config, files: moduleFiles })),
        {
          // Type-aware rules must see the same strict flags as tsc (noUncheckedIndexedAccess...),
          // or rules like no-unnecessary-condition contradict the strict type check.
          files: moduleFiles,
          languageOptions: {
            parserOptions: { projectService: false, project: ["./tsconfig.strict.json"] },
          },
          rules: {
            complexity: ["warn", 10],
            "no-restricted-syntax": ["error", NO_INHERITANCE],
            "no-restricted-properties": ["error", ...NO_MODULE_MOCKS],
          },
        },
        ...(MODULES.length === 0
          ? []
          : [
              {
                // Domain and use case tests use listed fakes, never a mocking library.
                files: moduleLayerFiles(["domain", "use-cases", "interfaces", "features"]),
                rules: {
                  "no-restricted-properties": ["error", ...NO_MODULE_MOCKS, ...NO_SPIES],
                },
              },
              {
                // Only the language itself: a name that is not imported, declared or part of JavaScript fails, such
                // as fetch, process or setTimeout. To allow one more, add it to ONLY_CONVERT.
                files: moduleLayerFiles(["domain", "use-cases", "interfaces"]),
                ignores: ["**/*.test.ts", "**/*.contract.ts"],
                languageOptions: {
                  globals: { ...NO_HOST_GLOBALS, ...ONLY_CONVERT },
                  parserOptions: { lib: ["es2023"] }, // without it, the browser's classes count as known names
                },
                rules: {
                  "no-undef": "error",
                  "no-restricted-syntax": ["error", NO_INHERITANCE, ...NO_CLOCK_OR_RANDOMNESS],
                },
              },
            ]),
      ]),
  {
    files: ["**/*.test.ts", "**/*.contract.ts", "**/features/**/*.ts"],
    plugins: { vitest },
    rules: {
      "vitest/no-disabled-tests": "error",
      "vitest/no-focused-tests": "error",
    },
  },
  {
    // QuickPickle runs every scenario (tags can't skip it, see vitest.config.ts); a step or hook
    // calling the test context's skip() would still leave the use case tests green without running it.
    files: ["**/features/**/*.ts"],
    rules: {
      "no-restricted-syntax": [
        "error",
        NO_INHERITANCE,
        {
          // Both context.skip() and context["skip"]().
          selector:
            "CallExpression[callee.property.name='skip'], CallExpression[callee.property.value='skip']",
          message: "Scenarios are never skipped; fix the scenario or ask the human.",
        },
      ],
    },
  },
  {
    files: ["**/*.js", "**/*.cjs", "**/*.mjs", "*.config.ts"],
    extends: [tseslint.configs.disableTypeChecked],
  },
  {
    files: ["**/*.cjs"],
    languageOptions: { sourceType: "commonjs", globals: globals.node },
    rules: { "@typescript-eslint/no-require-imports": "off" },
  },
  prettier,
  ...svelte.configs.prettier,
);
