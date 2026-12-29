"""Проверка обновлений MagicBook через GitHub Releases."""

import json
import queue
import re
import threading
import urllib.request
import webbrowser
import tkinter as tk
from dataclasses import dataclass, field

import theme
import version

API_URL = ("https://api.github.com/repos/Zorgothor/MagicBook/"
           "releases/latest")
USER_AGENT = "MagicBook-Updater/" + version.VERSION
RELEASE_PAGE_PREFIX = "https://github.com/Zorgothor/MagicBook/releases/"
SUMMARY_MARKER = "<!-- app-summary-end -->"

_started = False


def release_notes(body):
    """Короткий текст для окна обновления из тела релиза GitHub."""
    text = str(body or "").strip()
    if SUMMARY_MARKER in text:
        text = text.split(SUMMARY_MARKER, 1)[0].strip()
    return text


@dataclass
class Asset:
    name: str
    url: str


@dataclass
class Release:
    version: tuple
    tag: str
    name: str
    body: str
    html_url: str
    assets: list = field(default_factory=list)


def parse_version(value):
    """Разбирает MAJOR.MINOR.PATCH (с необязательным префиксом v)."""
    text = str(value or "").strip()
    if text[:1].lower() == "v":
        text = text[1:]
    parts = text.split(".")
    if not parts or len(parts) > 3:
        return None
    if any(not re.fullmatch(r"\d+", part) for part in parts):
        return None
    numbers = [int(part) for part in parts]
    while len(numbers) < 3:
        numbers.append(0)
    return tuple(numbers)


def is_newer(current, latest):
    """Сравнивает версии как числовые компоненты."""
    current_value = parse_version(current)
    latest_value = parse_version(latest)
    if current_value is None or latest_value is None:
        return False
    return latest_value > current_value


def parse_release(payload):
    """Проверяет ответ GitHub API и возвращает стабильный релиз."""
    if not isinstance(payload, dict):
        return None
    if payload.get("draft") or payload.get("prerelease"):
        return None
    tag = str(payload.get("tag_name") or "").strip()
    number = parse_version(tag)
    html_url = str(payload.get("html_url") or "").strip()
    if number is None or not html_url.startswith(RELEASE_PAGE_PREFIX):
        return None
    assets = []
    raw_assets = payload.get("assets") or []
    if isinstance(raw_assets, list):
        for item in raw_assets:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or "").strip()
            url = str(item.get("browser_download_url") or "").strip()
            if name and url:
                assets.append(Asset(name=name, url=url))
    return Release(
        version=number,
        tag=tag,
        name=str(payload.get("name") or tag or "MagicBook"),
        body=str(payload.get("body") or ""),
        html_url=html_url,
        assets=assets,
    )


def pick_asset(release, platform="windows"):
    """Выбирает только установочный файл нужной платформы."""
    if release is None:
        return None
    names = [(asset.name.lower(), asset) for asset in release.assets]
    if platform == "windows":
        for preferred in ("magicbook-setup.exe", "magicbook.exe"):
            for name, asset in names:
                if name == preferred:
                    return asset
        for name, asset in names:
            if name.endswith(".exe"):
                return asset
        return None
    if platform == "android":
        for name, asset in names:
            if name.endswith(".apk"):
                return asset
    return None


