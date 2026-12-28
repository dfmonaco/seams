// Inbound interface: what the module offers. The process-payment use case
// implements it; inbound adapters and step definitions call it.

import type { ChargeResult } from "../../domain/charge-result.ts";
import type { Money } from "../../domain/money.ts";

export interface ProcessPaymentInterface {
  /** The same orderId twice, within a day: the card is charged once. */
  execute(input: { orderId: string; amount: Money }): Promise<ChargeResult>;
}
