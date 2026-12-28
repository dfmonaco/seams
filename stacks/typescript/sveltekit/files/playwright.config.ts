// seams end-to-end gate: one end-to-end test per journey in journeys.yml, through the UI only
// (the conventions gate keeps the two in step; the architecture gate forbids tests/e2e from importing src/).
// Protected by CODEOWNERS.
//
// Everything real: the built app (and a worker, if the app has one) run against the
// test database, with real external services in the merge lane (SEAMS_REAL=1). One retry for flakes, then
// the failure blocks (gate catalogue).
import { existsSync, readdirSync } from "node:fs";
import { defineConfig } from "@playwright/test";

const externalUrl = process.env.E2E_BASE_URL;
const hasJourneys =
  existsSync("tests/e2e") && readdirSync("tests/e2e").some((fileName) => fileName.endsWith(".e2e.test.ts"));

const appEnvironment = {
  DATABASE_URL: process.env.TEST_DATABASE_URL ?? "postgres://app:app@localhost:5432/app_test",
  // Add the switches your adapters read, e.g. a real or fake provider depending on SEAMS_REAL.
};

export default defineConfig({
  testDir: "tests/e2e",
  testMatch: "**/*.e2e.test.ts",
  // CI retries the whole merge lane once, so no per-test retry there (fail, retry once, block).
  retries: process.env.CI ? 0 : 1,
  use: { baseURL: externalUrl ?? "http://localhost:3000" },
  projects: [{ name: "chromium", use: { browserName: "chromium" } }],
  // Start the app (and worker) only when there is something to test and no external URL.
  // Never reuse a running server: it would use the development database, not the test one.
  ...(externalUrl || !hasJourneys
    ? {}
    : {
        webServer: [
          {
            command: "npm run build && npm run preview -- --port 3000 --strictPort",
            url: "http://localhost:3000",
            timeout: 180_000, // the build runs first
            reuseExistingServer: false,
            env: appEnvironment,
          },
          // A worker process, if the app has one: { command: "npm run worker", wait: { stdout: /worker started/ }, env: appEnvironment },
        ],
      }),
});
