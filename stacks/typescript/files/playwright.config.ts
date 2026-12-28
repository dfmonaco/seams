// seams end-to-end gate: one end-to-end test per journey in journeys.yml, through the UI only.
import { existsSync, readdirSync } from "node:fs";
import { defineConfig } from "@playwright/test";

const externalUrl = process.env.E2E_BASE_URL;
const hasJourneys =
  existsSync("tests/e2e") && readdirSync("tests/e2e").some((f) => f.endsWith(".e2e.test.ts"));

export default defineConfig({
  testDir: "tests/e2e",
  testMatch: "**/*.e2e.test.ts",
  retries: 1,
  use: { baseURL: externalUrl ?? "http://localhost:3000" },
  // Start the app locally only when there is something to test and no external URL.
  ...(externalUrl || !hasJourneys
    ? {}
    : { webServer: { command: "npm start", url: "http://localhost:3000", reuseExistingServer: true } }),
});
