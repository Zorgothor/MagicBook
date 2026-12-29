import { defineConfig, type Plugin } from "vite";
import { readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { resolve, join } from "node:path";

// Базовый путь публикации. По умолчанию — корень GitHub Pages репозитория
// (https://zorgothor.github.io/MagicBook/). Переопределяется переменной
// окружения BASE_PATH при размещении в другой подпапке.
const BASE = process.env.BASE_PATH || "/MagicBook/";
const APP_VERSION = "3.5.5";

/**
 * Генерирует precache-manifest.json (список статических файлов сборки) и
 * вписывает идентификатор сборки в service worker. Идентификатор меняется
 * при каждой сборке, поэтому браузер устанавливает новый service worker и
 * получает согласованный набор HTML/JS/CSS без смешивания версий.
 */
function precacheManifestPlugin(): Plugin {
  return {
    name: "magicbook-precache",
    apply: "build",
    closeBundle() {
      const outDir = resolve(__dirname, "dist");
      const files: string[] = [];
      const walk = (dir: string, rel: string): void => {
        for (const entry of readdirSync(dir)) {
          const full = join(dir, entry);
          const relPath = rel ? `${rel}/${entry}` : entry;
          if (statSync(full).isDirectory()) {
            walk(full, relPath);
          } else if (!relPath.endsWith("precache-manifest.json")) {
            files.push(relPath.split("\\").join("/"));
          }
        }
      };
      walk(outDir, "");

      const buildId = `${APP_VERSION}+${Date.now()}`;
      const manifest = {
        build: buildId,
        base: BASE,
        files: files.map((f) => BASE + f),
      };
      writeFileSync(
        join(outDir, "precache-manifest.json"),
        JSON.stringify(manifest, null, 2),
      );

      // Вписываем идентификатор сборки в sw.js (заглушка __BUILD_ID__).
      const swPath = join(outDir, "sw.js");
      try {
        const sw = readFileSync(swPath, "utf-8").replace(
          '"__BUILD_ID__"',
          JSON.stringify(buildId),
        );
        writeFileSync(swPath, sw);
      } catch (error) {
        console.warn("[magicbook-precache] не удалось обновить sw.js:", error);
      }
    },
  };
}

export default defineConfig({
  base: BASE,
  plugins: [precacheManifestPlugin()],
  build: {
    outDir: "dist",
    target: "es2020",
  },
  test: {
    environment: "jsdom",
    include: ["tests/unit/**/*.test.ts", "tests/integration/**/*.test.ts"],
    setupFiles: ["tests/setup.ts"],
  },
} as never);
