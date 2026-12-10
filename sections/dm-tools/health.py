"""Загрузка и обновление здоровья существ сцены."""

import queue
import threading

import bestiary_api
from description import creature_hit_points, creature_path
from scene_model import *
from scene_model import _scene_int, _base_creature_name


class HealthMixin:
    def _max_hp_for(self, link):
        key = creature_path(link) or str(link or "").strip()
        if not key:
            return None
        if key in self._hp_cache:
            return self._hp_cache[key]
        cached = self.manager.get_creature(key)
        if cached:
            value = creature_hit_points(cached.get("blocks") or [])
            if value and value > 0:
                self._hp_cache[key] = value
                return value
        try:
            ok, data = bestiary_api.fetch_creature_details(key, timeout=15)
        except Exception:
            ok, data = False, None
        if ok and data:
            blocks = data.get("blocks") or []
            if blocks:
                self.manager.set_creature(
                    key, data.get("name") or key, blocks)
                self.manager.save()
            value = creature_hit_points(blocks)
            if value and value > 0:
                self._hp_cache[key] = value
                return value
        return None

    def _add_with_health(self, scene_id, link, name):
        return self.manager.add_scene_creature(
            scene_id, link, name, max_hp=self._max_hp_for(link))

    def _ensure_scene_health(self, scene):
        scene_id = str(scene.get("id") or "")
        creatures = scene.get("creatures") or []
        missing = []
        for item in creatures:
            link = str(item.get("link") or "").strip()
            if not link:
                continue
            if (_scene_int(item.get("max_hp")) <= 0
                    or self.manager.get_creature(link) is None):
                missing.append(item)
        if not missing or scene_id in self._hp_loading:
            return
        self._hp_loading.add(scene_id)
        result = queue.Queue()

        def worker():
            found = {}
            for item in missing:
                link = str(item.get("link") or "").strip()
                if not link or link in found:
                    continue
                value = self._max_hp_for(link)
                if value and value > 0:
                    found[link] = value
            result.put(found)

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                found = result.get_nowait()
            except queue.Empty:
                try:
                    if self.root.winfo_exists():
                        self.root.after(200, poll)
                except Exception:
                    pass
                return
            self._hp_loading.discard(scene_id)
            current = self.manager.get_scene(scene_id)
            if current is None:
                return
            changed = False
            for item in current.get("creatures") or []:
                if _scene_int(item.get("max_hp")) > 0:
                    continue
                value = found.get(str(item.get("link") or "").strip())
                if value and value > 0:
                    item["max_hp"] = value
                    item["hp"] = value
                    changed = True
            if changed:
                self.manager.save()
            if changed and self.current_scene_id == scene_id:
                self.open_scene(scene_id)

        self.root.after(200, poll)

