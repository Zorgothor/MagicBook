/** Рендер блоков описания в DOM с интерактивными костями и ссылками. */

import {
  rollDiceDetails,
  splitDiceRuns,
  type Block,
  type Run,
} from "../core/description";
import { h } from "./dom";

export interface LinkHandlers {
  onCreature?: (path: string, name?: string) => void;
  onSpell?: (path: string, name?: string) => void;
  onItem?: (id: string, name?: string) => void;
  onBestiary?: (href: string, name?: string) => void;
}

export function renderBlocks(
  blocks: Block[],
  handlers: LinkHandlers = {},
): HTMLElement {
  const root = h("div", { class: "desc" });
  for (const block of blocks) {
    root.append(renderBlock(block, handlers));
  }
  return root;
}

function renderBlock(block: Block, handlers: LinkHandlers): HTMLElement {
  switch (block.type) {
    case "head":
      return h("p", { class: "desc__head" }, ...renderRuns(block.runs, handlers));
    case "param": {
      const element = h("p", { class: "desc__param" });
      element.append(...renderRuns(block.label, handlers));
      if (block.label.length && block.value.length) {
        element.append(document.createTextNode(" "));
      }
      // Значения параметров всегда обычным начертанием: в HTML dnd.su
      // некоторые значения (например «Скорость 40 футов») обёрнуты в <strong>,
      // из-за чего числа ошибочно выглядели жирными.
      element.append(
        ...renderRuns(
          block.value.map((run) => ({ ...run, bold: false })),
          handlers,
        ),
      );
      return element;
    }
    case "p":
      return h("p", { class: "desc__p" }, ...renderRuns(block.runs, handlers));
    case "h":
      return h("h3", { class: "desc__h", textContent: block.text });
    case "list": {
      const ul = h("ul", { class: "desc__list" });
      for (const item of block.items) {
        ul.append(h("li", {}, ...renderRuns(item, handlers)));
      }
      return ul;
    }
    case "table": {
      const table = h("table", { class: "desc__table" });
      block.rows.forEach((row, index) => {
        const tr = h("tr");
        for (const cell of row) {
          const tag = block.header && index === 0 ? "th" : "td";
          tr.append(h(tag, { textContent: cell }));
        }
        table.append(tr);
      });
      return table;
    }
  }
}

function renderRuns(runs: Run[], handlers: LinkHandlers): Node[] {
  const nodes: Node[] = [];
  for (const run of splitDiceRuns(runs)) {
    nodes.push(...renderRun(run, handlers));
  }
  return nodes;
}

function renderRun(run: Run, handlers: LinkHandlers): Node[] {
  if (run.dice) {
    return [renderDice(run)];
  }

  let handler: ((value: string, name?: string) => void) | undefined;
  let value = "";
  if (run.creature && handlers.onCreature) {
    handler = handlers.onCreature;
    value = run.creature;
  } else if (run.spell && handlers.onSpell) {
    handler = handlers.onSpell;
    value = run.spell;
  } else if (run.item && handlers.onItem) {
    handler = handlers.onItem;
    value = run.item;
  } else if (run.bestiary && handlers.onBestiary) {
    handler = handlers.onBestiary;
    value = run.bestiary;
  }

  const styled = styledText(run);
  if (handler) {
    const link = h("a", {
      class: "link",
      href: "#",
      style: { color: "#7c2a24", textDecoration: "underline" },
    });
    link.append(styled);
    link.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      handler(value, run.text.trim());
    });
    return [link];
  }
  return [styled];
}

function renderDice(run: Run): HTMLElement {
  const original = run.text;
  const span = h("span", { class: "dice", textContent: original });
  span.addEventListener("click", () => {
    const result = rollDiceDetails(run.dice ?? null);
    span.textContent = `${original} → ${result.total}`;
    span.classList.toggle("is-critical", result.critical);
  });
  return span;
}

function styledText(run: Run): Node {
  const wrap = (node: Node): Node => {
    if (run.sup) node = h("sup", {}, node);
    if (run.italic) node = h("em", {}, node);
    if (run.bold) node = h("strong", {}, node);
    return node;
  };

  const parts = run.text.split("\n");
  if (parts.length === 1) {
    return wrap(document.createTextNode(run.text));
  }
  const fragment = document.createDocumentFragment();
  parts.forEach((part, index) => {
    if (index > 0) {
      fragment.append(document.createElement("br"));
    }
    if (part) {
      fragment.append(wrap(document.createTextNode(part)));
    }
  });
  return fragment;
}
