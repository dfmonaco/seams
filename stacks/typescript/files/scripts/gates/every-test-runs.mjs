// Vitest reporter: every test runs, and passes because it is right (docs/seams/gates.md).
// It looks at what happened, not at how the test was written, so there is no list of ways to
// skip one: anything that didn't run fails the run. Protected by CODEOWNERS.

/** The one exception: the real adapter's test calls a real service, so it waits for the merge lane. */
const REAL_ADAPTER_TEST = /(^|\/)adapters\/outbound\/(?!fake-)[^/]+\.test\.ts$/;

/** Vitest builds the reporter from this file's default export (see vitest.config.ts). */
export default function EveryTestRuns() {
  let isPartialRun = false;

  const mayWait = (file) => process.env.SEAMS_REAL !== "1" && REAL_ADAPTER_TEST.test(file);

  return {
    onInit(vitest) {
      // `vitest -t <name>` asks for a few tests while you work. The gates never use it.
      isPartialRun = Boolean(vitest.config.testNamePattern);
    },

    onTestRunEnd(files, _errors, reason) {
      // A failed run is already red, and a failed hook skips the tests after it.
      if (isPartialRun || reason !== "passed") return;

      const problems = files.flatMap((file) =>
        [...file.children.allTests()].flatMap((test) => {
          const name = `${file.relativeModuleId} > ${test.fullName}`;
          if (test.options.fails) return [`${name} (passes only when it fails)`];
          if (test.result().state === "passed" || mayWait(file.relativeModuleId)) return [];
          return [`${name} (didn't run)`];
        }),
      );
      if (problems.length === 0) return;

      console.error(
        [
          "Every test runs. Only the test of a real outbound adapter may wait for the merge lane (SEAMS_REAL=1).",
          ...problems.map((problem) => `  ${problem}`),
        ].join("\n"),
      );
      process.exitCode = 1;
    },
  };
}