def fetch_latest_release(timeout=10):
    """Загружает последний стабильный релиз; при ошибке возвращает None."""
    request = urllib.request.Request(
        API_URL,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8", "replace"))
    except Exception:
        return None
    return parse_release(payload)


def show_update_dialog(root, current, release, asset):
    """Показывает модальное предложение обновиться."""
    top = tk.Toplevel(root)
    theme.prepare_window(top)
    top.title("Доступно обновление MagicBook")
    top.configure(bg=theme.COVER_DARK)
    top.transient(root)
    top.resizable(False, False)
    top.bind("<Escape>", lambda event: theme.close_window(top))
    cover, page = theme.book_page(top)
    head = tk.Frame(page, bg=theme.PAGE)
    head.pack(fill="x", padx=24, pady=(16, 2))
    head.grid_columnconfigure(0, weight=1)
    head_text = tk.Frame(head, bg=theme.PAGE)
    head_text.grid(row=0, column=0, sticky="w")
    theme.eyebrow(
        head_text, "Обновление", bg=theme.PAGE, color=theme.INK_SOFT,
    ).pack(anchor="w")
    tk.Label(
        head_text, text="Доступно обновление MagicBook",
        font=theme.FONT_HEADING, bg=theme.PAGE,
        fg=theme.ACCENT_DARK, anchor="w",
    ).pack(anchor="w")
    theme.IconButton(
        head, icon="close", tooltip="Закрыть", label="✕",
        command=lambda: theme.close_window(top), size=16, bg=theme.PAGE,
        activebackground=theme.PAGE_DEEP, highlightbackground=theme.PAGE,
        fg=theme.ACCENT,
    ).grid(row=0, column=1, sticky="e")
    theme.hline(page, padx=24, pady=(6, 8))

    info = tk.Frame(page, bg=theme.PAGE)
    info.pack(fill="x", padx=24)
    tk.Label(
        info, text="Установленная версия: {}".format(current),
        font=theme.FONT_SMALL, bg=theme.PAGE, fg=theme.INK_SOFT,
        anchor="w",
    ).pack(anchor="w")
    tk.Label(
        info, text="Новая версия: {}".format(release.tag),
        font=theme.FONT_CARD, bg=theme.PAGE, fg=theme.ACCENT_DARK,
        anchor="w",
    ).pack(anchor="w", pady=(2, 0))
    if release.name and release.name != release.tag:
        tk.Label(
            info, text=release.name, font=theme.FONT_SUBTITLE,
            bg=theme.PAGE, fg=theme.INK, anchor="w", wraplength=540,
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

    notes = release_notes(release.body)
    if notes:
        theme.eyebrow(
            page, "Что нового", bg=theme.PAGE, color=theme.INK_SOFT,
        ).pack(anchor="w", padx=24, pady=(12, 2))
        box = tk.Frame(page, bg=theme.GOLD_DARK, padx=1, pady=1)
        box.pack(fill="both", expand=True, padx=24)
        text = tk.Text(
            box, height=9, wrap="word", font=theme.FONT_BODY,
            bg=theme.PAGE_LIGHT, fg=theme.INK, bd=0,
            highlightthickness=0, padx=10, pady=8,
        )
        scroll = tk.Scrollbar(box, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)
        text.insert("1.0", notes)
        text.configure(state="disabled")

    if asset is None:
        tk.Label(
            page,
            text="В этом релизе пока нет установочного файла для Windows.",
            font=theme.FONT_SMALL, bg=theme.PAGE, fg=theme.DANGER,
            wraplength=540, justify="left",
        ).pack(anchor="w", padx=24, pady=(10, 0))

    buttons = tk.Frame(page, bg=theme.PAGE)
    buttons.pack(fill="x", padx=24, pady=(12, 18))
    theme.GhostButton(
        buttons, text="Позже", command=lambda: theme.close_window(top),
        font=theme.FONT_BUTTON, padx=14, pady=7,
    ).pack(side="right")
    if asset is not None:
        def open_release():
            try:
                if not webbrowser.open(release.html_url):
                    raise RuntimeError("cannot open browser")
            except Exception:
                pass
            theme.close_window(top)

        theme.BookButton(
            buttons, text="Перейти к обновлению", icon="forward",
            command=open_release,
            font=theme.FONT_BUTTON, padx=14, pady=7,
        ).pack(side="right", padx=(0, 8))

    top.geometry(theme.fit_geometry(top, 620, 560))
    top.update_idletasks()
    width = top.winfo_reqwidth()
    height = top.winfo_reqheight()
    screen_w = top.winfo_screenwidth()
    screen_h = top.winfo_screenheight()
    x = max(0, min(
        root.winfo_rootx() + (root.winfo_width() - width) // 2,
        screen_w - width))
    y = max(0, min(
        root.winfo_rooty() + (root.winfo_height() - height) // 2,
        screen_h - height))
    top.geometry("{}x{}+{}+{}".format(
        max(480, width), max(360, height), x, y))
    try:
        top.grab_set()
    except Exception:
        pass


def check_for_updates(root, current_version=None, force=False):
    """Один раз за запуск проверяет GitHub в фоновом режиме."""
    global _started
    if _started and not force:
        return
    _started = True
    current = current_version or version.VERSION
    result = queue.Queue()

    def worker():
        try:
            result.put(fetch_latest_release())
        except Exception:
            result.put(None)

    threading.Thread(target=worker, daemon=True).start()

    def poll():
        try:
            release = result.get_nowait()
        except queue.Empty:
            try:
                if root.winfo_exists():
                    root.after(250, poll)
            except Exception:
                pass
            return
        try:
            if not root.winfo_exists():
                return
        except Exception:
            return
        if release is not None and is_newer(current, release.tag):
            show_update_dialog(
                root, current, release, pick_asset(release, "windows"))

    root.after(250, poll)
