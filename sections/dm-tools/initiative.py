"""Панель порядка инициативы."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

import theme
from scene_model import *


class InitiativeMixin:
    def _toggle_initiative(self, scene_id):
        self.initiative_open = not self.initiative_open
        self._initiative_scene_id = scene_id
        self.open_scene(scene_id)

    def _initiative_labels_by_id(self, scene):
        creatures = scene.get("creatures") or []
        labels = scene_creature_labels(creatures)
        result = {}
        for index, creature in enumerate(creatures):
            participant_id = str(creature.get("id") or "")
            if participant_id and index < len(labels):
                result[participant_id] = labels[index]
        return result

    def _initiative_dimensions(self, order, labels_by_id=None):
        """Единый размер блоков под самое длинное название."""
        import re
        font = tkfont.Font(font=theme.FONT_TINY)
        text_width = theme.scaled(self.root, 150)
        max_lines = 1
        for creature in order:
            participant_id = str(creature.get("id") or "")
            name = str((labels_by_id or {}).get(participant_id)
                       or creature.get("name") or "Участник")
            lines = 1
            x = 0.0
            pending = 0.0
            for token in re.findall(r"\S+|\s+", name):
                if token.isspace():
                    pending += font.measure(token)
                    continue
                word = font.measure(token)
                if x > 0 and x + pending + word > text_width:
                    lines += 1
                    x = float(word)
                else:
                    x += pending + word
                pending = 0.0
            max_lines = max(max_lines, lines)
        line_height = font.metrics("linespace")
        width = text_width + theme.scaled(self.root, 18)
        height = max(
            theme.scaled(self.root, 80),
            theme.scaled(self.root, 24) + max_lines * line_height
            + theme.scaled(self.root, 28),
        )
        return width, height, text_width, max_lines

    def _make_initiative_block(self, parent, scene_id, creature, label,
                               position, width, height, text_width, max_lines):
        block = tk.Frame(
            parent, width=width, height=height, bg=theme.PAGE,
            highlightbackground=theme.GOLD_DARK,
            highlightthickness=1,
        )
        block.grid_propagate(False)
        block.grid_columnconfigure(0, weight=1)
        block.grid_rowconfigure(1, weight=1)
        number = tk.Label(
            block, text=str(position), font=theme.FONT_EYEBROW,
            bg=theme.PAGE_DEEP, fg=theme.ACCENT_DARK,
            padx=6, pady=1,
        )
        number.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 0))
        name = tk.Label(
            block, text=str(label or creature.get("name") or "Участник"),
            font=theme.FONT_TINY, bg=theme.PAGE, fg=theme.INK,
            wraplength=text_width, justify="center", anchor="center",
            height=max_lines,
        )
        name.grid(row=1, column=0, sticky="nsew", padx=4)
        hp = tk.Label(
            block, text=scene_creature_hp_text(creature),
            font=theme.FONT_TINY, bg=theme.PAGE, fg=theme.INK_SOFT,
        )
        hp.grid(row=2, column=0, sticky="s", pady=(0, 4))
        block.grid(row=0, column=max(0, position - 1), padx=3, pady=2,
                   sticky="nsew")
        participant_id = str(creature.get("id") or "")
        if participant_id:
            self._initiative_blocks[participant_id] = block
            self._initiative_numbers[participant_id] = number
            self._initiative_names[participant_id] = name

            def open_participant(event=None, sid=scene_id,
                                 pid=participant_id):
                self._open_hp_dialog_by_id(
                    sid, pid, show_initiative=True)

            for widget in (block, number, name, hp):
                try:
                    widget.configure(cursor="hand2")
                    widget.bind("<Button-1>", open_participant)
                except Exception:
                    pass
        return block

    def _build_initiative_panel(self, scene):
        order = scene_initiative_order(scene.get("creatures") or [])
        labels_by_id = self._initiative_labels_by_id(scene)
        panel = tk.Frame(
            self.body, bg=theme.PAGE_LIGHT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
        )
        panel.pack(fill="x", pady=(0, 4))
        self._initiative_panel = panel
        theme.eyebrow(
            panel, "Порядок инициативы", bg=theme.PAGE_LIGHT,
            color=theme.INK_SOFT,
        ).pack(anchor="w", padx=10, pady=(5, 2))

        self._initiative_empty_label = tk.Label(
            panel, text="Нет участников с инициативой.",
            font=theme.FONT_TINY, bg=theme.PAGE_LIGHT,
            fg=theme.INK_SOFT,
        )

        width, height, text_width, max_lines = (
            self._initiative_dimensions(order, labels_by_id) if order else
            (theme.scaled(self.root, 168), theme.scaled(self.root, 80),
             theme.scaled(self.root, 150), 1))
        holder = tk.Frame(panel, bg=theme.PAGE_LIGHT)
        self._initiative_holder = holder
        canvas = tk.Canvas(
            holder, bg=theme.PAGE_LIGHT, highlightthickness=0,
            bd=0,
            height=max(theme.scaled(self.root, 104),
                       height + theme.scaled(self.root, 8)),
        )
        self._initiative_canvas = canvas
        scroll = ttk.Scrollbar(
            holder, orient="horizontal", command=canvas.xview,
            style="Book.Horizontal.TScrollbar",
        )
        canvas.configure(xscrollcommand=scroll.set)
        canvas.pack(side="top", fill="x")
        inner = tk.Frame(canvas, bg=theme.PAGE_LIGHT)
        self._initiative_container = inner
        canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.grid_rowconfigure(0, weight=1)

        def update_scrollbar(event=None):
            try:
                content_width = max(1, inner.winfo_reqwidth())
                content_height = max(1, inner.winfo_reqheight())
                viewport_width = max(1, canvas.winfo_width())
            except tk.TclError:
                return
            if viewport_width <= 10:
                return
            canvas.configure(
                scrollregion=(0, 0, content_width, content_height))
            if content_width > viewport_width + 1:
                if not scroll.winfo_ismapped():
                    scroll.pack(side="bottom", fill="x")
            else:
                if scroll.winfo_ismapped():
                    scroll.pack_forget()
                canvas.xview_moveto(0.0)

        inner.bind("<Configure>", update_scrollbar)
        canvas.bind("<Configure>", update_scrollbar)

        clear_button = theme.GhostButton(
            panel, text="Очистить", icon="refresh",
            command=lambda: self._clear_initiative(scene),
            font=theme.FONT_TINY, padx=9, pady=3,
        )
        self._initiative_clear_button = clear_button
        clear_button.pack(anchor="w", padx=8, pady=(0, 5))
        if order:
            holder.pack(fill="x", padx=4, before=clear_button)
            for position, creature in enumerate(order, start=1):
                participant_id = str(creature.get("id") or "")
                label = (labels_by_id.get(participant_id)
                         or str(creature.get("name") or "Участник"))
                self._make_initiative_block(
                    inner, str(scene.get("id") or ""), creature, label,
                    position, width, height, text_width, max_lines)
            canvas.after_idle(update_scrollbar)
            self.root.after(120, update_scrollbar)
            self.root.after(350, update_scrollbar)
        else:
            self._initiative_empty_label.pack(
                anchor="w", padx=8, pady=(0, 6), before=clear_button)

    def _refresh_initiative_panel(self, scene):
        container = self._initiative_container
        canvas = self._initiative_canvas
        if container is None or canvas is None:
            return
        try:
            if not container.winfo_exists():
                return
        except Exception:
            return
        order = scene_initiative_order(scene.get("creatures") or [])
        labels_by_id = self._initiative_labels_by_id(scene)
        new_ids = [str(item.get("id") or "") for item in order]
        old_ids = set(self._initiative_blocks)
        for participant_id in old_ids - set(new_ids):
            block = self._initiative_blocks.pop(participant_id, None)
            self._initiative_numbers.pop(participant_id, None)
            self._initiative_names.pop(participant_id, None)
            if block is not None:
                block.destroy()
        holder = self._initiative_holder
        empty = self._initiative_empty_label
        if not order:
            if holder is not None:
                holder.pack_forget()
            if empty is not None:
                empty.pack(anchor="w", padx=8, pady=(0, 6),
                           before=self._initiative_clear_button)
            return
        if holder is not None and not holder.winfo_ismapped():
            holder.pack(fill="x", padx=4,
                        before=self._initiative_clear_button)
        if empty is not None and empty.winfo_ismapped():
            empty.pack_forget()
        width, height, text_width, max_lines = (
            self._initiative_dimensions(order, labels_by_id))
        try:
            canvas.configure(height=max(
                theme.scaled(self.root, 104),
                height + theme.scaled(self.root, 8)))
        except Exception:
            pass
        xview = canvas.xview()
        for position, creature in enumerate(order, start=1):
            participant_id = str(creature.get("id") or "")
            label = (labels_by_id.get(participant_id)
                     or str(creature.get("name") or "Участник"))
            block = self._initiative_blocks.get(participant_id)
            if block is None:
                block = self._make_initiative_block(
                    container, str(scene.get("id") or ""), creature,
                    label, position, width, height,
                    text_width, max_lines)
            else:
                block.grid_configure(row=0, column=position - 1)
                number = self._initiative_numbers.get(participant_id)
                if number is not None:
                    number.configure(text=str(position))
                name_label = self._initiative_names.get(participant_id)
                if name_label is not None:
                    name_label.configure(text=label)
        def restore():
            try:
                if canvas.winfo_exists():
                    canvas.configure(scrollregion=(
                        0, 0, max(1, container.winfo_reqwidth()),
                        max(1, container.winfo_reqheight())))
                    canvas.xview_moveto(xview[0])
            except Exception:
                pass
        canvas.after_idle(restore)

    def _refresh_scene_after_initiative(self, scene_id):
        scene = self.manager.get_scene(scene_id)
        if scene is None:
            return
        creatures = scene.get("creatures") or []
        labels = scene_creature_labels(creatures)
        yview = self._scene_canvas.yview() if self._scene_canvas else None
        for index, creature in enumerate(creatures):
            participant_id = str(creature.get("id") or "")
            row = self._scene_rows.get(participant_id)
            if row is not None:
                row.grid_configure(row=index)
            name = self._scene_row_names.get(participant_id)
            if name is not None:
                name.configure(text=labels[index])
            entry = self._scene_row_entries.get(participant_id)
            if entry is not None:
                value = str(scene_creature_initiative(creature))
                try:
                    if entry.get().strip() != value:
                        entry.delete(0, "end")
                        entry.insert(0, value)
                except Exception:
                    pass
        if self.initiative_open:
            self._refresh_initiative_panel(scene)
        if self._scene_canvas is not None and yview is not None:
            def restore_scene():
                try:
                    if self._scene_canvas.winfo_exists():
                        self._scene_canvas.yview_moveto(yview[0])
                except Exception:
                    pass
            self.root.after_idle(restore_scene)

    def _find_scene_index(self, scene_id, participant_id):
        scene = self.manager.get_scene(scene_id)
        if scene is None:
            return -1
        for index, item in enumerate(scene.get("creatures") or []):
            if str(item.get("id") or "") == str(participant_id):
                return index
        return -1

    def _open_hp_dialog_by_id(self, scene_id, participant_id,
                              show_initiative=False):
        index = self._find_scene_index(scene_id, participant_id)
        if index >= 0:
            self._open_hp_dialog(scene_id, index,
                                 show_initiative=show_initiative)

    def _delete_scene_creature_by_id(self, scene_id, participant_id):
        index = self._find_scene_index(scene_id, participant_id)
        if index >= 0:
            self._delete_scene_creature(scene_id, index)

    def _clear_initiative(self, scene):
        if not self._ask_confirm(
                "Очистить порядок инициативы",
                "Вы уверены, что хотите очистить порядок инициативы?"):
            return
        scene_id = str(scene.get("id") or "")
        if self.manager.clear_scene_initiative(scene_id) is not None:
            if self.current_scene_id == scene_id:
                self.open_scene(scene_id)

