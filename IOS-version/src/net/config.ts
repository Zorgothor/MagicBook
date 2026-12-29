/** Конфигурация сетевого слоя.

 * DND_GATEWAY — адрес CORS-прокси (Cloudflare Worker), разворачиваемого
 * пользователем (см. worker/ в IOS-version и README). Задаётся переменной
 * окружения VITE_DND_GATEWAY при сборке. Пустая строка означает прямые
 * запросы к dnd.su — в браузере они будут заблокированы политикой CORS,
 * поэтому живая загрузка каталога без Worker недоступна.
 */

export const DND_GATEWAY = (import.meta.env.VITE_DND_GATEWAY as string) || "";
