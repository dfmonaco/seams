// Domain: an amount of money. Imports nothing.

export interface Money {
  /** Whole cents. */
  readonly cents: number;
  readonly currency: "usd";
}

export const money = (cents: number): Money => ({ cents, currency: "usd" });

/** Rule: amounts must be positive. */
export const isPositive = (amount: Money): boolean => amount.cents > 0;
