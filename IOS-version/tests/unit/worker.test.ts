// @vitest-environment node
import { describe, expect, it } from "vitest";

import {
  ALLOWED_HOSTS,
  DEFAULT_ALLOWED_ORIGIN,
  createHandler,
  createRateLimiter,
  isAllowed,
  parseTarget,
} from "../../worker/src/index.js";

type FetchFn = (url: string, init?: RequestInit) => Promise<Response>;

function mockFetch(handler: FetchFn): { fn: FetchFn; calls: { url: string; init: RequestInit }[] } {
  const calls: { url: string; init: RequestInit }[] = [];
  const fn = async (url: string, init: RequestInit = {}) => {
    calls.push({ url, init });
    return handler(url, init);
  };
  return { fn, calls };
}

function mockCaches(): { default: { match: (r: Request) => Promise<Response | undefined>; put: (r: Request, res: Response) => Promise<void> } } {
  const store = new Map<string, Response>();
  return {
    default: {
      async match(request: Request) {
        return store.get(request.url);
      },
      async put(request: Request, response: Response) {
        store.set(request.url, response.clone());
      },
    },
  };
}

const ctx = {
  waitUntil: (promise: Promise<unknown>) => promise,
};

function request(path: string, method = "GET"): Request {
  return new Request(`https://proxy.test${path}`, {
    method,
    headers: { "CF-Connecting-IP": "1.2.3.4" },
  });
}

describe("parseTarget / isAllowed", () => {
  it("разбирает хост и путь", () => {
    expect(parseTarget("/dnd.su/spells/")).toEqual({ host: "dnd.su", path: "/spells/" });
    expect(parseTarget("/5e14.dnd.su/bestiary/70-manes/")).toEqual({
      host: "5e14.dnd.su",
      path: "/bestiary/70-manes/",
    });
    expect(parseTarget("/dnd.su")).toBeNull();
  });

  it("пропускает только разрешённые хосты и префиксы", () => {
    expect(ALLOWED_HOSTS.has("dnd.su")).toBe(true);
    expect(ALLOWED_HOSTS.has("evil.com")).toBe(false);

    expect(isAllowed("dnd.su", "/spells/")).toBe(true);
    expect(isAllowed("dnd.su", "/piece/spells/index-list/")).toBe(true);
    expect(isAllowed("dnd.su", "/bestiary/")).toBe(true);
    expect(isAllowed("dnd.su", "/items/")).toBe(true);
    expect(isAllowed("dnd.su", "/homebrew/bestiary/1-x/")).toBe(true);

    expect(isAllowed("evil.com", "/spells/")).toBe(false);
    expect(isAllowed("dnd.su", "/admin/")).toBe(false);
    expect(isAllowed("dnd.su", "/etc/passwd")).toBe(false);
    expect(isAllowed("dnd.su", "/spells/../../etc/passwd")).toBe(false);
  });
});

