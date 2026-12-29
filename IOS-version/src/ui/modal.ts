/** Модальное окно (мобильная шторка снизу). */

import { h } from "./dom";
import { icon } from "./icons";

export interface Modal {
  close: () => void;
  body: HTMLElement;
}

export function openModal(
  title: string,
  opts: { footer?: Node[]; onClose?: () => void } = {},
): Modal {
  const backdrop = h("div", { class: "modal-backdrop" });
  const modal = h("div", { class: "modal", role: "dialog", "aria-modal": "true" });

  const head = h("div", { class: "modal__head" });
  head.append(h("div", { class: "modal__title", textContent: title }));
  const closeButton = h("button", { class: "modal__close", "aria-label": "Закрыть" });
  closeButton.append(icon("close", 18));
  head.append(closeButton);

  const body = h("div", { class: "modal__body" });
  modal.append(head, body);

  if (opts.footer && opts.footer.length) {
    const footer = h("div", { class: "modal__footer" });
    footer.append(...opts.footer);
    modal.append(footer);
  }

  backdrop.append(modal);

  let closed = false;
  const close = (): void => {
    if (closed) return;
    closed = true;
    backdrop.remove();
    document.removeEventListener("keydown", onKey);
    opts.onClose?.();
  };

  closeButton.addEventListener("click", close);
  backdrop.addEventListener("click", (event) => {
    // Закрываем только при клике по фону, а не по содержимому.
    if (event.target === backdrop) {
      close();
    }
  });
  const onKey = (event: KeyboardEvent): void => {
    if (event.key === "Escape") {
      close();
    }
  };
  document.addEventListener("keydown", onKey);

  document.body.append(backdrop);
  return { close, body };
}

/** Модальное окно ввода текста. */
export function promptModal(
  title: string,
  opts: { placeholder?: string; initial?: string; submitLabel?: string } = {},
): Promise<string | null> {
  return new Promise((resolve) => {
    const input = h("input", {
      class: "input",
      type: "text",
      placeholder: opts.placeholder ?? "",
    });
    input.value = opts.initial ?? "";
    const modal = openModal(title, {
      footer: [
        h("button", { class: "btn btn--ghost", textContent: "Отмена" }),
        h("button", { class: "btn", textContent: opts.submitLabel ?? "ОК" }),
      ],
    });
    modal.body.append(input);
    const [cancelButton, submitButton] = Array.from(
      modal.body.parentElement!.querySelectorAll<HTMLButtonElement>(
        ".modal__footer .btn",
      ),
    );
    const finish = (value: string | null): void => {
      modal.close();
      resolve(value);
    };
    cancelButton.addEventListener("click", () => finish(null));
    submitButton.addEventListener("click", () =>
      finish(input.value.trim() || null),
    );
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        finish(input.value.trim() || null);
      }
    });
    setTimeout(() => input.focus(), 50);
  });
}

/** Окно подтверждения с кнопками «Отмена» и «Подтвердить». */
export function confirmModal(
  title: string,
  message: string,
  confirmLabel: string,
  onConfirm: () => void,
  opts: { danger?: boolean } = {},
): Modal {
  const cancelButton = h("button", { class: "btn btn--ghost", textContent: "Отмена" });
  const confirmButton = h(
    "button",
    { class: opts.danger ? "btn btn--danger" : "btn", textContent: confirmLabel },
  );
  const modal = openModal(title, {
    footer: [cancelButton, confirmButton],
  });
  modal.body.append(h("p", { class: "desc__p", textContent: message }));
  cancelButton.addEventListener("click", () => modal.close());
  confirmButton.addEventListener("click", () => {
    modal.close();
    onConfirm();
  });
  return modal;
}
