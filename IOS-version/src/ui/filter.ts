/** Выпадающий фильтр каталога (одиночный выбор, «Все» — без фильтра). */

import { h } from "./dom";

export function filterSelect(
  options: string[],
  placeholder: string,
  onChange: (value: string) => void,
): HTMLSelectElement {
  const select = h("select", { class: "select", "aria-label": placeholder });
  select.append(h("option", { value: "", textContent: placeholder }));
  for (const option of options) {
    select.append(h("option", { value: option, textContent: option }));
  }
  select.addEventListener("change", () => onChange(select.value));
  return select;
}

/** Собирает строку фильтров из нескольких выпадающих списков. */
export function filterBar(
  selects: { options: string[]; placeholder: string; onChange: (v: string) => void }[],
): HTMLElement {
  const bar = h("div", { class: "filter-bar" });
  for (const spec of selects) {
    bar.append(filterSelect(spec.options, spec.placeholder, spec.onChange));
  }
  return bar;
}