describe("Worker handler", () => {
  it("отвечает на OPTIONS с CORS-заголовками для разрешённого origin", async () => {
    const handler = createHandler({ fetchImpl: async () => new Response(), cachesImpl: mockCaches() });
    const res = await handler(request("/dnd.su/spells/", "OPTIONS"), {}, ctx);
    expect(res.status).toBe(204);
    expect(res.headers.get("Access-Control-Allow-Origin")).toBe(DEFAULT_ALLOWED_ORIGIN);
  });

  it("уважает ALLOWED_ORIGIN из env", async () => {
    const handler = createHandler({ fetchImpl: async () => new Response(), cachesImpl: mockCaches() });
    const res = await handler(
      request("/dnd.su/spells/", "OPTIONS"),
      { ALLOWED_ORIGIN: "https://example.com" },
      ctx,
    );
    expect(res.headers.get("Access-Control-Allow-Origin")).toBe("https://example.com");
  });

  it("отклоняет методы кроме GET", async () => {
    const handler = createHandler({ fetchImpl: async () => new Response(), cachesImpl: mockCaches() });
    const res = await handler(request("/dnd.su/spells/", "POST"), {}, ctx);
    expect(res.status).toBe(405);
  });

  it("отклоняет запрещённые хосты и пути без обращения к upstream", async () => {
    const { fn, calls } = mockFetch(async () => new Response("ok"));
    const handler = createHandler({ fetchImpl: fn, cachesImpl: mockCaches() });

    expect((await handler(request("/evil.com/spells/"), {}, ctx)).status).toBe(403);
    expect((await handler(request("/dnd.su/admin/"), {}, ctx)).status).toBe(403);
    expect(calls).toHaveLength(0);
  });

  it("не является открытым прокси: отклоняет произвольный URL в пути", async () => {
    const { fn, calls } = mockFetch(async () => new Response("ok"));
    const handler = createHandler({ fetchImpl: fn, cachesImpl: mockCaches() });
    // Попытка передать полный URL внутри сегмента пути.
    const res = await handler(
      new Request("https://proxy.test/dnd.su/https%3A%2F%2Fevil.com%2F", { method: "GET" }),
      {},
      ctx,
    );
    expect(res.status).toBe(403);
    expect(calls).toHaveLength(0);
  });

  it("обращается к dnd.su и возвращает тело без изменений с CORS", async () => {
    const html = '<script>window.LIST = {"cards":[{"title":"Огненный шар"}]}</script>';
    const { fn, calls } = mockFetch(async () =>
      new Response(html, { status: 200, headers: { "content-type": "text/html; charset=UTF-8" } }),
    );
    const handler = createHandler({ fetchImpl: fn, cachesImpl: mockCaches() });

    const res = await handler(request("/dnd.su/spells/"), {}, ctx);
    expect(calls).toHaveLength(1);
    expect(calls[0].url).toBe("https://dnd.su/spells/");
    expect(res.status).toBe(200);
    expect(await res.text()).toBe(html);
    expect(res.headers.get("Access-Control-Allow-Origin")).toBe(DEFAULT_ALLOWED_ORIGIN);
    expect(res.headers.get("content-type")).toContain("text/html");
  });

  it("проксирует 5e14.dnd.su для существ", async () => {
    const { fn, calls } = mockFetch(async () => new Response("statblock"));
    const handler = createHandler({ fetchImpl: fn, cachesImpl: mockCaches() });
    await handler(request("/5e14.dnd.su/bestiary/70-manes/"), {}, ctx);
    expect(calls[0].url).toBe("https://5e14.dnd.su/bestiary/70-manes/");
  });

  it("пробрасывает query-строку", async () => {
    const { fn, calls } = mockFetch(async () => new Response("list"));
    const handler = createHandler({ fetchImpl: fn, cachesImpl: mockCaches() });
    await handler(
      new Request("https://proxy.test/dnd.su/bestiary/?search=dragon", { method: "GET" }),
      {},
      ctx,
    );
    expect(calls[0].url).toBe("https://dnd.su/bestiary/?search=dragon");
  });

  it("передаёт ошибку upstream (404) без подмены", async () => {
    const { fn } = mockFetch(async () => new Response("not found", { status: 404 }));
    const handler = createHandler({ fetchImpl: fn, cachesImpl: mockCaches() });
    const res = await handler(request("/dnd.su/spells/unknown/"), {}, ctx);
    expect(res.status).toBe(404);
    expect(res.headers.get("Access-Control-Allow-Origin")).toBe(DEFAULT_ALLOWED_ORIGIN);
  });

  it("возвращает 502 при ошибке upstream", async () => {
    const { fn } = mockFetch(async () => {
      throw new Error("network down");
    });
    const handler = createHandler({ fetchImpl: fn, cachesImpl: mockCaches() });
    const res = await handler(request("/dnd.su/spells/"), {}, ctx);
    expect(res.status).toBe(502);
  });

  it("возвращает 504 при таймауте", async () => {
    const { fn } = mockFetch(async (_url, init) => {
      if (init?.signal?.aborted) {
        throw new Error("aborted");
      }
      return new Response("slow");
    });
    const handler = createHandler({
      fetchImpl: fn,
      cachesImpl: mockCaches(),
      setTimeoutImpl: (cb: () => void) => {
        cb();
        return 0;
      },
      clearTimeoutImpl: () => {},
    });
    const res = await handler(request("/dnd.su/spells/"), {}, ctx);
    expect(res.status).toBe(504);
  });

  it("ограничивает частоту запросов", async () => {
    const { fn } = mockFetch(async () => new Response("ok"));
    const handler = createHandler({
      fetchImpl: fn,
      cachesImpl: mockCaches(),
      rateLimit: { maxRequests: 3, windowMs: 60_000 },
    });
    await handler(request("/dnd.su/spells/"), {}, ctx);
    await handler(request("/dnd.su/spells/"), {}, ctx);
    await handler(request("/dnd.su/spells/"), {}, ctx);
    const res = await handler(request("/dnd.su/spells/"), {}, ctx);
    expect(res.status).toBe(429);
  });

  it("кэширует успешный ответ и отдаёт его повторно", async () => {
    const { fn, calls } = mockFetch(async () => new Response("data", { status: 200 }));
    const cachesImpl = mockCaches();
    const handler = createHandler({ fetchImpl: fn, cachesImpl });

    await handler(request("/dnd.su/spells/"), {}, ctx);
    expect(calls).toHaveLength(1);

    const res = await handler(request("/dnd.su/spells/"), {}, ctx);
    expect(res.status).toBe(200);
    expect(await res.text()).toBe("data");
    expect(calls).toHaveLength(1); // к upstream повторно не обращались
  });
});

describe("createRateLimiter", () => {
  it("сбрасывает счётчик после окна", () => {
    let current = 0;
    const limiter = createRateLimiter({ maxRequests: 1, windowMs: 1000, now: () => current });
    expect(limiter("ip")).toBe(false);
    expect(limiter("ip")).toBe(true);
    current = 2000; // окно истекло
    expect(limiter("ip")).toBe(false);
  });
});
