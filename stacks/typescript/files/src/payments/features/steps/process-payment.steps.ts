// Step definitions: one more inbound adapter. Each step calls the inbound
// interface, and can't tell what sits behind it.

import { Given, Then, When } from "quickpickle";
import { expect } from "vitest";
import type { PaymentsWorld } from "../support/world.ts";

const pay = (world: PaymentsWorld, cents: number) =>
  world.processPayment.execute({ orderId: world.orderId, amount: { cents, currency: "usd" } });

Given("a pending order", (world: PaymentsWorld) => {
  world.orderId = `order-${crypto.randomUUID()}`;
});

Given("the customer paid {int}", async (world: PaymentsWorld, cents: number) => {
  expect(await pay(world, cents)).toEqual({ ok: true });
});

Given("the customer's card will be declined", (world: PaymentsWorld) => {
  world.provider = "declining";
});

Given("the payment provider is unavailable", (world: PaymentsWorld) => {
  world.provider = "unavailable";
});

Given("the payment provider's answer will get lost", (world: PaymentsWorld) => {
  world.provider = "silent";
});

When("the customer pays {int}", async (world: PaymentsWorld, cents: number) => {
  world.result = await pay(world, cents);
});

Then("the payment is accepted", (world: PaymentsWorld) => {
  expect(world.result).toEqual({ ok: true });
});

Then("the payment is rejected because the amount is invalid", (world: PaymentsWorld) => {
  expect(world.result).toEqual({ ok: false, reason: "invalid_amount" });
});

Then("the payment is rejected because the card was declined", (world: PaymentsWorld) => {
  expect(world.result).toEqual({ ok: false, reason: "declined" });
});

Then("the payment is rejected because the provider is unavailable", (world: PaymentsWorld) => {
  expect(world.result).toEqual({ ok: false, reason: "unavailable" });
});

Then("it is unknown whether the payment went through", (world: PaymentsWorld) => {
  expect(world.result).toEqual({ ok: false, reason: "unknown" });
});

Then("the order was charged once", async (world: PaymentsWorld) => {
  expect(await world.countCharges(world.orderId)).toBe(1);
});

Then("the order was not charged", async (world: PaymentsWorld) => {
  expect(await world.countCharges(world.orderId)).toBe(0);
});
