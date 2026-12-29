/** Мини-помощник для построения DOM без фреймворка. */

export type Child = Node | string | number | null | undefined | false;

export function h<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  props: Record<string, unknown> = {},
  ...children: Child[]
): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value == null || value === false) continue;
    if (key === "class" || key === "className") {
      element.className = String(value);
    } else if (key === "style" && typeof value === "object") {
      Object.assign(element.style, value);
    } else if (key.startsWith("on") && typeof value === "function") {
      element.addEventListener(
        key.slice(2).toLowerCase(),
        value as EventListener,
      );
    } else if (key === "textContent") {
      element.textContent = String(value);
    } else if (key === "dataset") {
      Object.assign(element.dataset, value);
    } else if (key in element) {
      (element as unknown as Record<string, unknown>)[key] = value;
    } else {
      element.setAttribute(key, String(value));
    }
  }
  for (const child of children) {
    if (child == null || child === false) continue;
    element.append(
      child instanceof Node ? child : document.createTextNode(String(child)),
    );
  }
  return element;
}

export function clear(element: HTMLElement): void {
  element.replaceChildren();
}

/** Возвращает элемент по селектору с проверкой типа. */
export function query<T extends HTMLElement>(
  root: ParentNode,
  selector: string,
): T {
  const found = root.querySelector<T>(selector);
  if (!found) {
    throw new Error(`Не найден элемент: ${selector}`);
  }
  return found;
}

/** Книжный орнамент: линейка с ромбом и точками (как OrnamentView в Android). */
export function ornament(): HTMLElement {
  return h(
    "div",
    { class: "ornament", "aria-hidden": "true" },
    h("span", { class: "ornament__line" }),
    h("span", { class: "ornament__dot" }),
    h("span", { class: "ornament__diamond" }),
    h("span", { class: "ornament__dot" }),
    h("span", { class: "ornament__line" }),
  );
}

/** Заголовок-«бровь» (eyebrow) как в Android. */
export function eyebrow(text: string): HTMLElement {
  return h("p", { class: "eyebrow", textContent: text });
}

/** Заголовок раздела (Philosopher bold, accent-dark). */
export function sectionTitle(text: string, size: "lg" | "md" = "md"): HTMLElement {
  return h("h1", { class: `title title--${size}`, textContent: text });
}
