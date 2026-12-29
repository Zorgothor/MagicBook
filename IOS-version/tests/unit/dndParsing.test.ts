import { describe, expect, it } from "vitest";

import { parseFilterItems, parseOptionsMap } from "../../src/core/dndParsing";

describe("dndParsing", () => {
  it("разбирает filterItems с дополнительным кодом после скрипта", () => {
    const fragment =
      '<div>list</div><script>window.filterItems = ' +
      '{"2340":{"type":["8"],"quality":["2"],"attunement":["2"]},' +
      '"1":{"type":["8"],"quality":["1"],"attunement":["1"]}};\n' +
      '\t\tconsole.log("piece");\n\t</script>';
    const items = parseFilterItems(fragment);
    expect(items["2340"]).toEqual({
      type: ["8"],
      quality: ["2"],
      attunement: ["2"],
    });
    expect(items["1"]).toBeTruthy();
  });

  it("поддерживает filterItems без точки с запятой", () => {
    const fragment = `window.filterItems = {"70":{"size":["M"]}}</script>`;
    expect(parseFilterItems(fragment)).toEqual({ "70": { size: ["M"] } });
  });

  it("разбирает опции фильтров с одинарными и двойными кавычками", () => {
    const page =
      `<select name="type" data-list="[{&quot;list&quot;:[{&quot;value&quot;:&quot;8&quot;,&quot;title&quot;:&quot;Зелье&quot;}]}]"></select>` +
      `<select name="quality" data-list='[{"list":[{"value":"2","title":"Редкий"}]}]'></select>`;
    expect(parseOptionsMap(page, "type").byCode).toEqual({ "8": "Зелье" });
    expect(parseOptionsMap(page, "quality").byCode).toEqual({ "2": "Редкий" });
  });
});
