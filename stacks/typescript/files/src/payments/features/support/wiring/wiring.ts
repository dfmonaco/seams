import type { ProcessPaymentInterface } from "../../../interfaces/inbound/process-payment-interface.ts";

/** The ways a payment provider can behave; the contract suite proves each one. */
export type Provider = "working" | "declining" | "unavailable" | "silent";

/** What a scenario can reach: the inbound interface, and what the provider charged. */
export interface Wiring {
  processPayment(provider: Provider): ProcessPaymentInterface;
  countCharges(orderId: string): Promise<number>;
}
