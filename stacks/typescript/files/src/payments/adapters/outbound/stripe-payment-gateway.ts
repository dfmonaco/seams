// Outbound adapter: the module's words out as a Stripe request, and Stripe's
// answers and failures back as the module's results.

import type { PaymentGateway } from "../../interfaces/outbound/payment-gateway.ts";

const TIME_LIMIT_MS = 10_000;

export const createStripePaymentGateway = (stripe: {
  secretKey: string;
  paymentMethod?: string;
  /** How the request travels. The contract suite passes one that loses the answer. */
  send?: typeof fetch;
}): PaymentGateway => {
  const { secretKey, paymentMethod = "pm_card_visa", send = fetch } = stripe;

  return {
    async charge(orderId, amount) {
      let badRequest: number;
      try {
        const response = await send("https://api.stripe.com/v1/payment_intents", {
          method: "POST",
          headers: {
            Authorization: `Bearer ${secretKey}`,
            // The same order twice, charged once: Stripe keeps the key for a day.
            "Idempotency-Key": orderId,
          },
          body: new URLSearchParams({
            amount: String(amount.cents),
            currency: amount.currency,
            payment_method: paymentMethod,
            confirm: "true",
            "metadata[orderId]": orderId,
            "automatic_payment_methods[enabled]": "true",
            "automatic_payment_methods[allow_redirects]": "never",
          }),
          signal: AbortSignal.timeout(TIME_LIMIT_MS), // never wait forever
        });

        if (response.ok) {
          const intent = (await response.json()) as { status: string };
          return intent.status === "succeeded" ? { ok: true } : { ok: false, reason: "declined" };
        }
        if (response.status === 402) return { ok: false, reason: "declined" };
        if (response.status === 429) return { ok: false, reason: "unavailable" }; // refused, so not charged
        if (response.status >= 500) return { ok: false, reason: "unknown" };
        badRequest = response.status;
      } catch {
        return { ok: false, reason: "unknown" }; // no answer: it may have been charged
      }
      throw new Error(`Stripe can't read the request: ${String(badRequest)}`); // a bug, not a refusal
    },
  };
};
