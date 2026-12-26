import { defineConfig } from "@playwright/test";
export default defineConfig({
  workers: 1,
  timeout: 70000,
  use: {
    actionTimeout: 8500,
    launchOptions: {
      executablePath: process.env.CHROME_BIN,
      args: ["--no-sandbox", "--disable-dev-shm-usage"],
    },
    viewport: { width: 1370, height: 930 },
  },
});
