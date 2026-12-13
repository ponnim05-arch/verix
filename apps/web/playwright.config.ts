import { defineConfig } from "@playwright/test";

// Chromium comes from the environment; do not run `playwright install` (see docs/DECISIONS.md D10).
const executablePath = process.env.PW_CHROMIUM ?? (process.env.CI ? undefined : "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome");

export default defineConfig({
  testDir: "tests/e2e",
  timeout: 60_000,
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: { baseURL: "http://localhost:5199", launchOptions: { executablePath, args: ["--no-sandbox"] }, viewport: { width: 1440, height: 900 } },
  webServer: { command: "npx vite --port 5199 --strictPort", url: "http://localhost:5199", reuseExistingServer: true, timeout: 60_000, env: { VITE_API_MODE: "mock" } },
});
