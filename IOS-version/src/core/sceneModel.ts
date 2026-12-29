/** Модель боевой сцены: подписи, HP, порядок инициативы (порт scene_model.py). */

import { baseCreatureName } from "./creatureNames";

export const TITLE = "Инструменты Мастера";
export const SCENES_TITLE = "Боевые сцены";
export const EMPTY_SCENES = "Сцен пока нет. Создайте первую боевую сцену.";
export const EMPTY_CREATURES = "В сцене пока нет участников.";

export interface SceneCreature {
  id: string;
  type: string; // "player" | "creature"
  link: string;
  name: string;
  hp: number;
  max_hp: number;
  dead: boolean;
  initiative: number;
  number: number;
}

export interface Scene {
  id: string;
  name: string;
  creatures: SceneCreature[];
}

function sceneInt(value: unknown, defaultValue = -1): number {
  const n = parseInt(String(value), 10);
  return Number.isNaN(n) ? defaultValue : n;
}

export function sceneCreatureHpText(creature: unknown): string {
  if (!creature || typeof creature !== "object") {
    return "—/— HP";
  }
  const c = creature as SceneCreature;
  const maxHp = sceneInt(c.max_hp);
  if (maxHp <= 0) {
    return "—/— HP";
  }
  const hp = Math.max(0, Math.min(sceneInt(c.hp, maxHp), maxHp));
  return `${hp}/${maxHp} HP`;
}

export function sceneCreatureDead(creature: unknown): boolean {
  if (!creature || typeof creature !== "object") return false;
  const c = creature as SceneCreature;
  const maxHp = sceneInt(c.max_hp);
  if (maxHp <= 0) return false;
  return sceneInt(c.hp, maxHp) <= 0;
}

export function sceneCreatureIsPlayer(creature: unknown): boolean {
  if (!creature || typeof creature !== "object") return false;
  return String((creature as SceneCreature).type ?? "") === "player";
}

export function sceneCreatureInitiative(creature: unknown): number {
  if (!creature || typeof creature !== "object") return 0;
  return Math.max(0, Math.min(sceneInt((creature as SceneCreature).initiative, 0), 99));
}

export function sceneInitiativeVisible(creature: unknown): boolean {
  if (sceneCreatureInitiative(creature) <= 0) return false;
  if (sceneCreatureIsPlayer(creature)) return true;
  return !sceneCreatureDead(creature);
}

export function sceneInitiativeOrder(
  creatures: SceneCreature[],
): SceneCreature[] {
  const items = (creatures ?? []).filter(
    (c) => !!c && typeof c === "object" && sceneInitiativeVisible(c),
  );
  items.sort((a, b) => {
    const ia = sceneCreatureInitiative(a);
    const ib = sceneCreatureInitiative(b);
    if (ia !== ib) return ib - ia;
    return String(a.name ?? "")
      .toLowerCase()
      .localeCompare(String(b.name ?? "").toLowerCase());
  });
  return items;
}

export function sceneCreatureLabels(creatures: SceneCreature[]): string[] {
  const items = [...(creatures ?? [])];
  const bases = new Map<string, string>();
  for (const c of items) {
    const link = String(c?.link ?? "").trim();
    const name = baseCreatureName(c?.name);
    const key = link || name.toLowerCase();
    if (!bases.has(key)) {
      bases.set(key, name || link || "Существо");
    }
  }
  const labels: string[] = [];
  for (const c of items) {
    const link = String(c?.link ?? "").trim();
    const name = baseCreatureName(c?.name);
    const key = link || name.toLowerCase();
    const base = bases.get(key) || "Существо";
    const number = sceneInt(c?.number, 0);
    labels.push(number > 0 ? `${base} №${number}` : base);
  }
  return labels;
}
