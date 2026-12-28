// Two seams gates in one Vitest run: domain and adapter tests (*.test.ts) and use case
// tests (the feature files, run by QuickPickle). One run gives one coverage report and lets
// Stryker's Vitest runner mutate use cases through the scenarios. Protected by
// CODEOWNERS.
//
// Feature files get one Vitest project per module: QuickPickle's step definitions and world are
// global within a project, so separate projects keep one module's wiring out of another's
// scenarios. WIRING=full (merge lane) makes each module's world connect real adapters.
import { globSync } from "node:fs";
import { quickpickle } from "quickpickle";
import { configDefaults, defineConfig } from "vitest/config";

/** Longer than any QuickPickle default tag list, so no default survives its index-by-index merge. */
const NO_TAGS = Array.from({ length: 10 }, () => "@seams-tags-never-change-how-a-scenario-runs");

/** Modules that have feature files: src/<module>/features/*.feature */
const modulesWithFeatures = [
  ...new Set(globSync("src/*/features/*.feature").map((file) => file.split(/[\\/]/)[1] ?? "")),
].filter((moduleName) => moduleName !== "");

const featureProjects = modulesWithFeatures.map((moduleName) => ({
  // No tag may skip, mark as todo, invert, soften or parallelize a scenario.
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
  test: {
    name: `features:${moduleName}`,
    include: [`src/${moduleName}/features/*.feature`],
    setupFiles: globSync(`src/${moduleName}/features/{support,steps}/**/*.ts`).sort(),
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
    projects: [
      {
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
      include: ["src/**/*.ts"],
      exclude: ["**/*.test.ts", "**/*.contract.ts", "**/features/**"],
      reporter: ["lcovonly", "text-summary"],
      reportsDirectory: "coverage",
    },
  },
});
