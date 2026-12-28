// Two seams gates in one Vitest run: domain and adapter tests (*.test.ts) and use case
// tests (the feature files, run by QuickPickle). One run gives one coverage report and lets
// Stryker's Vitest runner mutate use cases through the scenarios. Protected by
// CODEOWNERS.
//
// Feature files get one Vitest project per module: QuickPickle's step definitions and World
// are global within a project, so separate projects keep one module's wiring from leaking into
// another's scenarios.
//
// WIRING=full (merge lane) makes each module's world connect real adapters instead of fakes.
import { globSync } from "node:fs";
import path from "node:path";
import { quickpickle } from "quickpickle";
import { configDefaults, defineConfig } from "vitest/config";

/** Longer than any QuickPickle default tag list, so no default survives the merge. */
const NO_TAGS = Array.from({ length: 10 }, () => "@seams-tags-never-change-how-a-scenario-runs");

// Relative to the working directory, not this file: Stryker runs tests in a sandbox copy.
const $lib = path.resolve("src/lib");

/** Modules that have feature files: src/lib/server/<module>/features/*.feature */
const modulesWithFeatures = [
  ...new Set(globSync("src/lib/server/*/features/*.feature").map((file) => file.split(path.sep)[3] ?? "")),
].filter((moduleName) => moduleName !== "");

const featureProjects = modulesWithFeatures.map((moduleName) => ({
  // No tag may skip, mark as todo, invert, soften or parallelize a scenario: every approved
  // scenario runs, one at a time. QuickPickle deep-merges its defaults index by index (an empty
  // list keeps "@skip"), so each list is overfilled with a tag that is never used.
  plugins: [
    quickpickle({
      todoTags: NO_TAGS,
      skipTags: NO_TAGS,
      failTags: NO_TAGS,
      softFailTags: NO_TAGS,
      concurrentTags: NO_TAGS,
      sequentialTags: NO_TAGS,
    }),
  ],
  resolve: { alias: { $lib } },
  test: {
    name: `features:${moduleName}`,
    include: [`src/lib/server/${moduleName}/features/*.feature`],
    setupFiles: globSync(`src/lib/server/${moduleName}/features/{support,steps}/**/*.ts`).sort(),
  },
}));

// Stryker sets this variable in the processes that run the tests. Characterization tests don't count
// for mutation: they are deleted when their slice is done, and the protection would go with them.
const temporaryTests = process.env.STRYKER_MUTATOR_WORKER ? ["**/*.characterization.test.ts"] : [];

// Every test runs, or the run fails. Stryker is left out: it runs only the tests that reach each mutant.
const reporters = process.env.STRYKER_MUTATOR_WORKER
  ? ["default"]
  : ["default", "./scripts/gates/every-test-runs.mjs"];

export default defineConfig({
  test: {
    reporters,
    // Test files run one at a time: adapter and use case tests share the test database.
    fileParallelism: false,
    projects: [
      {
        resolve: { alias: { $lib } },
        test: {
          name: "unit",
          include: ["src/**/*.test.ts", "scripts/**/*.test.ts"],
          exclude: [...configDefaults.exclude, ...temporaryTests],
        },
      },
      ...featureProjects,
    ],
    coverage: {
      provider: "v8",
      include: ["src/lib/server/**/*.ts"],
      exclude: ["**/*.test.ts", "**/*.contract.ts", "**/features/**"],
      reporter: ["lcovonly", "text-summary"],
      reportsDirectory: "coverage",
    },
  },
});
