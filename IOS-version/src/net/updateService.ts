/** Проверка стабильных релизов MagicBook на GitHub (порт UpdateService.java). */

export const UPDATE_API_URL =
  "https://api.github.com/repos/Zorgothor/MagicBook/releases/latest";
export const SUMMARY_MARKER = "<!-- app-summary-end -->";

export interface UpdateAsset {
  name: string;
  url: string;
}

export interface UpdateRelease {
  tag: string;
  version: string;
  name: string;
  body: string;
  htmlUrl: string;
  assets: UpdateAsset[];
}

export function releaseNotes(body: unknown): string {
  let text = String(body ?? "").trim();
  const marker = text.indexOf(SUMMARY_MARKER);
  if (marker >= 0) text = text.slice(0, marker).trim();
  return text;
}

export function parseVersion(value: unknown): number[] | null {
  let text = String(value ?? "").trim();
  if (text.startsWith("v") || text.startsWith("V")) text = text.slice(1);
  if (!text) return null;
  const parts = text.split(".");
  if (parts.length < 1 || parts.length > 3) return null;
  const result = [0, 0, 0];
  for (let i = 0; i < parts.length; i++) {
    if (!/^\d+$/.test(parts[i])) return null;
    const number = parseInt(parts[i], 10);
    if (!Number.isFinite(number)) return null;
    result[i] = number;
  }
  return result;
}

export function isNewerVersion(current: unknown, latest: unknown): boolean {
  const currentVersion = parseVersion(current);
  const latestVersion = parseVersion(latest);
  if (!currentVersion || !latestVersion) return false;
  for (let i = 0; i < 3; i++) {
    if (latestVersion[i] !== currentVersion[i]) {
      return latestVersion[i] > currentVersion[i];
    }
  }
  return false;
}

export function parseRelease(text: string): UpdateRelease | null {
  let root: Record<string, unknown>;
  try {
    root = JSON.parse(text) as Record<string, unknown>;
  } catch {
    return null;
  }
  if (root.draft || root.prerelease) return null;
  const tag = String(root.tag_name ?? "").trim();
  const version = parseVersion(tag);
  const htmlUrl = String(root.html_url ?? "").trim();
  if (
    !version ||
    !htmlUrl.startsWith("https://github.com/Zorgothor/MagicBook/releases/")
  ) {
    return null;
  }
  const assets: UpdateAsset[] = [];
  for (const raw of Array.isArray(root.assets) ? root.assets : []) {
    if (!raw || typeof raw !== "object") continue;
    const item = raw as Record<string, unknown>;
    const name = String(item.name ?? "").trim();
    const url = String(item.browser_download_url ?? "").trim();
    if (name && url) assets.push({ name, url });
  }
  const versionText =
    tag.startsWith("v") || tag.startsWith("V") ? tag.slice(1) : tag;
  return {
    tag,
    version: versionText,
    name: String(root.name ?? tag).trim(),
    body: String(root.body ?? ""),
    htmlUrl,
    assets,
  };
}

export async function fetchLatestRelease(
  timeoutSeconds = 6,
): Promise<UpdateRelease | null> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutSeconds * 1000);
  try {
    const response = await fetch(UPDATE_API_URL, {
      headers: {
        Accept: "application/vnd.github+json",
      },
      signal: controller.signal,
    });
    if (!response.ok) return null;
    return parseRelease(await response.text());
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}
