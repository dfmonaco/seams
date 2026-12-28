// Composition root for use case tests. WIRING=full builds the real adapters;
// anything else builds the fakes. Protected by CODEOWNERS.
//
// QuickPickle creates one world per scenario and passes it to every step.

import { QuickPickleWorld, setWorldConstructor } from "quickpickle";
import type { ProcessPaymentInterface } from "../../interfaces/inbound/process-payment-interface.ts";
import { fastWiring } from "./wiring/fast.ts";
import { fullWiring } from "./wiring/full.ts";
import type { Provider, Wiring } from "./wiring/wiring.ts";

export class PaymentsWorld extends QuickPickleWorld {
  private readonly wiring: Wiring = process.env.WIRING === "full" ? fullWiring() : fastWiring();
  /** How the payment provider behaves in this scenario. */
  provider: Provider = "working";
  orderId = "";
  result: Awaited<ReturnType<ProcessPaymentInterface["execute"]>> | undefined;

  get processPayment(): ProcessPaymentInterface {
    return this.wiring.processPayment(this.provider);
  }

  countCharges(orderId: string): Promise<number> {
    return this.wiring.countCharges(orderId);
  }
}

setWorldConstructor(PaymentsWorld);
