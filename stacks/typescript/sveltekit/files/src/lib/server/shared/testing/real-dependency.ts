// Support for the full wiring gate: real-dependency runs (contract suites against real services, WIRING=full).
// They run only in the merge lane, which sets SEAMS_REAL=1. There, a missing credential is an
// error, never a silent skip: a merge lane that quietly runs nothing would pass on fakes alone.

/** Whether this run talks to real external services, and the credential it needs. */
export type RealDependency = { readonly enabled: boolean; readonly credential: string };

/**
 * Reads the switch and one credential for a real-dependency test.
 * Used by real adapter tests (`describe.runIf(provider.enabled)`) and the full wiring.
 *
 * @example
 * // SEAMS_REAL unset                      → { enabled: false, credential: "" }
 * // SEAMS_REAL=1, PROVIDER_API_KEY=abc      → { enabled: true, credential: "abc" }
 * // SEAMS_REAL=1, PROVIDER_API_KEY missing  → throws "SEAMS_REAL=1 needs PROVIDER_API_KEY"
 */
export function realDependency(
  credentialVariable: string,
  environment: NodeJS.ProcessEnv = process.env,
): RealDependency {
  const enabled = environment.SEAMS_REAL === "1";
  const credential = environment[credentialVariable] ?? "";
  // Fail loudly: in the merge lane a missing key must break the build, not skip the suite.
  if (enabled && credential === "") throw new Error(`SEAMS_REAL=1 needs ${credentialVariable}`);
  return { enabled, credential };
}
