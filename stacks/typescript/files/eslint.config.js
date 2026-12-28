// seams lint gate. Protected by CODEOWNERS.
import js from "@eslint/js";
import tseslint from "typescript-eslint";
import vitest from "@vitest/eslint-plugin";
import comments from "@eslint-community/eslint-plugin-eslint-comments/configs";
import prettier from "eslint-config-prettier";
import globals from "globals";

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

export default tseslint.config(
  {
    ignores: [
      "coverage/",
      "reports/",
      "node_modules/",
      ".stryker-tmp/",
      "playwright-report/",
      "test-results/",
    ],
  },
  js.configs.recommended,
  ...tseslint.configs.strictTypeChecked,
  comments.recommended,
  {
    languageOptions: {
      parserOptions: {
        projectService: { allowDefaultProject: ["scripts/gates/*.mjs"] },
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: {
      // Every disable comment needs a written reason.
      "@eslint-community/eslint-comments/require-description": "error",
      "@eslint-community/eslint-comments/no-unlimited-disable": "error",
      "@typescript-eslint/ban-ts-comment": ["error", { "ts-expect-error": "allow-with-description" }],
      complexity: ["warn", 10],
      "no-restricted-syntax": ["error", NO_INHERITANCE],
      "no-restricted-properties": ["error", ...NO_MODULE_MOCKS],
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
    },
  },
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
    // Domain and use case tests use listed fakes, never a mocking library.
    files: ["src/*/{domain,use-cases,interfaces,features}/**/*.ts"],
    rules: {
      "no-restricted-properties": ["error", ...NO_MODULE_MOCKS, ...NO_SPIES],
    },
  },
  {
    // Only the language itself: a name that is not imported, declared or part of JavaScript fails, such
    // as fetch, process or setTimeout. To allow one more, add it to ONLY_CONVERT.
    files: ["src/*/{domain,use-cases,interfaces}/**/*.ts"],
    ignores: ["**/*.test.ts", "**/*.contract.ts"],
    languageOptions: {
      globals: ONLY_CONVERT,
      parserOptions: { lib: ["es2023"] }, // without it, the browser's classes count as known names
    },
    rules: {
      "no-undef": "error",
      "no-restricted-syntax": ["error", NO_INHERITANCE, ...NO_CLOCK_OR_RANDOMNESS],
    },
  },
  { files: ["**/*.js", "**/*.cjs", "**/*.mjs"], extends: [tseslint.configs.disableTypeChecked] },
  { files: ["**/*.cjs"], languageOptions: { sourceType: "commonjs", globals: globals.node } },
  { files: ["**/*.mjs"], languageOptions: { globals: globals.node } },
  prettier,
);
