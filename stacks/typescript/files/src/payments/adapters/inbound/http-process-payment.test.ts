// Inbound adapter test: a real request, a fake use case. It proves only the
// translation; the scenarios prove what the real use case answers.

import { describe, expect, it, vi } from "vitest";
import type { ProcessPaymentInterface } from "../../interfaces/inbound/process-payment-interface.ts";
import { httpProcessPayment } from "./http-process-payment.ts";

type Result = Awaited<ReturnType<ProcessPaymentInterface["execute"]>>;

const send = async (body: string, result: Result) => {
  const execute = vi.fn<ProcessPaymentInterface["execute"]>(() => Promise.resolve(result));
  const request = new Request("http://test/payments", { method: "POST", body });
  const response = await httpProcessPayment({ execute })(request);
  return { execute, response };
};

const payment = { orderId: "order-1", amount: { cents: 1000, currency: "usd" } };

describe("httpProcessPayment", () => {
  it("passes the payment on and answers 200", async () => {
    const { execute, response } = await send(JSON.stringify(payment), { ok: true });
    expect(execute).toHaveBeenCalledExactlyOnceWith(payment);
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ ok: true });
  });

  it.each([
    { reason: "invalid_amount", status: 422 },
    { reason: "declined", status: 402 },
    { reason: "unavailable", status: 503 },
    { reason: "unknown", status: 504 },
  ] as const)("answers $status when the result is $reason", async ({ reason, status }) => {
    const { response } = await send(JSON.stringify(payment), { ok: false, reason });
    expect(response.status).toBe(status);
    expect(await response.json()).toEqual({ ok: false, reason });
  });

  it.each([
    { what: "invalid JSON", body: "{" },
    { what: "a missing order", body: JSON.stringify({ amount: payment.amount }) },
    {
      what: "a fraction of a cent",
      body: JSON.stringify({ ...payment, amount: { cents: 10.5, currency: "usd" } }),
    },
  ])("answers 400 to $what, without asking the use case", async ({ body }) => {
    const { execute, response } = await send(body, { ok: true });
    expect(response.status).toBe(400);
    expect(execute).not.toHaveBeenCalled();
  });
});
