// Outbound adapter test: the contract suite on the real adapter, against Stripe
// test mode. It runs in the merge lane (SEAMS_REAL=1) and is skipped otherwise.

import { describe } from "vitest";
import { countStripeCharges, stripeTestGateways } from "../../features/support/stripe-test-mode.ts";
import { paymentGatewayContract } from "../../interfaces/outbound/payment-gateway.contract.ts";

describe.runIf(process.env.SEAMS_REAL === "1")("in Stripe test mode", () => {
  paymentGatewayContract("Stripe", { ...stripeTestGateways, countCharges: countStripeCharges });
});
