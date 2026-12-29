/** Модальное окно (мобильная шторка снизу). */

import { h } from "./dom";
import { icon } from "./icons";

export type ModalCloseReason = "user" | "programmatic";

export interface Modal {
  close: (reason?: ModalCloseReason) => void;
  body: HTMLElement;
  setTitle: (title: string) => void;
}

export interface ModalOptions {
  footer?: Node[];
  onClose?: (reason: ModalCloseReason) => void;
  /** «full» — полноэкранная шторка с фиксированным верхом (поиск, списки). */
  layout?: "sheet" | "full";
}

// ---------- Стек открытых модальных окон ----------

interface OpenModalEntry {
  token: object;
  close: (reason?: ModalCloseReason) => void;
}

const modalStack: OpenModalEntry[] = [];

export function hasOpenModals(): boolean {
  return modalStack.length > 0;
}

/** Закрывает только верхнее открытое модальное окно (как Back в Android). */
export function closeTopModal(reason: ModalCloseReason = "user"): boolean {
  const top = modalStack[modalStack.length - 1];
  if (!top) return false;
  top.close(reason);
  return true;
}

// ---------- Мобильная клавиатура / visualViewport ----------

let viewportBound = false;

/** Синхронизирует fixed-слой с видимой областью iOS Safari (над клавиатурой). */
export function syncModalViewport(): void {
  if (typeof window === "undefined") return;
  const root = document.documentElement;
  const vv = window.visualViewport;
  if (vv) {
    root.style.setProperty("--modal-vv-height", `${vv.height}px`);
    root.style.setProperty("--modal-vv-width", `${vv.width}px`);
    root.style.setProperty("--modal-vv-top", `${vv.offsetTop}px`);
    root.style.setProperty("--modal-vv-left", `${vv.offsetLeft}px`);
  } else {
    root.style.setProperty("--modal-vv-height", `${window.innerHeight}px`);
    root.style.setProperty("--modal-vv-width", `${window.innerWidth}px`);
    root.style.setProperty("--modal-vv-top", "0px");
    root.style.setProperty("--modal-vv-left", "0px");
  }
}

function bindViewport(): void {
  if (viewportBound || typeof window === "undefined") return;
  viewportBound = true;
  syncModalViewport();
  const vv = window.visualViewport;
  if (vv) {
    vv.addEventListener("resize", syncModalViewport);
    vv.addEventListener("scroll", syncModalViewport);
  }
  window.addEventListener("resize", syncModalViewport);
  window.addEventListener("orientationchange", syncModalViewport);
}

export function openModal(title: string, opts: ModalOptions = {}): Modal {
  bindViewport();
  syncModalViewport();

  const full = opts.layout === "full";
  const backdrop = h("div", {
    class: `modal-backdrop${full ? " modal-backdrop--full" : ""}`,
  });
  const modal = h("div", {
    class: `modal${full ? " modal--full" : ""}`,
    role: "dialog",
    "aria-modal": "true",
  });

  const head = h("div", { class: "modal__head" });
  const titleEl = h("div", { class: "modal__title", textContent: title });
  head.append(titleEl);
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
  const stackToken = {};
  const removeFromStack = (): void => {
    const index = modalStack.findIndex((entry) => entry.token === stackToken);
    if (index >= 0) modalStack.splice(index, 1);
  };
  const close = (reason: ModalCloseReason = "programmatic"): void => {
    if (closed) return;
    closed = true;
    removeFromStack();
    backdrop.remove();
    document.removeEventListener("keydown", onKey);
    opts.onClose?.(reason);
  };

  closeButton.addEventListener("click", () => close("user"));
  backdrop.addEventListener("click", (event) => {
    // Закрываем только при клике по фону, а не по содержимому.
    if (event.target === backdrop) {
      close("user");
    }
  });
  const onKey = (event: KeyboardEvent): void => {
    if (event.key !== "Escape") return;
    const top = modalStack[modalStack.length - 1];
    if (top && top.token === stackToken) {
      close("user");
    }
  };
  document.addEventListener("keydown", onKey);

  modalStack.push({ token: stackToken, close });
  document.body.append(backdrop);
  syncModalViewport();
  return {
    close,
    body,
    setTitle: (next: string) => {
      titleEl.textContent = next;
    },
  };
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
    let settled = false;
    let modal!: Modal;
    const resolveOnce = (value: string | null): void => {
      if (settled) return;
      settled = true;
      resolve(value);
    };
    modal = openModal(title, {
      footer: [
        h("button", { class: "btn btn--ghost", textContent: "Отмена" }),
        h("button", { class: "btn", textContent: opts.submitLabel ?? "ОК" }),
      ],
      onClose: (reason) => {
        if (reason === "user") resolveOnce(null);
      },
    });
    modal.body.append(input);
    const [cancelButton, submitButton] = Array.from(
      modal.body.parentElement!.querySelectorAll<HTMLButtonElement>(
        ".modal__footer .btn",
      ),
    );
    const finish = (value: string | null): void => {
      resolveOnce(value);
      modal.close("programmatic");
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
  cancelButton.addEventListener("click", () => modal.close("user"));
  confirmButton.addEventListener("click", () => {
    modal.close("user");
    onConfirm();
  });
  return modal;
}
