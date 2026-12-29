import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 30_000,
  fullyParallel: false,
  retries: 0,
  use: {
    baseURL: "http://localhost:4173/MagicBook/",
    // Имитация iPhone: узкий экран, сенсорное управление.
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
    // Service Worker блокируем, чтобы не мешал E2E (офлайн-данные тестируем
    // через IndexedDB, а не через кэш SW).
    serviceWorkers: "block",
  },
  webServer: {
    command: "npm run dev -- --port 4173 --strictPort",
    url: "http://localhost:4173/MagicBook/",
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
});
