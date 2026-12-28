// Fake: a working stand-in for a payment provider. Listed in fakeable.json, and
// proven by the same contract suite as the Stripe adapter.

import type { PaymentGateway } from "../../interfaces/outbound/payment-gateway.ts";

export const createFakePaymentGateway = (
  options: {
    /** It fails when the test asks, the way the real provider fails. */
    fails?: "declined" | "unavailable" | "unknown";
    /** The orders charged so far. Share it to keep charging at the same "provider". */
    charged?: string[];
  } = {},
): PaymentGateway => {
  const { fails, charged = [] } = options;

  return {
    charge(orderId) {
      if (fails && fails !== "unknown") return Promise.resolve({ ok: false, reason: fails });
      if (!charged.includes(orderId)) charged.push(orderId); // the same order twice, charged once
      if (fails) return Promise.resolve({ ok: false, reason: fails }); // charged, but the answer got lost
      return Promise.resolve({ ok: true });
    },
  };
};
