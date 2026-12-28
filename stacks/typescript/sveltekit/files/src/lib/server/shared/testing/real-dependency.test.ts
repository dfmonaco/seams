import { describe, expect, it } from "vitest";
import { realDependency } from "./real-dependency.ts";

describe("realDependency", () => {
  it("is disabled outside the merge lane", () => {
    expect(realDependency("PROVIDER_API_KEY", {})).toEqual({ enabled: false, credential: "" });
  });

  it("is enabled with its credential in the merge lane", () => {
    expect(realDependency("PROVIDER_API_KEY", { SEAMS_REAL: "1", PROVIDER_API_KEY: "abc" })).toEqual({
      enabled: true,
      credential: "abc",
    });
  });

  it("fails instead of skipping when the merge lane has no credential", () => {
    expect(() => realDependency("PROVIDER_API_KEY", { SEAMS_REAL: "1" })).toThrow(
      "SEAMS_REAL=1 needs PROVIDER_API_KEY",
    );
  });
});
