/** Управление персонажами, заклинаниями и общим хранилищем описаний.
 *
 * Порт characters.py (Windows) / Store.java (Android). Сохраняет ТОЧНЫЙ
 * формат characters.json версии 2, чтобы резервные копии были
 * взаимозаменяемы между всеми платформами.
 */

import { baseCreatureName as sceneCreatureBaseName } from "./creatureNames";
import {
  blocksFromStored,
  creatureLinks,
  creaturePath,
  itemId,
  itemPath,
  sanitizeBlocks,
  storedValue,
  type Block,
} from "./description";
import {
  MAX_CHARGES,
  chargesDisplay,
  clampCharges,
  parseChargeBlocks,
} from "./itemCharges";
import * as itemRarity from "./itemRarity";
import { Spell } from "./spells";
import type { Scene, SceneCreature } from "./sceneModel";

export const SAVE_VERSION = 2;
const MAX_INITIATIVE = 99;

/** Случайный идентификатор (UUID). */
export function randomId(): string {
  if (
    typeof crypto !== "undefined" &&
    typeof crypto.randomUUID === "function"
  ) {
    return crypto.randomUUID();
  }
  const bytes = new Uint8Array(16);
  for (let i = 0; i < 16; i++) {
    bytes[i] = Math.floor(Math.random() * 256);
  }
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

/** Абстракция постоянного хранилища (файл / IndexedDB / in-memory). */
export interface StorageAdapter {
  read(): Promise<unknown | null>;
  write(data: unknown): Promise<void>;
}

// ---------- Сериализуемые типы (формат version 2) ----------

export interface StoredSpell {
  id: number | string;
  name: string;
  level: number;
  is_curse: boolean;
  link: string;
}

export interface StoredItem {
  id: string;
  item_id: string;
  character_id: string;
  number: number;
  charges_enabled: boolean;
  charges_manual: boolean;
  charges_current: number;
  charges_max: number;
  charges_max_manual: boolean;
  rarity: string;
}

export interface StoredCharacter {
  id: string;
  name: string;
  spells: StoredSpell[];
  items: StoredItem[];
}

export interface MagicItemRecord {
  name: string;
  link: string;
  types: string[];
  rarities: string[];
  attunements: string[];
  charges_detected: boolean;
  charges_max: number;
  blocks: Block[];
}

/** Представление предмета в сериализованном виде (blocks обёрнуты). */
export interface StoredMagicItem {
  name: string;
  link: string;
  types: string[];
  rarities: string[];
  attunements: string[];
  charges_detected: boolean;
  charges_max: number;
  blocks: { blocks: Block[] };
}

export interface StoreData {
  version: number;
  characters: StoredCharacter[];
  descriptions: Record<string, { blocks: Block[] }>;
  creatures: Record<string, { name: string; link: string; blocks: { blocks: Block[] } }>;
  magic_items: Record<string, StoredMagicItem>;
  scenes: Scene[];
}

// ---------- Хелперы ----------

function intValue(value: unknown, defaultValue = -1): number {
  const n = parseInt(String(value), 10);
  return Number.isNaN(n) ? defaultValue : n;
}

function chargesMaxValue(value: unknown): number {
  const number = intValue(value, 0);
  if (number <= 0) return 0;
  return Math.min(number, MAX_CHARGES);
}

function sceneCreatureNumber(value: unknown): number {
  const number = intValue(value, 0);
  return number > 0 ? number : 0;
}

function sceneCreatureKey(creature: SceneCreature): string {
  const link = String(creature?.link ?? "").trim();
  if (link) return link;
  return sceneCreatureBaseName(creature?.name).toLowerCase();
}

function ensureSceneCreatureNumbers(creatures: SceneCreature[]): boolean {
  if (!Array.isArray(creatures)) return false;
  let changed = false;
  for (const creature of creatures) {
    if (!creature || typeof creature !== "object") continue;
    const raw = creature.number;
    const number = sceneCreatureNumber(raw);
    if (raw !== number) {
      creature.number = number;
      changed = true;
    }
  }
  const groups = new Map<string, number[]>();
  creatures.forEach((creature, index) => {
    if (!creature || typeof creature !== "object") return;
    const key = sceneCreatureKey(creature);
    const list = groups.get(key) ?? [];
    list.push(index);
    groups.set(key, list);
  });
  for (const indices of groups.values()) {
    const used = new Set<number>();
    for (const index of indices) {
      const creature = creatures[index];
      const number = sceneCreatureNumber(creature.number);
      if (number <= 0) continue;
      if (used.has(number)) {
        creature.number = 0;
        changed = true;
      } else {
        used.add(number);
      }
    }
    if (indices.length <= 1 && used.size === 0) continue;
    let nextNumber = used.size ? Math.max(...used) + 1 : 1;
    for (const index of indices) {
      const creature = creatures[index];
      if (sceneCreatureNumber(creature.number) > 0) continue;
      creature.number = nextNumber;
      nextNumber += 1;
      changed = true;
    }
  }
  return changed;
}

function initiativeValue(value: unknown): number {
  const number = intValue(value, 0);
  return Math.max(0, Math.min(number, MAX_INITIATIVE));
}

function sceneSortKey(creature: SceneCreature): [number, string] {
  return [
    -initiativeValue(creature?.initiative),
    String(creature?.name ?? "").toLowerCase(),
  ];
}

function sortSceneCreatures(scene: Scene): void {
  if (Array.isArray(scene.creatures)) {
    scene.creatures.sort((a, b) => {
      const [a1, a2] = sceneSortKey(a);
      const [b1, b2] = sceneSortKey(b);
      if (a1 !== b1) return a1 - b1;
      return a2 < b2 ? -1 : a2 > b2 ? 1 : 0;
    });
  }
}

export function sameSpell(first: Spell, second: Spell): boolean {
  const keys = new Set(first.descriptionKeys());
  if (keys.size === 0) return false;
  return second.descriptionKeys().some((k) => keys.has(k));
}

// ---------- Экземпляр предмета персонажа ----------

export class CharacterItem {
  id: string;
  itemId: string;
  characterId: string;
  number: number;
  chargesEnabled: boolean;
  chargesManual: boolean;
  chargesMax: number;
  chargesMaxManual: boolean;
  chargesCurrent: number;
  rarity: string;

  constructor(
    instanceId: string,
    itemIdValue: string,
    characterId: string,
    number: number,
    chargesEnabled = false,
    chargesManual = false,
    chargesCurrent = 0,
    chargesMax = 0,
    chargesMaxManual = false,
    rarity = "",
  ) {
    this.id = instanceId;
    this.itemId = itemIdValue;
    this.characterId = characterId;
    this.number = number;
    this.chargesEnabled = Boolean(chargesEnabled);
    this.chargesManual = Boolean(chargesManual);
    this.chargesMax = chargesMaxValue(chargesMax);
    this.chargesMaxManual = Boolean(chargesMaxManual);
    this.chargesCurrent = clampCharges(chargesCurrent, this.chargesMax);
    this.rarity = String(rarity ?? "").trim();
  }
}

function normalizeCharacterItems(character: Character): boolean {
  let changed = false;
  const seenIds = new Set<string>();
  for (const instance of character.items) {
    if (!instance.id || seenIds.has(instance.id)) {
      instance.id = randomId();
      changed = true;
    }
    seenIds.add(instance.id);
    if (instance.characterId !== character.id) {
      instance.characterId = character.id;
      changed = true;
    }
    const maxCharges = chargesMaxValue(instance.chargesMax);
    if (instance.chargesMax !== maxCharges) {
      instance.chargesMax = maxCharges;
      changed = true;
    }
    const current = clampCharges(instance.chargesCurrent, maxCharges);
    if (instance.chargesCurrent !== current) {
      instance.chargesCurrent = current;
      changed = true;
    }
    for (const flag of [
      "chargesEnabled",
      "chargesManual",
      "chargesMaxManual",
    ] as const) {
      const value = instance[flag];
      if (typeof value !== "boolean") {
        instance[flag] = Boolean(value);
        changed = true;
      }
    }
    const rarity = String(instance.rarity ?? "").trim();
    if (instance.rarity !== rarity) {
      instance.rarity = rarity;
      changed = true;
    }
  }
  const groups = new Map<string, CharacterItem[]>();
  for (const instance of character.items) {
    const list = groups.get(instance.itemId) ?? [];
    list.push(instance);
    groups.set(instance.itemId, list);
  }
  for (const group of groups.values()) {
    const used = new Set<number>();
    let maxUsed = 0;
    for (const instance of group) {
      if (instance.number > 0 && !used.has(instance.number)) {
        used.add(instance.number);
        maxUsed = Math.max(maxUsed, instance.number);
      } else {
        instance.number = 0;
        changed = true;
      }
    }
    let nextNumber = maxUsed + 1;
    for (const instance of group) {
      if (instance.number <= 0) {
        instance.number = nextNumber;
        nextNumber += 1;
        changed = true;
      }
    }
  }
  return changed;
}

export class Character {
  id: string;
  name: string;
  spells: Spell[] = [];
  items: CharacterItem[] = [];

  constructor(name: string) {
    this.id = randomId();
    this.name = name;
  }

  addSpell(spell: Spell): void {
    this.spells.push(spell);
  }

  removeSpell(spell: Spell): boolean {
    for (let i = 0; i < this.spells.length; i++) {
      if (this.spells[i] === spell) {
        this.spells.splice(i, 1);
        return true;
      }
    }
    const key = spell.key();
    for (let i = 0; i < this.spells.length; i++) {
      if (this.spells[i].key() === key) {
        this.spells.splice(i, 1);
        return true;
      }
    }
    return false;
  }

  getSpells(): Spell[] {
    return [...this.spells];
  }

  addItem(instance: CharacterItem): void {
    this.items.push(instance);
  }

  removeItem(instanceId: string): boolean {
    for (let i = 0; i < this.items.length; i++) {
      if (this.items[i].id === instanceId) {
        this.items.splice(i, 1);
        return true;
      }
    }
    return false;
  }

  getItems(): CharacterItem[] {
    return [...this.items];
  }
}

// ---------- Хранилище ----------

export class Store {
  characters: Character[] = [];
  descriptions: Record<string, Block[]> = {};
  creatures: Record<string, { name: string; link: string; blocks: Block[] }> =
    {};
  magicItems: Record<string, MagicItemRecord> = {};
  scenes: Scene[] = [];

  private adapter: StorageAdapter | null;
  private saveChain: Promise<void> = Promise.resolve();
  lastError: unknown = null;

  constructor(adapter: StorageAdapter | null = null) {
    this.adapter = adapter;
  }

  // ---------- Персонажи ----------

  createCharacter(name: string): Character {
    for (const character of this.characters) {
      if (character.name === name) return character;
    }
    const character = new Character(name);
    this.characters.push(character);
    this.save();
    return character;
  }

  getCharacter(name: string): Character | null {
    for (const character of this.characters) {
      if (character.name === name) return character;
    }
    return null;
  }

  hasSpell(characterName: string, spell: Spell): boolean {
    const character = this.getCharacter(characterName);
    if (character === null) return false;
    return character.spells.some((candidate) => sameSpell(candidate, spell));
  }

  addSpell(characterName: string, spell: Spell): Character {
    let character = this.getCharacter(characterName);
    if (character === null) {
      character = this.createCharacter(characterName);
    }
    if (this.hasSpell(characterName, spell)) {
      return character;
    }
    character.addSpell(spell);
    this.save();
    return character;
  }

  deleteCharacter(name: string): boolean {
    const before = this.characters.length;
    this.characters = this.characters.filter((c) => c.name !== name);
    if (this.characters.length === before) return false;
    this.save();
    return true;
  }

  deleteSpell(characterName: string, spell: Spell): boolean {
    const character = this.getCharacter(characterName);
    if (character === null) return false;
    if (character.removeSpell(spell)) {
      this.save();
      return true;
    }
    return false;
  }

  getSpells(characterName: string): Spell[] {
    const character = this.getCharacter(characterName);
    if (character === null) return [];
    return character.getSpells();
  }

  listCharacters(): string[] {
    return this.characters.map((c) => c.name);
  }

  renameCharacter(oldName: string, newName: string): boolean {
    const character = this.getCharacter(oldName);
    const title = String(newName ?? "").trim();
    if (character === null || !title) return false;
    if (title !== oldName && this.getCharacter(title) !== null) return false;
    if (title === character.name) return true;
    character.name = title;
    this.save();
    return true;
  }

  // ---------- Магические предметы персонажа ----------

  getMagicItem(itemKey: string): MagicItemRecord | null {
    const key = itemId(itemKey);
    if (!key) return null;
    return this.magicItems[key] ?? null;
  }

  cacheMagicItem(
    itemKey: string,
    name = "",
    link = "",
    types: string[] | null = null,
    rarities: string[] | null = null,
    attunements: string[] | null = null,
    blocks: Block[] | null = null,
  ): MagicItemRecord | null {
    const key = itemId(itemKey);
    if (!key) return null;
    let record = this.magicItems[key];
    if (record === undefined) {
      record = {
        name: "",
        link: "",
        types: [],
        rarities: [],
        attunements: [],
        charges_detected: false,
        charges_max: 0,
        blocks: [],
      };
    }
    const title = String(name ?? "").trim();
    if (title && !String(record.name ?? "").trim()) record.name = title;
    if (!String(record.name ?? "").trim()) record.name = key;
    const normalizedLink = itemPath(link) || String(link ?? "").trim();
    if (normalizedLink) record.link = normalizedLink;
    for (const [field, values] of [
      ["types", types],
      ["rarities", rarities],
      ["attunements", attunements],
    ] as const) {
      if (values === null) continue;
      const cleaned: string[] = [];
      for (const value of values) {
        const text = String(value ?? "").trim();
        if (text && !cleaned.includes(text)) cleaned.push(text);
      }
      if (cleaned.length || !record[field].length) {
        record[field] = cleaned;
      }
    }
    if (blocks !== null) {
      const sanitized = sanitizeBlocks(blocks);
      if (sanitized.length) {
        record.blocks = sanitized;
        const [detected, maximum] = parseChargeBlocks(sanitized);
        record.charges_detected = Boolean(detected);
        record.charges_max = chargesMaxValue(maximum);
      }
    }
    this.magicItems[key] = record;
    this.propagateItemCharges(key, record);
    return record;
  }

  private propagateItemCharges(
    itemKey: string,
    record: MagicItemRecord,
  ): void {
    const detected = Boolean(record.charges_detected);
    const maximum = chargesMaxValue(record.charges_max);
    for (const character of this.characters) {
      for (const instance of character.items) {
        if (instance.itemId !== itemKey) continue;
        if (maximum > 0 && !instance.chargesMaxManual) {
          instance.chargesMax = maximum;
        }
        if (!instance.chargesManual) {
          if (detected && !instance.chargesEnabled) {
            instance.chargesEnabled = true;
            instance.chargesCurrent = 0;
          } else if (!detected && instance.chargesEnabled) {
            instance.chargesEnabled = false;
          }
        }
        instance.chargesCurrent = clampCharges(
          instance.chargesCurrent,
          instance.chargesMax,
        );
      }
    }
  }

  getCharacterItems(characterName: string): CharacterItem[] {
    const character = this.getCharacter(characterName);
    if (character === null) return [];
    return character.getItems();
  }

  getCharacterItem(
    characterName: string,
    instanceId: string,
  ): CharacterItem | null {
    const character = this.getCharacter(characterName);
    if (character === null) return null;
    const key = String(instanceId ?? "").trim();
    for (const instance of character.items) {
      if (instance.id === key) return instance;
    }
    return null;
  }

  addCharacterItem(
    characterName: string,
    itemKey: string,
    name = "",
    link = "",
    types: string[] | null = null,
    rarities: string[] | null = null,
    attunements: string[] | null = null,
    blocks: Block[] | null = null,
  ): CharacterItem | null {
    const character = this.getCharacter(characterName);
    const key = itemId(itemKey);
    if (character === null || !key) return null;
    const record =
      this.cacheMagicItem(
        key,
        name,
        link,
        types,
        rarities,
        attunements,
        blocks,
      ) ?? ({} as MagicItemRecord);
    let maxNumber = 0;
    for (const existing of character.items) {
      if (existing.itemId === key && existing.number > maxNumber) {
        maxNumber = existing.number;
      }
    }
    const instance = new CharacterItem(
      randomId(),
      key,
      character.id,
      maxNumber + 1,
      Boolean(record.charges_detected),
      false,
      0,
      chargesMaxValue(record.charges_max),
    );
    character.addItem(instance);
    this.save();
    return instance;
  }

  deleteCharacterItem(characterName: string, instanceId: string): boolean {
    const character = this.getCharacter(characterName);
    if (character === null) return false;
    if (character.removeItem(String(instanceId ?? "").trim())) {
      this.save();
      return true;
    }
    return false;
  }

  characterItemDisplayName(
    characterName: string,
    instance: CharacterItem,
  ): string {
    const character = this.getCharacter(characterName);
    if (character === null || instance === null) return "";
    const record = this.magicItems[instance.itemId] ?? {};
    const base = String(record.name ?? "").trim() || instance.itemId;
    const count = character.items.filter(
      (other) => other.itemId === instance.itemId,
    ).length;
    if (count <= 1) return base;
    return `${base} №${instance.number}`;
  }

  setCharacterItemChargesEnabled(
    characterName: string,
    instanceId: string,
    enabled: boolean,
  ): CharacterItem | null {
    const instance = this.getCharacterItem(characterName, instanceId);
    if (instance === null) return null;
    const value = Boolean(enabled);
    if (value) {
      if (!instance.chargesMaxManual) {
        const record = this.getMagicItem(instance.itemId) ?? ({} as MagicItemRecord);
        let maximum = chargesMaxValue(record.charges_max);
        if (maximum <= 0 && record.blocks) {
          const [, parsedMax] = parseChargeBlocks(record.blocks);
          maximum = chargesMaxValue(parsedMax);
        }
        if (maximum > 0) {
          instance.chargesMax = maximum;
        }
      }
      if (!instance.chargesEnabled) {
        instance.chargesCurrent = 0;
      }
      instance.chargesEnabled = true;
    } else {
      instance.chargesEnabled = false;
    }
    instance.chargesManual = true;
    instance.chargesCurrent = clampCharges(
      instance.chargesCurrent,
      instance.chargesMax,
    );
    this.save();
    return instance;
  }

  setCharacterItemChargesCurrent(
    characterName: string,
    instanceId: string,
    value: number,
  ): CharacterItem | null {
    const instance = this.getCharacterItem(characterName, instanceId);
    if (instance === null || typeof value === "boolean") return null;
    const number = intValue(value, NaN);
    if (Number.isNaN(number)) return null;
    instance.chargesCurrent = clampCharges(number, instance.chargesMax);
    this.save();
    return instance;
  }

  setCharacterItemChargesMax(
    characterName: string,
    instanceId: string,
    value: number | null,
  ): CharacterItem | null {
    const instance = this.getCharacterItem(characterName, instanceId);
    if (instance === null || typeof value === "boolean") return null;
    let number: number;
    if (value === null) {
      number = 0;
    } else {
      number = intValue(value, NaN);
      if (Number.isNaN(number)) return null;
    }
    instance.chargesMax = chargesMaxValue(number);
    instance.chargesMaxManual = true;
    instance.chargesCurrent = clampCharges(
      instance.chargesCurrent,
      instance.chargesMax,
    );
    this.save();
    return instance;
  }

  characterItemChargesText(instance: CharacterItem): string {
    if (instance === null || !instance.chargesEnabled) return "";
    return chargesDisplay(instance.chargesCurrent, instance.chargesMax);
  }

  characterItemRarityVariants(instance: CharacterItem): string[] {
    if (instance === null) return [];
    const record = this.magicItems[instance.itemId] ?? {};
    const blocks = record.blocks ?? [];
    if (!itemRarity.isVarying(record.rarities ?? [], blocks)) return [];
    return itemRarity.variants(blocks);
  }

  setCharacterItemRarity(
    characterName: string,
    instanceId: string,
    rarity: string,
  ): CharacterItem | null {
    const instance = this.getCharacterItem(characterName, instanceId);
    if (instance === null) return null;
    const value = String(rarity ?? "").trim();
    if (!value) {
      instance.rarity = "";
      this.save();
      return instance;
    }
    const record = this.magicItems[instance.itemId] ?? {};
    const blocks = record.blocks ?? [];
    if (!itemRarity.isVarying(record.rarities ?? [], blocks)) return null;
    if (!itemRarity.variants(blocks).includes(value)) return null;
    instance.rarity = value;
    this.save();
    return instance;
  }

  private usedMagicItemIds(): Set<string> {
    const used = new Set<string>();
    for (const character of this.characters) {
      for (const instance of character.items) {
        if (instance.itemId) used.add(instance.itemId);
      }
    }
    return used;
  }

  pruneMagicItems(): void {
    const used = this.usedMagicItemIds();
    for (const key of Object.keys(this.magicItems)) {
      if (!used.has(key)) delete this.magicItems[key];
    }
  }

  // ---------- Боевые сцены ----------

  listScenes(): Scene[] {
    return [...this.scenes];
  }

  getScene(sceneId: string): Scene | null {
    for (const scene of this.scenes) {
      if (String(scene.id ?? "") === String(sceneId ?? "")) return scene;
    }
    return null;
  }

  createScene(name: string | null = null): Scene {
    let title = String(name ?? "").trim();
    if (!title) title = `Боевая сцена ${this.scenes.length + 1}`;
    const scene: Scene = { id: randomId(), name: title, creatures: [] };
    this.scenes.push(scene);
    this.save();
    return scene;
  }

  renameScene(sceneId: string, name: string): Scene | null {
    const scene = this.getScene(sceneId);
    const title = String(name ?? "").trim();
    if (scene === null || !title) return null;
    scene.name = title;
    this.save();
    return scene;
  }

  deleteScene(sceneId: string): boolean {
    const before = this.scenes.length;
    this.scenes = this.scenes.filter(
      (scene) => String(scene.id ?? "") !== String(sceneId ?? ""),
    );
    if (this.scenes.length === before) return false;
    this.save();
    return true;
  }

  deleteSceneCreature(sceneId: string, index: number): Scene | null {
    const scene = this.getScene(sceneId);
    if (scene === null) return null;
    const position = intValue(index, -1);
    const creatures = scene.creatures ?? [];
    if (position < 0 || position >= creatures.length) return null;
    creatures.splice(position, 1);
    this.save();
    return scene;
  }

  addSceneCreature(
    sceneId: string,
    link: string,
    name: string,
    maxHp: number | null = null,
  ): Scene | null {
    const scene = this.getScene(sceneId);
    if (scene === null) return null;
    const key = creaturePath(link) || String(link ?? "").trim();
    if (!key) return null;
    const title = String(name ?? "").trim() || key;
    let maxValue = intValue(maxHp, -1);
    if (maxValue <= 0) maxValue = -1;
    if (!scene.creatures) scene.creatures = [];
    scene.creatures.push({
      id: randomId(),
      type: "creature",
      link: key,
      name: title,
      hp: maxValue > 0 ? maxValue : -1,
      max_hp: maxValue,
      dead: false,
      initiative: 0,
      number: 0,
    });
    ensureSceneCreatureNumbers(scene.creatures);
    sortSceneCreatures(scene);
    this.save();
    return scene;
  }

  addScenePlayer(
    sceneId: string,
    name: string,
    maxHp: number,
  ): Scene | null {
    const scene = this.getScene(sceneId);
    const title = String(name ?? "").trim();
    if (scene === null || !title) return null;
    const maximum = intValue(maxHp, -1);
    if (maximum <= 0) return null;
    if (!scene.creatures) scene.creatures = [];
    scene.creatures.push({
      id: randomId(),
      type: "player",
      link: "",
      name: title,
      hp: maximum,
      max_hp: maximum,
      dead: false,
      initiative: 0,
      number: 0,
    });
    ensureSceneCreatureNumbers(scene.creatures);
    sortSceneCreatures(scene);
    this.save();
    return scene;
  }

  setSceneCreatureHp(
    sceneId: string,
    index: number,
    hp: number,
  ): SceneCreature | null {
    const scene = this.getScene(sceneId);
    if (scene === null) return null;
    const position = intValue(index, -1);
    const creatures = scene.creatures ?? [];
    if (position < 0 || position >= creatures.length) return null;
    const creature = creatures[position];
    const maxHp = intValue(creature.max_hp, -1);
    if (maxHp <= 0) return null;
    const value = intValue(hp, NaN);
    if (Number.isNaN(value)) return null;
    creature.hp = Math.max(0, Math.min(value, maxHp));
    creature.dead = creature.hp <= 0;
    this.save();
    return creature;
  }

  setSceneCreatureInitiative(
    sceneId: string,
    index: number,
    initiative: number,
  ): Scene | null {
    const scene = this.getScene(sceneId);
    if (scene === null) return null;
    const position = intValue(index, -1);
    const creatures = scene.creatures ?? [];
    if (position < 0 || position >= creatures.length) return null;
    creatures[position].initiative = initiativeValue(initiative);
    sortSceneCreatures(scene);
    this.save();
    return scene;
  }

  setSceneCreatureInitiativeById(
    sceneId: string,
    creatureId: string,
    initiative: number,
  ): Scene | null {
    const scene = this.getScene(sceneId);
    if (scene === null || !creatureId) return null;
    for (const creature of scene.creatures ?? []) {
      if (String(creature.id ?? "") === String(creatureId)) {
        creature.initiative = initiativeValue(initiative);
        sortSceneCreatures(scene);
        this.save();
        return scene;
      }
    }
    return null;
  }

  clearSceneInitiative(sceneId: string): Scene | null {
    const scene = this.getScene(sceneId);
    if (scene === null) return null;
    for (const creature of scene.creatures ?? []) {
      creature.initiative = 0;
    }
    sortSceneCreatures(scene);
    this.save();
    return scene;
  }

  /** Заполняет здоровье существ по соответствию ссылка → максимальное HP. */
  fillSceneHealth(
    sceneId: string,
    maxByLink: Record<string, number>,
  ): number {
    const scene = this.getScene(sceneId);
    if (scene === null || !maxByLink) return 0;
    let changed = 0;
    for (const creature of scene.creatures ?? []) {
      if (creature.max_hp > 0) continue;
      const maxHp = maxByLink[creature.link];
      if (maxHp != null && maxHp > 0) {
        creature.max_hp = maxHp;
        creature.hp = maxHp;
        creature.dead = false;
        changed += 1;
      }
    }
    if (changed > 0) {
      this.save();
    }
    return changed;
  }

  // ---------- Общее хранилище описаний ----------

  getDescription(spell: Spell): Block[] {
    for (const key of spell.descriptionKeys()) {
      const value = this.descriptions[key];
      if (value && value.length) return value;
    }
    return [];
  }

  setDescription(spell: Spell, blocks: Block[]): void {
    const sanitized = sanitizeBlocks(blocks);
    if (!sanitized.length) return;
    const key = spell.key();
    if (key) this.descriptions[key] = sanitized;
  }

  isSpellOwned(spell: Spell): boolean {
    const wanted = new Set(spell.descriptionKeys());
    if (wanted.size === 0) return false;
    for (const character of this.characters) {
      for (const candidate of character.spells) {
        if (candidate.descriptionKeys().some((k) => wanted.has(k))) {
          return true;
        }
      }
    }
    return false;
  }

  private usedDescriptionKeys(): Set<string> {
    const used = new Set<string>();
    for (const character of this.characters) {
      for (const spell of character.spells) {
        for (const key of spell.descriptionKeys()) used.add(key);
      }
    }
    return used;
  }

  pruneDescriptions(): void {
    const used = this.usedDescriptionKeys();
    for (const key of Object.keys(this.descriptions)) {
      if (!used.has(key)) delete this.descriptions[key];
    }
  }

  // ---------- Общее хранилище существ ----------

  getCreature(
    path: string,
  ): { name: string; link: string; blocks: Block[] } | null {
    const key = creaturePath(path);
    if (!key) return null;
    return this.creatures[key] ?? null;
  }

  setCreature(path: string, name: string, blocks: Block[]): void {
    const key = creaturePath(path);
    if (!key) return;
    const sanitized = sanitizeBlocks(blocks);
    if (!sanitized.length) return;
    let title = String(name ?? "").trim();
    if (!title) title = String(this.creatures[key]?.name ?? "").trim();
    if (!title) title = key;
    this.creatures[key] = { name: title, link: key, blocks: sanitized };
  }

  hasCreature(path: string): boolean {
    return this.getCreature(path) !== null;
  }

  private usedCreaturePaths(): Set<string> {
    const used = new Set<string>();
    for (const blocks of Object.values(this.descriptions)) {
      for (const path of Object.keys(creatureLinks(blocks))) {
        used.add(path);
      }
    }
    for (const scene of this.scenes) {
      for (const item of scene.creatures ?? []) {
        const link = creaturePath(item.link) || String(item.link ?? "").trim();
        if (link) used.add(link);
      }
    }
    return used;
  }

  pruneCreatures(): void {
    const used = this.usedCreaturePaths();
    for (const key of Object.keys(this.creatures)) {
      if (!used.has(key)) delete this.creatures[key];
    }
  }

  // ---------- Сериализация (формат version 2) ----------

  serialize(): StoreData {
    this.pruneDescriptions();
    this.pruneCreatures();
    for (const character of this.characters) {
      if (!character.id) character.id = randomId();
      normalizeCharacterItems(character);
    }
    this.pruneMagicItems();
    for (const scene of this.scenes) {
      ensureSceneCreatureNumbers(scene.creatures ?? []);
    }
    return {
      version: SAVE_VERSION,
      characters: this.characters.map((character) => ({
        id: character.id,
        name: character.name,
        spells: character.spells.map((spell) => ({
          id: spell.spellId,
          name: spell.name,
          level: spell.level,
          is_curse: spell.isCurse,
          link: spell.link,
        })),
        items: character.items.map((instance) => ({
          id: instance.id,
          item_id: instance.itemId,
          character_id: instance.characterId,
          number: instance.number,
          charges_enabled: Boolean(instance.chargesEnabled),
          charges_manual: Boolean(instance.chargesManual),
          charges_current: intValue(instance.chargesCurrent, 0),
          charges_max: intValue(instance.chargesMax, 0),
          charges_max_manual: Boolean(instance.chargesMaxManual),
          rarity: String(instance.rarity ?? ""),
        })),
      })),
      descriptions: Object.fromEntries(
        Object.entries(this.descriptions).map(([key, blocks]) => [
          key,
          storedValue(blocks),
        ]),
      ),
      creatures: Object.fromEntries(
        Object.entries(this.creatures).map(([path, item]) => [
          path,
          {
            name: String(item.name ?? ""),
            link: path,
            blocks: storedValue(item.blocks),
          },
        ]),
      ),
      magic_items: Object.fromEntries(
        Object.entries(this.magicItems).map(([key, record]) => [
          key,
          {
            name: String(record.name ?? ""),
            link: String(record.link ?? ""),
            types: [...(record.types ?? [])],
            rarities: [...(record.rarities ?? [])],
            attunements: [...(record.attunements ?? [])],
            charges_detected: Boolean(record.charges_detected),
            charges_max: chargesMaxValue(record.charges_max),
            blocks: storedValue(record.blocks ?? []),
          },
        ]),
      ),
      scenes: this.scenes.map((scene) => ({
        id: String(scene.id ?? ""),
        name: String(scene.name ?? ""),
        creatures: (scene.creatures ?? []).map((item) => ({
          id: String(item.id ?? randomId()),
          type: String(item.type ?? "") === "player" ? "player" : "creature",
          link: String(item.link ?? ""),
          name: String(item.name ?? ""),
          hp: intValue(item.hp, -1),
          max_hp: intValue(item.max_hp, -1),
          dead: Boolean(item.dead),
          initiative: initiativeValue(item.initiative),
          number: sceneCreatureNumber(item.number),
        })),
      })),
    };
  }

  /** Заполняет состояние из данных (порт _load_data). Возвращает, была ли миграция. */
  deserialize(data: unknown): boolean {
    const descriptions: Record<string, Block[]> = {};
    const creatures: Record<string, { name: string; link: string; blocks: Block[] }> =
      {};
    const magicItems: Record<string, MagicItemRecord> = {};
    const scenes: Scene[] = [];
    let migrated = false;

    let items: unknown[];
    if (Array.isArray(data)) {
      items = data;
      migrated = true;
    } else if (data && typeof data === "object") {
      const obj = data as Record<string, unknown>;
      items = Array.isArray(obj.characters) ? obj.characters : [];
      const rawDescriptions = obj.descriptions;
      if (rawDescriptions && typeof rawDescriptions === "object") {
        for (const [key, value] of Object.entries(
          rawDescriptions as Record<string, unknown>,
        )) {
          const blocks = blocksFromStored(value);
          if (blocks.length) descriptions[key] = blocks;
        }
      }
      const rawScenes = obj.scenes;
      if (Array.isArray(rawScenes)) {
        for (const item of rawScenes) {
          if (!item || typeof item !== "object") continue;
          const s = item as Record<string, unknown>;
          const sceneId = String(s.id ?? "").trim() || randomId();
          const title = String(s.name ?? "").trim();
          const entries: SceneCreature[] = [];
          for (const rawCreature of (s.creatures as unknown[]) ?? []) {
            if (!rawCreature || typeof rawCreature !== "object") continue;
            const c = rawCreature as Record<string, unknown>;
            const kind = String(c.type ?? "") === "player" ? "player" : "creature";
            const path =
              creaturePath(c.link) || String(c.link ?? "").trim();
            if (!path && kind !== "player") continue;
            let maxHp = intValue(c.max_hp, -1);
            if (maxHp <= 0) maxHp = -1;
            let hp: number;
            if (maxHp > 0) {
              hp = intValue(c.hp, maxHp);
              hp = Math.max(0, Math.min(hp, maxHp));
            } else {
              hp = -1;
            }
            let titleValue = String(c.name ?? "").trim();
            if (!titleValue && kind !== "player") titleValue = path;
            if (!titleValue) continue;
            let identifier = String(c.id ?? "").trim();
            if (!identifier) {
              identifier = randomId();
              migrated = true;
            }
            const initiative = initiativeValue(c.initiative);
            if (!("initiative" in c)) migrated = true;
            const rawNumber = c.number;
            const number = sceneCreatureNumber(rawNumber);
            if (rawNumber !== number) migrated = true;
            entries.push({
              id: identifier,
              type: kind,
              link: path,
              name: titleValue,
              hp,
              max_hp: maxHp,
              dead: maxHp > 0 && hp <= 0,
              initiative,
              number,
            });
          }
          const sceneValue: Scene = {
            id: sceneId,
            name: title || `Боевая сцена ${scenes.length + 1}`,
            creatures: entries,
          };
          sortSceneCreatures(sceneValue);
          if (ensureSceneCreatureNumbers(entries)) migrated = true;
          scenes.push(sceneValue);
        }
      }
      const rawCreatures = obj.creatures;
      if (rawCreatures && typeof rawCreatures === "object") {
        for (const [key, value] of Object.entries(
          rawCreatures as Record<string, unknown>,
        )) {
          if (!value || typeof value !== "object") continue;
          const v = value as Record<string, unknown>;
          const path = creaturePath(v.link ?? key);
          if (!path) continue;
          const blocks = blocksFromStored(v.blocks);
          if (!blocks.length) continue;
          const title = String(v.name ?? "").trim() || path;
          creatures[path] = { name: title, link: path, blocks };
        }
      }
      const rawMagicItems = obj.magic_items;
      if (rawMagicItems && typeof rawMagicItems === "object") {
        for (const [key, value] of Object.entries(
          rawMagicItems as Record<string, unknown>,
        )) {
          if (!value || typeof value !== "object") continue;
          const v = value as Record<string, unknown>;
          let itemKey = itemId(key);
          if (!itemKey) itemKey = itemId(v.link ?? "");
          if (!itemKey) continue;
          const blocks = blocksFromStored(v.blocks);
          const title = String(v.name ?? "").trim() || itemKey;
          const linkValue =
            itemPath(v.link) || String(v.link ?? "").trim();
          let detected: boolean;
          let maximum: number;
          if (blocks.length) {
            [detected, maximum] = parseChargeBlocks(blocks);
          } else {
            detected = Boolean(v.charges_detected);
            maximum = chargesMaxValue(v.charges_max);
          }
          magicItems[itemKey] = {
            name: title,
            link: linkValue,
            types: ((v.types as unknown[]) ?? []).map((x) => String(x)),
            rarities: ((v.rarities as unknown[]) ?? []).map((x) => String(x)),
            attunements: ((v.attunements as unknown[]) ?? []).map((x) =>
              String(x),
            ),
            charges_detected: Boolean(detected),
            charges_max: chargesMaxValue(maximum),
            blocks,
          };
        }
      }
    } else {
      return false;
    }

    const characters: Character[] = [];
    for (const item of items) {
      if (!item || typeof item !== "object") continue;
      const obj = item as Record<string, unknown>;
      const character = new Character(String(obj.name ?? ""));
      const rawCharacterId = String(obj.id ?? "").trim();
      if (rawCharacterId) {
        character.id = rawCharacterId;
      } else {
        migrated = true;
      }
      for (const rawInstance of (obj.items as unknown[]) ?? []) {
        if (!rawInstance || typeof rawInstance !== "object") continue;
        const ri = rawInstance as Record<string, unknown>;
        const instanceItemId = itemId(ri.item_id ?? ri.link ?? "");
        if (!instanceItemId) continue;
        let instanceId = String(ri.id ?? "").trim();
        if (!instanceId) {
          instanceId = randomId();
          migrated = true;
        }
        let ownerId = String(ri.character_id ?? "").trim();
        if (ownerId !== character.id) {
          ownerId = character.id;
          migrated = true;
        }
        const rawNumber = ri.number;
        let number = intValue(rawNumber, 0);
        if (number < 0) number = 0;
        if (rawNumber !== number) migrated = true;
        const chargeKeys = [
          "charges_enabled",
          "charges_manual",
          "charges_current",
          "charges_max",
        ];
        const missingCharges = chargeKeys.some((k) => !(k in ri));
        const record = magicItems[instanceItemId] ?? ({} as MagicItemRecord);
        let chargesEnabled: boolean;
        let chargesManual: boolean;
        let chargesCurrent: number;
        let chargesMax: number;
        let chargesMaxManual: boolean;
        if (chargeKeys.every((k) => !(k in ri))) {
          chargesEnabled = Boolean(record.charges_detected);
          chargesManual = false;
          chargesCurrent = 0;
          chargesMax = chargesMaxValue(record.charges_max);
          chargesMaxManual = false;
        } else {
          chargesEnabled = Boolean(ri.charges_enabled);
          chargesManual = Boolean(ri.charges_manual);
          chargesMaxManual = Boolean(ri.charges_max_manual);
          if (!("charges_max_manual" in ri)) migrated = true;
          chargesMax = chargesMaxValue(ri.charges_max);
          const rawCurrent = ri.charges_current;
          chargesCurrent = clampCharges(intValue(rawCurrent, 0), chargesMax);
          if (rawCurrent !== chargesCurrent) migrated = true;
        }
        if (missingCharges) migrated = true;
        const rarityValue = String(ri.rarity ?? "").trim();
        if (!("rarity" in ri)) migrated = true;
        character.addItem(
          new CharacterItem(
            instanceId,
            instanceItemId,
            ownerId,
            number,
            chargesEnabled,
            chargesManual,
            chargesCurrent,
            chargesMax,
            chargesMaxManual,
            rarityValue,
          ),
        );
      }
      if (normalizeCharacterItems(character)) migrated = true;
      for (const spellData of (obj.spells as unknown[]) ?? []) {
        if (!spellData || typeof spellData !== "object") continue;
        const sd = spellData as Record<string, unknown>;
        const spell = new Spell(
          sd.id as number | string,
          String(sd.name ?? ""),
          intValue(sd.level, 1),
          Boolean(sd.is_curse),
          String(sd.link ?? ""),
        );
        const oldDescription = sd.description ?? "";
        if (oldDescription) {
          const key = spell.key();
          const blocks = blocksFromStored(oldDescription);
          if (key && blocks.length) descriptions[key] = blocks;
        }
        if (!character.spells.some((candidate) => sameSpell(candidate, spell))) {
          character.addSpell(spell);
        }
      }
      characters.push(character);
    }

    this.characters = characters;
    this.descriptions = descriptions;
    this.creatures = creatures;
    this.magicItems = magicItems;
    this.scenes = scenes;
    this.pruneDescriptions();
    this.pruneCreatures();
    this.pruneMagicItems();
    return migrated;
  }

  // ---------- Сохранение/загрузка ----------

  save(): Promise<void> {
    this.saveChain = this.saveChain
      .then(() => this.persistNow())
      .catch((error) => {
        this.lastError = error;
      });
    return this.saveChain;
  }

  private async persistNow(): Promise<void> {
    if (!this.adapter) return;
    const data = this.serialize();
    await this.adapter.write(data);
  }

  async load(): Promise<void> {
    if (!this.adapter) return;
    const data = await this.adapter.read();
    if (data != null) {
      const migrated = this.deserialize(data);
      if (migrated) {
        await this.save();
      }
    }
  }

  /** Безопасно заменяет все данные: сначала сохраняет, затем обновляет память. */
  async restore(data: StoreData): Promise<void> {
    if (this.adapter) {
      await this.adapter.write(data);
    }
    this.deserialize(data);
  }
}
