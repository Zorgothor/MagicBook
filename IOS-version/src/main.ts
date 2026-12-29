/** Точка входа веб-версии MagicBook. */

import "./styles/main.css";
import { App } from "./app/app";
import { Store } from "./core/store";
import { IndexedDBAdapter, requestPersistentStorage } from "./storage/idb";

async function bootstrap(): Promise<void> {
  const adapter = new IndexedDBAdapter();
  const store = new Store(adapter);
  try {
    await store.load();
  } catch (error) {
    console.error("Не удалось загрузить локальные данные", error);
  }

  new App(store);

  void requestPersistentStorage();

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker
        .register(import.meta.env.BASE_URL + "sw.js")
        .catch((error) => {
          console.warn("Регистрация service worker не удалась", error);
        });
    });
  }
}

void bootstrap();
