// Contract suite: the approved spec of what the module needs from a payment
// provider. Every adapter runs it, the fake included. Protected by CODEOWNERS.

import { describe, expect, it } from "vitest";
import type { ChargeResult } from "../../domain/charge-result.ts";
import { money } from "../../domain/money.ts";
import type { PaymentGateway } from "./payment-gateway.ts";

const newOrderId = (): string => `order-${crypto.randomUUID()}`;
const charge = (gateway: PaymentGateway, orderId: string): Promise<ChargeResult> =>
  gateway.charge(orderId, money(1000));

export const paymentGatewayContract = (
  name: string,
  build: {
    working: () => PaymentGateway;
    declining: () => PaymentGateway;
    /** The provider refuses the call before doing anything. */
    unavailable: () => PaymentGateway;
    /** The provider does the work, and its answer gets lost. */
    silent: () => PaymentGateway;
    /** Asks the provider, not the adapter. */
    countCharges: (orderId: string) => Promise<number>;
  },
): void => {
  describe(`PaymentGateway: ${name}`, () => {
    it("charges a positive amount", async () => {
      const orderId = newOrderId();
      expect(await charge(build.working(), orderId)).toEqual({ ok: true });
      expect(await build.countCharges(orderId)).toBe(1);
    });

    it("charges the same order only once", async () => {
      const orderId = newOrderId();
      await charge(build.working(), orderId);
      expect(await charge(build.working(), orderId)).toEqual({ ok: true });
      expect(await build.countCharges(orderId)).toBe(1);
    });

    it("reports a declined charge as declined", async () => {
      const orderId = newOrderId();
      expect(await charge(build.declining(), orderId)).toEqual({ ok: false, reason: "declined" });
      expect(await build.countCharges(orderId)).toBe(0);
    });

    it("reports a provider that refuses the call as unavailable", async () => {
      const orderId = newOrderId();
      expect(await charge(build.unavailable(), orderId)).toEqual({ ok: false, reason: "unavailable" });
      expect(await build.countCharges(orderId)).toBe(0);
    });

    it("reports a lost answer as unknown", async () => {
      expect(await charge(build.silent(), newOrderId())).toEqual({ ok: false, reason: "unknown" });
    });

    it("charges once when the order is asked again after a lost answer", async () => {
      const orderId = newOrderId();
      await charge(build.silent(), orderId);
      expect(await build.countCharges(orderId)).toBe(1); // charged, though the answer got lost
      expect(await charge(build.working(), orderId)).toEqual({ ok: true });
      expect(await build.countCharges(orderId)).toBe(1);
    });
  });
};
