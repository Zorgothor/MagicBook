// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";

import { download, resolveDndUrl } from "../../src/net/net";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("resolveDndUrl", () => {
  it("строит URL прокси вида GATEWAY/host/path", () => {
    expect(resolveDndUrl("https://dnd.su/spells/", "https://proxy.test")).toBe(
      "https://proxy.test/dnd.su/spells/",
    );
    expect(
      resolveDndUrl("https://5e14.dnd.su/bestiary/70-manes/", "https://proxy.test"),
    ).toBe("https://proxy.test/5e14.dnd.su/bestiary/70-manes/");
  });

  it("сохраняет query-строку", () => {
    expect(
      resolveDndUrl("https://dnd.su/bestiary/?search=dragon", "https://proxy.test"),
    ).toBe("https://proxy.test/dnd.su/bestiary/?search=dragon");
  });

  it("убирает лишний слэш у шлюза", () => {
    expect(resolveDndUrl("https://dnd.su/spells/", "https://proxy.test/")).toBe(
      "https://proxy.test/dnd.su/spells/",
    );
  });

  it("возвращает исходный URL без шлюза", () => {
    expect(resolveDndUrl("https://dnd.su/spells/", "")).toBe("https://dnd.su/spells/");
  });
});

describe("download", () => {
  it("возвращает текст страницы (utf-8)", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("Привет, <b>мир</b>!", { status: 200 })),
    );
    const text = await download("https://dnd.su/spells/", 5);
    expect(text).toBe("Привет, <b>мир</b>!");
  });

  it("бросает ошибку при HTTP-статусе ошибки", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("not found", { status: 404 })),
    );
    await expect(download("https://dnd.su/spells/unknown/", 5)).rejects.toThrow(
      "HTTP 404",
    );
  });

  it("бросает ошибку при сетевом сбое", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("Failed to fetch");
      }),
    );
    await expect(download("https://dnd.su/spells/", 5)).rejects.toThrow();
  });

  it("прерывается по таймауту", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        (_url: string, init: RequestInit) =>
          new Promise((_resolve, reject) => {
            init.signal?.addEventListener("abort", () =>
              reject(new Error("AbortError")),
            );
          }),
      ),
    );
    await expect(download("https://dnd.su/spells/", 0.02)).rejects.toThrow(
      "AbortError",
    );
  });
});
