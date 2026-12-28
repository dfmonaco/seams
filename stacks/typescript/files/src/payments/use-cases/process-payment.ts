// Use case: the steps, in order. The domain decides.

import { isPositive } from "../domain/money.ts";
import type { ProcessPaymentInterface } from "../interfaces/inbound/process-payment-interface.ts";
import type { PaymentGateway } from "../interfaces/outbound/payment-gateway.ts";

export const createProcessPayment = (dependencies: {
  paymentGateway: PaymentGateway;
}): ProcessPaymentInterface => ({
  async execute({ orderId, amount }) {
    if (!isPositive(amount)) return { ok: false, reason: "invalid_amount" };
    return dependencies.paymentGateway.charge(orderId, amount);
  },
});
