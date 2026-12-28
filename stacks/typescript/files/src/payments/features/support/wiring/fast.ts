// Fast wiring: external services faked, on every push. The only file besides a
// fake's own test that may import a fake.

import { createFakePaymentGateway } from "../../../adapters/outbound/fake-payment-gateway.ts";
import { createProcessPayment } from "../../../use-cases/process-payment.ts";
import type { Wiring } from "./wiring.ts";

const failure = { declining: "declined", unavailable: "unavailable", silent: "unknown" } as const;

export const fastWiring = (): Wiring => {
  const charged: string[] = [];
  return {
    processPayment: (provider) =>
      createProcessPayment({
        paymentGateway: createFakePaymentGateway(
          provider === "working" ? { charged } : { charged, fails: failure[provider] },
        ),
      }),
    countCharges: (orderId) => Promise.resolve(charged.filter((id) => id === orderId).length),
  };
};
