// The real Stripe adapter against Stripe test mode, once for each way the
// provider can behave. Used by the adapter's test and by the full wiring.
// Protected by CODEOWNERS.

import { createStripePaymentGateway } from "../../adapters/outbound/stripe-payment-gateway.ts";

const secretKey = (): string => {
  const key = process.env.STRIPE_TEST_KEY;
  if (!key) throw new Error("Running against Stripe test mode needs STRIPE_TEST_KEY");
  return key;
};

/** Stripe can't be overloaded on request, so its refusal (429) is played here. */
const refuseTheCall: typeof fetch = () => Promise.resolve(Response.json({}, { status: 429 }));

/** The request reaches Stripe, which does the work; the answer never comes back. */
const loseTheAnswer: typeof fetch = async (url, options) => {
  await fetch(url, options);
  throw new TypeError("fetch failed");
};

export const stripeTestGateways = {
  working: () => createStripePaymentGateway({ secretKey: secretKey() }),
  declining: () =>
    createStripePaymentGateway({ secretKey: secretKey(), paymentMethod: "pm_card_chargeDeclined" }),
  unavailable: () => createStripePaymentGateway({ secretKey: secretKey(), send: refuseTheCall }),
  silent: () => createStripePaymentGateway({ secretKey: secretKey(), send: loseTheAnswer }),
};

/** Asks Stripe, not the adapter, how many times an order was charged. */
export const countStripeCharges = async (orderId: string): Promise<number> => {
  const response = await fetch("https://api.stripe.com/v1/payment_intents?limit=100", {
    headers: { Authorization: `Bearer ${secretKey()}` },
    signal: AbortSignal.timeout(10_000), // never wait forever
  });
  if (!response.ok) throw new Error(`Stripe answered ${String(response.status)}`);
  const { data } = (await response.json()) as { data: { status: string; metadata: { orderId?: string } }[] };
  return data.filter((intent) => intent.status === "succeeded" && intent.metadata.orderId === orderId).length;
};
