/** Общие HTML-хелперы (декодирование сущностей, снятие тегов). */

let textarea: HTMLTextAreaElement | null = null;

/** Декодирует HTML-сущности. Вне браузера (нет document) возвращает как есть. */
export function unescape(value: string): string {
  if (typeof document === "undefined") {
    return value;
  }
  if (textarea === null) {
    textarea = document.createElement("textarea");
  }
  textarea.innerHTML = value;
  return textarea.value;
}

/** Снимает теги и декодирует сущности, приводя к одной строке. */
export function stripTags(value: unknown): string {
  return unescape(String(value ?? "").replace(/<[^>]+>/g, " ")).trim();
}
