/** Выпадающие фильтры каталога: одиночный select и общий multi-select. */

import { h } from "./dom";
import { icon } from "./icons";
import { openModal } from "./modal";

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

export interface MultiFilterSpec {
  label: string;
  options: string[];
  selected: Set<string>;
  onChange: (selected: Set<string>) => void;
  display?: (value: string) => string;
}

const ALL_LABEL = "Все";

function selectionLabel(spec: MultiFilterSpec): string {
  const display = spec.display ?? ((value: string) => value);
  if (spec.selected.size === 0) return ALL_LABEL;
  if (spec.selected.size === 1) {
    const value = Array.from(spec.selected)[0];
    const text = display(value);
    return text.length > 12 ? `${text.slice(0, 11)}…` : text;
  }
  return `Выбрано: ${spec.selected.size}`;
}

/** Кнопка фильтра с множественным выбором значений (как FilterButton Android). */
export function multiFilter(spec: MultiFilterSpec): HTMLButtonElement {
  const display = spec.display ?? ((value: string) => value);
  const button = h("button", {
    class: "btn--chip filter-chip",
    "aria-label": spec.label,
  });
  const update = (): void => {
    button.textContent = selectionLabel(spec);
    button.classList.toggle("is-active", spec.selected.size > 0);
  };
  update();
  button.addEventListener("click", () => {
    const modal = openModal(spec.label);
    const rows = new Map<string, HTMLButtonElement>();
    const refreshRows = (): void => {
      for (const [option, row] of rows) {
        const active = spec.selected.has(option);
        row.classList.toggle("is-active", active);
        const mark = row.querySelector<HTMLElement>(".filter-option__mark");
        if (mark) {
          mark.replaceChildren();
          if (active) mark.append(icon("check", 16));
        }
      }
    };
    for (const option of spec.options) {
      const row = h("button", { class: "card filter-option" });
      const main = h("div", { class: "card__main" });
      main.append(h("div", { class: "card__title", textContent: display(option) }));
      const mark = h("div", { class: "card__meta filter-option__mark" });
      row.append(main, mark);
      row.addEventListener("click", () => {
        if (spec.selected.has(option)) spec.selected.delete(option);
        else spec.selected.add(option);
        refreshRows();
        update();
        spec.onChange(spec.selected);
      });
      rows.set(option, row);
      modal.body.append(row);
    }
    refreshRows();
    const clearButton = h("button", {
      class: "btn btn--secondary",
      textContent: "Сбросить",
    });
    clearButton.addEventListener("click", () => {
      spec.selected.clear();
      refreshRows();
      update();
      spec.onChange(spec.selected);
    });
    const doneButton = h("button", { class: "btn", textContent: "Готово" });
    doneButton.addEventListener("click", () => modal.close("user"));
    const footer = h("div", { class: "modal__footer" }, clearButton, doneButton);
    modal.body.parentElement!.append(footer);
  });
  return button;
}

/** Панель фильтров в стиле Android: подпись сверху + кнопка «Все» / значения. */
export function multiFilterBar(specs: MultiFilterSpec[]): HTMLElement {
  const bar = h("div", { class: "filter-bar filter-bar--columns" });
  for (const spec of specs) {
    const column = h("div", { class: "filter-column" });
    column.append(
      h("p", { class: "eyebrow filter-caption", textContent: spec.label }),
      multiFilter(spec),
    );
    bar.append(column);
  }
  return bar;
}

/** Одиночная строка «Сбросить / Обновить» под панелью фильтров. */
export function filterMeta(onReset: () => void, onRefresh: () => void): HTMLElement {
  const meta = h("div", { class: "filter-meta" });
  const reset = h("button", {
    class: "btn--chip",
    textContent: "Сбросить",
  });
  reset.addEventListener("click", onReset);
  const refresh = h("button", {
    class: "btn--chip",
    textContent: "Обновить",
  });
  refresh.addEventListener("click", onRefresh);
  meta.append(reset, refresh);
  return meta;
}
