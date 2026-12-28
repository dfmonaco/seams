// The same contract suite as the Stripe adapter: it proves the fake is honest.

import { paymentGatewayContract } from "../../interfaces/outbound/payment-gateway.contract.ts";
import { createFakePaymentGateway } from "./fake-payment-gateway.ts";

const charged: string[] = [];

paymentGatewayContract("Fake", {
  working: () => createFakePaymentGateway({ charged }),
  declining: () => createFakePaymentGateway({ charged, fails: "declined" }),
  unavailable: () => createFakePaymentGateway({ charged, fails: "unavailable" }),
  silent: () => createFakePaymentGateway({ charged, fails: "unknown" }),
  countCharges: (orderId) => Promise.resolve(charged.filter((id) => id === orderId).length),
});
