import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: 'e2e',
  fullyParallel: true,
  // Each test runs its own server and browser page.
  workers: 4,
  timeout: 30_000,
  reporter: 'list',
  // Edge is the same engine as WebView2, which shows the installed app.
  use: { channel: 'msedge', locale: 'vi-VN', viewport: { width: 1200, height: 760 } },
})
