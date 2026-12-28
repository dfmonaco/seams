import { describe, expect, it } from "vitest";
import { isPositive, money } from "./money.ts";

describe("Amounts must be positive", () => {
  it("accepts one cent", () => {
    expect(isPositive(money(1))).toBe(true);
  });

  it.each([0, -1])("refuses %d cents", (cents) => {
    expect(isPositive(money(cents))).toBe(false);
  });
});
