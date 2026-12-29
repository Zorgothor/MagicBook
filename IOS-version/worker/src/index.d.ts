/** Декларации типов для Cloudflare Worker (plain JS). */

export const ALLOWED_HOSTS: Set<string>;
export const ALLOWED_PREFIXES: string[];
export const UPSTREAM_TIMEOUT_MS: number;
export const DEFAULT_ALLOWED_ORIGIN: string;
export function corsHeaders(origin?: string): Record<string, string>;

export function createRateLimiter(opts?: {
  windowMs?: number;
  maxRequests?: number;
  now?: () => number;
}): (ip: string) => boolean;

export function parseTarget(pathname: string): {
  host: string;
  path: string;
} | null;

export function isAllowed(host: string, path: string): boolean;

export interface HandlerDeps {
  fetchImpl?: (input: string, init?: RequestInit) => Promise<Response>;
  cachesImpl?: {
    default: {
      match(request: Request): Promise<Response | undefined>;
      put(request: Request, response: Response): Promise<void>;
    };
  };
  setTimeoutImpl?: (fn: () => void, ms: number) => unknown;
  clearTimeoutImpl?: (id: unknown) => void;
  rateLimit?: { windowMs?: number; maxRequests?: number };
  allowedOrigin?: string | null;
}

export function createHandler(deps?: HandlerDeps): (
  request: Request,
  env: unknown,
  ctx: { waitUntil: (promise: Promise<unknown>) => unknown },
) => Promise<Response>;

declare const workerDefault: {
  fetch: (request: Request, env: unknown, ctx: unknown) => Promise<Response>;
};
export default workerDefault;
