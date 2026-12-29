/** Векторные иконки MagicBook (порт common/icons.py, сетка 24×24). */

export type IconName =
  | "book"
  | "gear"
  | "paw"
  | "diamond"
  | "map"
  | "close"
  | "back"
  | "plus"
  | "minus"
  | "trash"
  | "search"
  | "refresh"
  | "check"
  | "warning"
  | "arrow-right"
  | "swords"
  | "scroll"
  | "users"
  | "shield"
  | "heart"
  | "filter"
  | "pencil"
  | "copy"
  | "down"
  | "dot"
  | "menu"
  | "tab";

// Каждый значок — строка SVG-разметки внутри viewBox 0 0 24 24.
const ICONS: Record<IconName, string> = {
  book:
    '<path d="M4.2 5v14M19.8 5v14M4.2 5l6.8.8 1 1.6 1-1.6 6.8-.8M4.2 19l6.8.8 1 .8 1-.8 6.8-.8M12 6.6v14"/><path d="M6.6 9.2l3.2.35M14.2 9.55l3.2-.35M6.6 12.2l3.2.35M14.2 12.55l3.2-.35M6.6 15.2l3.2.35M14.2 15.55l3.2-.35"/>',
  gear:
    '<circle cx="12" cy="12" r="6.6"/><circle cx="12" cy="12" r="2.8"/><path d="M12 3.3v2M12 18.7v2M3.3 12h2M18.7 12h2M5.9 5.9l1.4 1.4M16.7 16.7l1.4 1.4M18.1 5.9l-1.4 1.4M7.3 16.7l-1.4 1.4"/>',
  paw: '<ellipse cx="12" cy="15.5" rx="4.2" ry="3.4"/><circle cx="7" cy="10" r="1.7"/><circle cx="12" cy="7.4" r="1.75"/><circle cx="17" cy="10" r="1.7"/><circle cx="12" cy="12.2" r="1.6"/>',
  diamond: '<path d="M12 4l6 8-6 8-6-8z"/>',
  map: '<path d="M3.8 6l5.4-1.6 5.6 1.6 5.4-1.6v13.6l-5.4 1.6-5.6-1.6-5.4 1.6z"/><path d="M9.2 4.4v13.6M14.8 6v13.6"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  trash: '<path d="M4.8 7h14.4M9.6 4.6h4.8M6.4 7l1 12.6 9.2 0 1-12.6"/><path d="M10.2 10.2l.4 6.2M13.8 10.2l-.4 6.2"/>',
  search: '<circle cx="10.6" cy="10.6" r="5.7"/><path d="M14.8 14.8l4.8 4.8"/>',
  refresh: '<path d="M12 5a7 7 0 1 1-6.3 4.2"/><path d="M12 5V2.6M12 5l2.4 2.4"/>',
  check: '<path d="M5 12.4l5 4.8 9.2-10.4"/>',
  warning: '<path d="M12 4l9 15.6H3z"/><path d="M12 9v5"/><circle cx="12" cy="17" r="0.9"/>',
  "arrow-right": '<path d="M4 12h15M14 7l5 5-5 5"/>',
  swords: '<path d="M5 19L19 5M5 5l14 14M7.4 16.6l2.2 2.2M14.4 18.8l2.2-2.2"/>',
  scroll: '<path d="M6 5.5h12v13H6zM6 5.5v13"/>',
  users: '<circle cx="9.2" cy="7.6" r="2.7"/><path d="M4.2 19.8a5 5 0 0 1 10 0"/><circle cx="16.4" cy="8.6" r="2.1"/><path d="M14.4 18a4 4 0 0 1 6 0"/>',
  shield: '<path d="M12 3.8l7.2 2.4-1 8-6.2 6-6.2-6-1-8z"/><path d="M12 8v6M9 11h6"/>',
  heart: '<path d="M12 19.2C5 14.5 3.8 9.8 6.2 7c1.9-2.2 4.6-1.2 5.8.7 1.2-1.9 3.9-2.9 5.8-.7 2.4 2.8 1.2 7.5-5.8 12.2z"/>',
  filter: '<path d="M4 5.2h16l-6 6.8v7l-4-2v-5z"/>',
  pencil: '<path d="M5 19l1.2-4.4L15.8 5l3.2 3.2-9.6 9.6z"/><path d="M13.8 7l3.2 3.2"/>',
  copy: '<path d="M9 4.5h9.5V15M5.5 8H15v11.5H5.5z"/>',
  down: '<path d="M5 9l7 7 7-7"/>',
  dot: '<circle cx="12" cy="12" r="4.5"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  tab: '<path d="M4 9h15l0.5 2v6H4z"/><path d="M19 11V6l-4-1-3 2v4"/>',
};

/** Возвращает SVG-элемент иконки (stroke-стиль, как в исходном приложении). */
export function icon(
  name: IconName,
  size = 18,
  color = "currentColor",
): SVGSVGElement {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", String(size));
  svg.setAttribute("height", String(size));
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", color);
  svg.setAttribute("stroke-width", "1.7");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.innerHTML = ICONS[name];
  return svg;
}

/** Возвращает строку разметки иконки (для встраивания). */
export function iconSvg(name: IconName): string {
  return (
    `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" ` +
    `stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">` +
    ICONS[name] +
    `</svg>`
  );
}
