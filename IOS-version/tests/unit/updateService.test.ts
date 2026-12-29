import { describe, expect, it } from "vitest";

import {
  isNewerVersion,
  parseRelease,
  parseVersion,
  releaseNotes,
} from "../../src/net/updateService";

describe("updateService (порт UpdateService.java)", () => {
  it("сравнивает версии", () => {
    expect(parseVersion("v3.5.5")).toEqual([3, 5, 5]);
    expect(parseVersion("3.5")).toEqual([3, 5, 0]);
    expect(isNewerVersion("3.5.5", "v3.6.0")).toBe(true);
    expect(isNewerVersion("3.5.5", "v3.5.5")).toBe(false);
    expect(isNewerVersion("3.5.5", "v3.5.4")).toBe(false);
  });

  it("обязательные поля релиза и release notes", () => {
    const release = parseRelease(
      JSON.stringify({
        tag_name: "v4.0.0",
        name: "4.0.0",
        body: "Кратко\n<!-- app-summary-end -->\nПодробности",
        html_url: "https://github.com/Zorgothor/MagicBook/releases/tag/v4.0.0",
        assets: [
          {
            name: "MagicBook.apk",
            browser_download_url: "https://example.test/MagicBook.apk",
          },
        ],
      }),
    );
    expect(release?.version).toBe("4.0.0");
    expect(releaseNotes(release?.body)).toBe("Кратко");
    expect(release?.assets).toHaveLength(1);
    expect(parseRelease("{}")).toBeNull();
  });
});
