// Domain: every way a charge can end. A refusal is a result, never an exception.

export type ChargeResult =
  | { ok: true }
  | {
      ok: false;
      /**
       * unavailable: the provider refused the call, so the card was not charged.
       * unknown: no answer came back, so the card may have been charged.
       */
      reason: "invalid_amount" | "declined" | "unavailable" | "unknown";
    };
