import { describe, expect, it } from "vitest";

import { blocksFromCreatureHtml, blocksFromHtml } from "../../src/core/description";
import { renderBlocks } from "../../src/ui/render";

describe("renderBlocks: параметры описаний", () => {
  it("ставит пробел после двоеточия и не делает значения жирными", () => {
    const blocks = blocksFromHtml(
      '<ul class="params">' +
        "<li><strong>Дистанция:</strong> 60 футов</li>" +
        "</ul>",
    );
    const root = renderBlocks(blocks);
    const param = root.querySelector(".desc__param");
    expect(param?.textContent).toBe("Дистанция: 60 футов");
    const bold = param?.querySelectorAll("strong") ?? [];
    expect(bold).toHaveLength(1);
    expect(bold[0].textContent).toBe("Дистанция:");
  });

  it("исправляет поля статблока существа: пробелы и жирные числа", () => {
    const blocks = blocksFromCreatureHtml(
      "<ul class='params'>" +
        "<li class=''><strong>Хиты</strong> <span>348</span></li>" +
        "<li class=''><strong>Скорость</strong> <strong>40 футов</strong></li>" +
        "</ul>",
    );
    const root = renderBlocks(blocks);
    const params = Array.from(root.querySelectorAll(".desc__param"));
    expect(params.map((p) => p.textContent)).toEqual([
      "Хиты 348",
      "Скорость 40 футов",
    ]);
    for (const param of params) {
      const bold = param.querySelectorAll("strong");
      expect(bold).toHaveLength(1);
      expect(bold[0].textContent).not.toContain("348");
      expect(bold[0].textContent).not.toContain("40");
    }
  });
});
