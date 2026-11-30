import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./browser",
  timeout: 240_000,
  expect: { timeout: 45_000 },
  workers: 1,
  reporter: [["list"], ["html", { open: "never", outputFolder: "report" }]],
  use: {
    baseURL: process.env.ANVAYA_WEB || "http://localhost:3001",
    viewport: { width: 1280, height: 860 },
    screenshot: "on",
    video: "retain-on-failure",
    launchOptions: {
      args: ["--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"],
    },
    permissions: ["microphone"],
  },
});
