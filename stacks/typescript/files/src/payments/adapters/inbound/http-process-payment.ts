// Inbound adapter: an HTTP request in, the module's result out as HTTP.
// It translates; it decides nothing.

import { z } from "zod";
import type { ProcessPaymentInterface } from "../../interfaces/inbound/process-payment-interface.ts";

const paymentRequest = z.object({
  orderId: z.string().min(1),
  amount: z.object({ cents: z.int(), currency: z.literal("usd") }),
});

const statusFor = { invalid_amount: 422, declined: 402, unavailable: 503, unknown: 504 };

export const httpProcessPayment =
  (processPayment: ProcessPaymentInterface) =>
  async (request: Request): Promise<Response> => {
    // Anything that isn't a payment request stops here, invalid JSON included.
    const input = paymentRequest.safeParse(await request.json().catch(() => null));
    if (!input.success) return Response.json({ ok: false }, { status: 400 });

    const result = await processPayment.execute(input.data);
    return Response.json(result, { status: result.ok ? 200 : statusFor[result.reason] });
  };
