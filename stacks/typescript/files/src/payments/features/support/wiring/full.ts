// Full wiring: the real adapters in test mode, before merge. It only builds real
// adapters: it never wraps one, replaces its answers or imports a fake.

import { createProcessPayment } from "../../../use-cases/process-payment.ts";
import { countStripeCharges, stripeTestGateways } from "../stripe-test-mode.ts";
import type { Wiring } from "./wiring.ts";

export const fullWiring = (): Wiring => ({
  processPayment: (provider) => createProcessPayment({ paymentGateway: stripeTestGateways[provider]() }),
  countCharges: countStripeCharges,
});
