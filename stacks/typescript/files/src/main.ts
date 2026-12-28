// Composition root: the one place that builds the adapters and connects them.

import { createServer } from "node:http";
import { text } from "node:stream/consumers";
import { httpProcessPayment } from "./payments/adapters/inbound/http-process-payment.ts";
import { createStripePaymentGateway } from "./payments/adapters/outbound/stripe-payment-gateway.ts";
import { createProcessPayment } from "./payments/use-cases/process-payment.ts";

const secretKey = process.env.STRIPE_SECRET_KEY;
if (!secretKey) throw new Error("STRIPE_SECRET_KEY is required");

const paymentGateway = createStripePaymentGateway({ secretKey });
const processPayment = createProcessPayment({ paymentGateway });
const handlers: Record<string, (request: Request) => Promise<Response>> = {
  "POST /payments": httpProcessPayment(processPayment),
};

// The entry point: it only forwards each request to an inbound adapter.
createServer((req, res) => {
  const handle = handlers[`${req.method ?? ""} ${req.url ?? ""}`];
  const answer = async (): Promise<Response> =>
    handle
      ? handle(new Request(`http://localhost${req.url ?? ""}`, { method: "POST", body: await text(req) }))
      : new Response(null, { status: 404 });

  answer()
    .catch((error: unknown) => {
      console.error(error);
      return new Response(null, { status: 500 });
    })
    .then(async (response) => {
      res.writeHead(response.status, Object.fromEntries(response.headers)).end(await response.text());
    })
    .catch(console.error);
}).listen(Number(process.env.PORT ?? 3000));
