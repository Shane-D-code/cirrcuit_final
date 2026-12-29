import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 2 : 1,
  reporter: process.env.CI ? "list" : "html",

  // Backend API is served by the running uvicorn process on port 8000.
  // Frontend dev server is served by Vite on port 5173.
  use: {
    baseURL: "http://localhost:5173",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    actionTimeout: 10000,
    navigationTimeout: 30000,
  },

  // Launch a real Chromium browser (headless by default; set HEADLESS=false to watch).
  projects: [
    {
      name: "chromium",
      use: devices["Desktop Chrome"],
    },
  ],

  // Start the dev servers if they are not already running.  The RC4.2 environment
  // expects the backend (uvicorn :8000) and frontend (vite :5173) to be running
  // already; these entries are a convenience for CI.
  webServer: [
    {
      command: "cd /Users/shantanu/Circuit/backend && .venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000",
      url: "http://127.0.0.1:8000/api/v1/health",
      timeout: 120000,
      reuseExistingServer: !process.env.CI,
    },
    {
      command: "cd /Users/shantanu/Circuit/frontend && npm run dev",
      url: "http://localhost:5173",
      timeout: 120000,
      reuseExistingServer: !process.env.CI,
    },
  ],

  // Chromium is downloaded to /tmp/pw-browsers by setup; point Playwright at it.
  ...(process.env.PLAYWRIGHT_BROWSERS_PATH
    ? {}
    : { use: { launchOptions: { executablePath: undefined } } }),
});
