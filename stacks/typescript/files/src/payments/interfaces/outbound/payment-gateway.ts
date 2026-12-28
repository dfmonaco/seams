// Outbound interface: what the module needs, in its own words. Every adapter,
// the fake included, passes payment-gateway.contract.ts.

import type { ChargeResult } from "../../domain/charge-result.ts";
import type { Money } from "../../domain/money.ts";

export interface PaymentGateway {
  /**
   * The same orderId twice, within a day: the card is charged once.
   * A refusal or a lost answer is a result, never an exception.
   */
  charge(orderId: string, amount: Money): Promise<ChargeResult>;
}
