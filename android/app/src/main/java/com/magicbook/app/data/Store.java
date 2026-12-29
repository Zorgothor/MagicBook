package com.magicbook.app.data;

import com.magicbook.app.DescriptionBlock;
import com.magicbook.app.ItemCharges;
import com.magicbook.app.ItemRarity;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.regex.Pattern;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/* loaded from: classes2.dex */
public class Store {
    public static final int SAVE_VERSION = 2;
    private final File backup;
    private final File file;
    public final List<Character> characters = new ArrayList();
    public final Map<String, List<DescriptionBlock>> descriptions = new LinkedHashMap();
    public final Map<String, Creature> creatures = new LinkedHashMap();
    public final Map<String, MagicItemInfo> magicItems = new LinkedHashMap();
    public final List<Scene> scenes = new ArrayList();

    public static class Creature {
        public final List<DescriptionBlock> blocks = new ArrayList();
        public String link;
        public String name;
    }

    public static class CharacterItem {
        public String id;
        public String itemId;
        public String characterId;
        public int number;
        public boolean chargesEnabled;
        public boolean chargesManual;
        public int chargesCurrent;
        public int chargesMax;
        public boolean chargesMaxManual;
        public String rarity;

        public CharacterItem(String id, String itemId, String characterId,
                             int number, boolean chargesEnabled,
                             boolean chargesManual, int chargesCurrent,
                             int chargesMax) {
            this(id, itemId, characterId, number, chargesEnabled,
                    chargesManual, chargesCurrent, chargesMax, false, "");
        }

        public CharacterItem(String id, String itemId, String characterId,
                             int number, boolean chargesEnabled,
                             boolean chargesManual, int chargesCurrent,
                             int chargesMax, boolean chargesMaxManual) {
            this(id, itemId, characterId, number, chargesEnabled,
                    chargesManual, chargesCurrent, chargesMax,
                    chargesMaxManual, "");
        }

        public CharacterItem(String id, String itemId, String characterId,
                             int number, boolean chargesEnabled,
                             boolean chargesManual, int chargesCurrent,
                             int chargesMax, boolean chargesMaxManual,
                             String rarity) {
            this.id = id;
            this.itemId = itemId;
            this.characterId = characterId;
            this.number = number;
            this.chargesEnabled = chargesEnabled;
            this.chargesManual = chargesManual;
            this.chargesMaxManual = chargesMaxManual;
            this.chargesMax = ItemCharges.normalizeMax(chargesMax);
            this.chargesCurrent = ItemCharges.clamp(
                    chargesCurrent, this.chargesMax);
            this.rarity = rarity == null ? "" : rarity.trim();
        }
    }

    public static class MagicItemInfo {
        public String name = "";
        public String link = "";
        public final List<String> types = new ArrayList();
        public final List<String> rarities = new ArrayList();
        public final List<String> attunements = new ArrayList();
        public boolean chargesDetected;
        public int chargesMax;
        public final List<DescriptionBlock> blocks = new ArrayList();
    }

    public static final int MAX_INITIATIVE = 99;

    public static class SceneCreature {
        public String id;
        public String type;
        public String link;
        public String name;
        public int hp;
        public int maxHp;
        public boolean dead;
        public int initiative;
        public int number;

        public SceneCreature(String link, String name) {
            this("creature", link, name, -1);
        }

        public SceneCreature(String link, String name, int maxHp) {
            this("creature", link, name, maxHp);
        }

        public SceneCreature(String type, String link, String name, int maxHp) {
            this.id = java.util.UUID.randomUUID().toString();
            this.type = "player".equals(type) ? "player" : "creature";
            this.link = link == null ? "" : link;
            this.name = name == null ? "" : name;
            this.maxHp = maxHp > 0 ? maxHp : -1;
            this.hp = this.maxHp;
            this.dead = false;
            this.initiative = 0;
            this.number = 0;
        }
    }

    public static boolean isPlayer(SceneCreature creature) {
        return creature != null && "player".equals(creature.type);
    }

    private static void sortScene(Scene scene) {
        if (scene == null) {
            return;
        }
        java.util.Collections.sort(scene.creatures,
                new java.util.Comparator<SceneCreature>() {
                    @Override
                    public int compare(SceneCreature first,
                                       SceneCreature second) {
                        int initiativeFirst = clampInitiative(
                                first.initiative);
                        int initiativeSecond = clampInitiative(
                                second.initiative);
                        if (initiativeFirst != initiativeSecond) {
                            return initiativeSecond - initiativeFirst;
                        }
                        String nameFirst = first.name == null ? ""
                                : first.name.toLowerCase(java.util.Locale.ROOT);
                        String nameSecond = second.name == null ? ""
                                : second.name.toLowerCase(java.util.Locale.ROOT);
                        return nameFirst.compareTo(nameSecond);
                    }
                });
    }

    private static int clampInitiative(int value) {
        if (value < 0) {
            return 0;
        }
        return value > MAX_INITIATIVE ? MAX_INITIATIVE : value;
    }

    public static List<SceneCreature> initiativeOrder(Scene scene) {
        List<SceneCreature> order = new ArrayList<>();
        if (scene == null) {
            return order;
        }
        for (SceneCreature creature : scene.creatures) {
            if (creature.initiative <= 0) {
                continue;
            }
            if (!isPlayer(creature) && creature.maxHp > 0
                    && creature.hp <= 0) {
                continue;
            }
            order.add(creature);
        }
        java.util.Collections.sort(order,
                new java.util.Comparator<SceneCreature>() {
                    @Override
                    public int compare(SceneCreature first,
                                       SceneCreature second) {
                        if (first.initiative != second.initiative) {
                            return second.initiative - first.initiative;
                        }
                        String nameFirst = first.name == null ? ""
                                : first.name.toLowerCase(java.util.Locale.ROOT);
                        String nameSecond = second.name == null ? ""
                                : second.name.toLowerCase(java.util.Locale.ROOT);
                        return nameFirst.compareTo(nameSecond);
                    }
                });
        return order;
    }

    public static class Scene {
        public final List<SceneCreature> creatures = new ArrayList();
        public String id;
        public String name;

        public Scene(String id, String name) {
            this.id = id;
            this.name = name;
        }
    }

    public static class Character {
        public String id;
        public String name;
        public final List<Spell> spells = new ArrayList();
        public final List<CharacterItem> items = new ArrayList();

        Character(String name) {
            this.id = UUID.randomUUID().toString();
            this.name = name;
        }
    }

    public Store(File file) {
        this.file = file;
        this.backup = file == null ? null : new File(file.getParentFile(), backupName(file));
        load();
    }

    private static String backupName(File source) {
        String name = source.getName();
        int dot = name.lastIndexOf(46);
        String base = dot > 0 ? name.substring(0, dot) : name;
        return base + ".backup.json";
    }

    public Character getCharacter(String name) {
        for (Character character : this.characters) {
            if (character.name.equals(name)) {
                return character;
            }
        }
        return null;
    }

    public Character createCharacter(String name) {
        Character existing = getCharacter(name);
        if (existing != null) {
            return existing;
        }
        Character character = new Character(name);
        this.characters.add(character);
        save();
        return character;
    }

    // ---------- Магические предметы персонажа ----------

    private static void setTitles(List<String> target, List<String> values) {
        if (values == null) {
            return;
        }
        List<String> cleaned = new ArrayList<>();
        for (String value : values) {
            if (value == null) {
                continue;
            }
            String text = value.trim();
            if (!text.isEmpty() && !cleaned.contains(text)) {
                cleaned.add(text);
            }
        }
        if (!cleaned.isEmpty() || target.isEmpty()) {
            target.clear();
            target.addAll(cleaned);
        }
    }

    private MagicItemInfo ensureMagicItem(String key) {
        MagicItemInfo info = this.magicItems.get(key);
        if (info == null) {
            info = new MagicItemInfo();
            this.magicItems.put(key, info);
        }
        return info;
    }

    private static void refreshMagicItemCharges(MagicItemInfo info) {
        if (info == null || info.blocks.isEmpty()) {
            return;
        }
        ItemCharges.Result result =
                ItemCharges.parse(info.blocks);
        info.chargesDetected = result.detected;
        info.chargesMax = ItemCharges.normalizeMax(
                result.max);
    }

    private void propagateItemCharges(String itemId, MagicItemInfo info) {
        if (itemId == null || itemId.isEmpty() || info == null) {
            return;
        }
        int maximum = ItemCharges.normalizeMax(
                info.chargesMax);
        for (Character character : this.characters) {
            for (CharacterItem instance : character.items) {
                if (instance == null || !itemId.equals(instance.itemId)) {
                    continue;
                }
                if (maximum > 0 && !instance.chargesMaxManual) {
                    instance.chargesMax = maximum;
                }
                if (!instance.chargesManual) {
                    if (info.chargesDetected && !instance.chargesEnabled) {
                        instance.chargesEnabled = true;
                        instance.chargesCurrent = 0;
                    } else if (!info.chargesDetected
                            && instance.chargesEnabled) {
                        instance.chargesEnabled = false;
                    }
                }
                instance.chargesCurrent = ItemCharges.clamp(
                        instance.chargesCurrent, instance.chargesMax);
            }
        }
    }

    public List<CharacterItem> getCharacterItems(String characterName) {
        Character character = getCharacter(characterName);
        if (character == null) {
            return new ArrayList<>();
        }
        return new ArrayList<>(character.items);
    }

    public CharacterItem getCharacterItem(String characterName,
                                          String instanceId) {
        Character character = getCharacter(characterName);
        String key = instanceId == null ? "" : instanceId.trim();
        if (character == null || key.isEmpty()) {
            return null;
        }
        for (CharacterItem instance : character.items) {
            if (key.equals(instance.id)) {
                return instance;
            }
        }
        return null;
    }

    public MagicItemInfo getMagicItemInfo(String itemId) {
        String key = DescriptionBlock.itemId(itemId);
        if (key.isEmpty()) {
            return null;
        }
        return this.magicItems.get(key);
    }

    public boolean hasMagicItemInfo(String itemId) {
        return getMagicItemInfo(itemId) != null;
    }

    public CharacterItem addCharacterItem(String characterName, String itemId,
                                          String name, String link,
                                          List<String> types,
                                          List<String> rarities,
                                          List<String> attunements) {
        Character character = getCharacter(characterName);
        String key = DescriptionBlock.itemId(itemId);
        if (character == null || key.isEmpty()) {
            return null;
        }
        if (character.id == null || character.id.isEmpty()) {
            character.id = UUID.randomUUID().toString();
        }
        MagicItemInfo info = ensureMagicItem(key);
        if (name != null && !name.trim().isEmpty()) {
            info.name = name.trim();
        }
        if (info.name == null || info.name.trim().isEmpty()) {
            info.name = key;
        }
        if (link != null) {
            String path = DescriptionBlock.itemPath(link);
            String value = path.isEmpty() ? link.trim() : path;
            if (!value.isEmpty()) {
                info.link = value;
            }
        }
        setTitles(info.types, types);
        setTitles(info.rarities, rarities);
        setTitles(info.attunements, attunements);
        refreshMagicItemCharges(info);
        int maxNumber = 0;
        for (CharacterItem existing : character.items) {
            if (key.equals(existing.itemId) && existing.number > maxNumber) {
                maxNumber = existing.number;
            }
        }
        CharacterItem instance = new CharacterItem(
                UUID.randomUUID().toString(), key, character.id,
                maxNumber + 1, info.chargesDetected, false, 0,
                info.chargesMax);
        character.items.add(instance);
        propagateItemCharges(key, info);
        save();
        return instance;
    }

    public MagicItemInfo cacheMagicItem(String itemId, String name,
                                        String link,
                                        List<DescriptionBlock> blocks) {
        String key = DescriptionBlock.itemId(itemId);
        if (key.isEmpty()) {
            return null;
        }
        MagicItemInfo info = ensureMagicItem(key);
        if (name != null && !name.trim().isEmpty()
                && (info.name == null || info.name.trim().isEmpty())) {
            info.name = name.trim();
        }
        if (info.name == null || info.name.trim().isEmpty()) {
            info.name = key;
        }
        if (link != null) {
            String path = DescriptionBlock.itemPath(link);
            String value = path.isEmpty() ? link.trim() : path;
            if (!value.isEmpty()) {
                info.link = value;
            }
        }
        if (blocks != null) {
            List<DescriptionBlock> sanitized =
                    DescriptionBlock.sanitize(blocks);
            if (!sanitized.isEmpty()) {
                info.blocks.clear();
                info.blocks.addAll(sanitized);
                refreshMagicItemCharges(info);
            }
        }
        propagateItemCharges(key, info);
        save();
        return info;
    }

    public CharacterItem setCharacterItemChargesEnabled(
            String characterName, String instanceId, boolean enabled) {
        CharacterItem instance = getCharacterItem(characterName, instanceId);
        if (instance == null) {
            return null;
        }
        if (enabled) {
            if (!instance.chargesMaxManual) {
                MagicItemInfo info = getMagicItemInfo(instance.itemId);
                int maximum = info == null ? 0
                        : ItemCharges.normalizeMax(info.chargesMax);
                if (maximum <= 0 && info != null && !info.blocks.isEmpty()) {
                    ItemCharges.Result result =
                            ItemCharges.parse(info.blocks);
                    maximum = ItemCharges.normalizeMax(result.max);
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
        instance.chargesCurrent = ItemCharges.clamp(
                instance.chargesCurrent, instance.chargesMax);
        save();
        return instance;
    }

    public CharacterItem setCharacterItemChargesCurrent(
            String characterName, String instanceId, int value) {
        CharacterItem instance = getCharacterItem(characterName, instanceId);
        if (instance == null) {
            return null;
        }
        instance.chargesCurrent = ItemCharges.clamp(
                value, instance.chargesMax);
        save();
        return instance;
    }

    public CharacterItem setCharacterItemChargesMax(
            String characterName, String instanceId, int value) {
        CharacterItem instance = getCharacterItem(characterName, instanceId);
        if (instance == null) {
            return null;
        }
        instance.chargesMax = ItemCharges.normalizeMax(value);
        instance.chargesMaxManual = true;
        instance.chargesCurrent = ItemCharges.clamp(
                instance.chargesCurrent, instance.chargesMax);
        save();
        return instance;
    }

    public CharacterItem setCharacterItemRarity(String characterName,
                                                String instanceId,
                                                String rarity) {
        CharacterItem instance = getCharacterItem(characterName, instanceId);
        if (instance == null) {
            return null;
        }
        String value = rarity == null ? "" : rarity.trim();
        MagicItemInfo info = getMagicItemInfo(instance.itemId);
        if (value.isEmpty()) {
            instance.rarity = "";
            save();
            return instance;
        }
        if (info == null
                || !ItemRarity.isVarying(info.rarities, info.blocks)
                || !ItemRarity.variants(info.blocks).contains(value)) {
            return null;
        }
        instance.rarity = value;
        save();
        return instance;
    }

    public String characterItemChargesText(CharacterItem instance) {
        if (instance == null || !instance.chargesEnabled) {
            return "";
        }
        return ItemCharges.display(
                instance.chargesCurrent, instance.chargesMax);
    }

    public boolean deleteCharacterItem(String characterName,
                                       String instanceId) {
        Character character = getCharacter(characterName);
        String key = instanceId == null ? "" : instanceId.trim();
        if (character == null || key.isEmpty()) {
            return false;
        }
        for (int index = 0; index < character.items.size(); index++) {
            if (key.equals(character.items.get(index).id)) {
                character.items.remove(index);
                save();
                return true;
            }
        }
        return false;
    }

    public String characterItemDisplayName(String characterName,
                                           CharacterItem instance) {
        Character character = getCharacter(characterName);
        if (character == null || instance == null) {
            return "";
        }
        MagicItemInfo info = this.magicItems.get(instance.itemId);
        String base = info != null && info.name != null
                && !info.name.trim().isEmpty()
                ? info.name.trim() : instance.itemId;
        int count = 0;
        for (CharacterItem other : character.items) {
            if (other.itemId.equals(instance.itemId)) {
                count++;
            }
        }
        if (count <= 1) {
            return base;
        }
        return base + " №" + instance.number;
    }

    private static boolean normalizeCharacterItems(Character character) {
        boolean changed = false;
        Set<String> seenIds = new HashSet<>();
        for (CharacterItem instance : character.items) {
            if (instance.id == null || instance.id.isEmpty()
                    || seenIds.contains(instance.id)) {
                instance.id = UUID.randomUUID().toString();
                changed = true;
            }
            seenIds.add(instance.id);
            if (instance.characterId == null
                    || !instance.characterId.equals(character.id)) {
                instance.characterId = character.id;
                changed = true;
            }
            int maxCharges = ItemCharges.normalizeMax(
                    instance.chargesMax);
            if (instance.chargesMax != maxCharges) {
                instance.chargesMax = maxCharges;
                changed = true;
            }
            int currentCharges = ItemCharges.clamp(
                    instance.chargesCurrent, maxCharges);
            if (instance.chargesCurrent != currentCharges) {
                instance.chargesCurrent = currentCharges;
                changed = true;
            }
        }
        Map<String, List<CharacterItem>> groups = new LinkedHashMap<>();
        for (CharacterItem instance : character.items) {
            List<CharacterItem> group = groups.get(instance.itemId);
            if (group == null) {
                group = new ArrayList<>();
                groups.put(instance.itemId, group);
            }
            group.add(instance);
        }
        for (List<CharacterItem> group : groups.values()) {
            Set<Integer> used = new HashSet<>();
            int maxUsed = 0;
            for (CharacterItem instance : group) {
                if (instance.number > 0 && !used.contains(instance.number)) {
                    used.add(instance.number);
                    if (instance.number > maxUsed) {
                        maxUsed = instance.number;
                    }
                } else {
                    instance.number = 0;
                    changed = true;
                }
            }
            int next = maxUsed + 1;
            for (CharacterItem instance : group) {
                if (instance.number <= 0) {
                    instance.number = next++;
                    changed = true;
                }
            }
        }
        return changed;
    }

    private Set<String> usedMagicItemIds() {
        Set<String> used = new HashSet<>();
        for (Character character : this.characters) {
            for (CharacterItem instance : character.items) {
                if (instance.itemId != null && !instance.itemId.isEmpty()) {
                    used.add(instance.itemId);
                }
            }
        }
        return used;
    }

    public void pruneMagicItems() {
        Set<String> used = usedMagicItemIds();
        Iterator<String> iterator = this.magicItems.keySet().iterator();
        while (iterator.hasNext()) {
            if (!used.contains(iterator.next())) {
                iterator.remove();
            }
        }
    }

    public List<Scene> listScenes() {
        return new ArrayList(this.scenes);
    }

    public Scene getScene(String sceneId) {
        for (Scene scene : this.scenes) {
            if (scene.id.equals(sceneId)) {
                return scene;
            }
        }
        return null;
    }

    public Scene createScene(String name) {
        String title = name == null ? "" : name.trim();
        if (title.isEmpty()) {
            title = "Боевая сцена " + (this.scenes.size() + 1);
        }
        Scene scene = new Scene(UUID.randomUUID().toString(), title);
        this.scenes.add(scene);
        save();
        return scene;
    }

    public boolean renameScene(String sceneId, String name) {
        Scene scene = getScene(sceneId);
        String title = name == null ? "" : name.trim();
        if (scene == null || title.isEmpty()) {
            return false;
        }
        scene.name = title;
        save();
        return true;
    }

    public boolean deleteScene(String sceneId) {
        for (int i = 0; i < this.scenes.size(); i++) {
            if (this.scenes.get(i).id.equals(sceneId)) {
                this.scenes.remove(i);
                save();
                return true;
            }
        }
        return false;
    }

    public boolean deleteSceneCreature(String sceneId, int index) {
        Scene scene = getScene(sceneId);
        if (scene == null || index < 0 || index >= scene.creatures.size()) {
            return false;
        }
        scene.creatures.remove(index);
        save();
        return true;
    }

    public boolean renameCharacter(String oldName, String newName) {
        Character character = getCharacter(oldName);
        String title = newName == null ? "" : newName.trim();
        if (character == null || title.isEmpty()) {
            return false;
        }
        if (!title.equals(oldName) && getCharacter(title) != null) {
            return false;
        }
        if (title.equals(character.name)) {
            return true;
        }
        character.name = title;
        save();
        return true;
    }

    public boolean addCreatureToScene(String sceneId, String link, String name) {
        return addCreatureToScene(sceneId, link, name, -1);
    }

    public boolean addCreatureToScene(String sceneId, String link, String name,
                                      int maxHp) {
        Scene scene = getScene(sceneId);
        if (scene == null) {
            return false;
        }
        String key = DescriptionBlock.creaturePath(link);
        if (key.isEmpty()) {
            key = link == null ? "" : link.trim();
        }
        if (key.isEmpty()) {
            return false;
        }
        String title = name == null ? "" : name.trim();
        if (title.isEmpty()) {
            title = key;
        }
        scene.creatures.add(new SceneCreature(key, title, maxHp));
        normalizeSceneCreatureNumbers(scene);
        sortScene(scene);
        save();
        return true;
    }

    public boolean addPlayerToScene(String sceneId, String name, int maxHp) {
        Scene scene = getScene(sceneId);
        String title = name == null ? "" : name.trim();
        if (scene == null || title.isEmpty() || maxHp <= 0) {
            return false;
        }
        scene.creatures.add(new SceneCreature(
                "player", "", title, maxHp));
        normalizeSceneCreatureNumbers(scene);
        sortScene(scene);
        save();
        return true;
    }

    public boolean setSceneCreatureInitiative(String sceneId, int index,
                                               int initiative) {
        Scene scene = getScene(sceneId);
        if (scene == null || index < 0 || index >= scene.creatures.size()) {
            return false;
        }
        scene.creatures.get(index).initiative = clampInitiative(initiative);
        sortScene(scene);
        save();
        return true;
    }

    public boolean setSceneCreatureInitiativeById(String sceneId,
                                                  String creatureId,
                                                  int initiative) {
        Scene scene = getScene(sceneId);
        if (scene == null || creatureId == null) {
            return false;
        }
        for (SceneCreature creature : scene.creatures) {
            if (creature.id != null && creature.id.equals(creatureId)) {
                creature.initiative = clampInitiative(initiative);
                sortScene(scene);
                save();
                return true;
            }
        }
        return false;
    }

    public boolean clearSceneInitiative(String sceneId) {
        Scene scene = getScene(sceneId);
        if (scene == null) {
            return false;
        }
        for (SceneCreature creature : scene.creatures) {
            creature.initiative = 0;
        }
        sortScene(scene);
        save();
        return true;
    }

    public boolean setSceneCreatureHp(String sceneId, int index, int hp) {
        Scene scene = getScene(sceneId);
        if (scene == null || index < 0 || index >= scene.creatures.size()) {
            return false;
        }
        SceneCreature creature = scene.creatures.get(index);
        if (creature.maxHp <= 0) {
            return false;
        }
        creature.hp = Math.max(0, Math.min(hp, creature.maxHp));
        creature.dead = creature.hp <= 0;
        save();
        return true;
    }

    public int fillSceneHealth(String sceneId, Map<String, Integer> maxByLink) {
        Scene scene = getScene(sceneId);
        if (scene == null || maxByLink == null) {
            return 0;
        }
        int changed = 0;
        for (SceneCreature creature : scene.creatures) {
            if (creature.maxHp > 0) {
                continue;
            }
            Integer maxHp = maxByLink.get(creature.link);
            if (maxHp != null && maxHp.intValue() > 0) {
                creature.maxHp = maxHp.intValue();
                creature.hp = creature.maxHp;
                creature.dead = false;
                changed++;
            }
        }
        if (changed > 0) {
            save();
        }
        return changed;
    }

    private static final Pattern NUMBER_SUFFIX =
            Pattern.compile("\\s+№\\s*\\d+\\s*$");
    private static final Pattern HP_VALUE = Pattern.compile("\\d+");

    public static int creatureHitPoints(List<DescriptionBlock> blocks) {
        if (blocks == null) {
            return -1;
        }
        for (DescriptionBlock block : blocks) {
            if (block == null || !DescriptionBlock.PARAM.equals(block.type)) {
                continue;
            }
            String label = DescriptionBlock.runsText(block.label)
                    .replace(":", "").trim().toLowerCase(Locale.ROOT);
            if (!label.equals("хиты") && !label.equals("hit points")
                    && !label.equals("hp")) {
                continue;
            }
            java.util.regex.Matcher match = HP_VALUE.matcher(
                    DescriptionBlock.runsText(block.value));
            if (match.find()) {
                try {
                    return Integer.parseInt(match.group());
                } catch (NumberFormatException e) {
                    return -1;
                }
            }
        }
        return -1;
    }

    public static String baseCreatureName(String value) {
        String text = value == null ? "" : value.trim();
        return NUMBER_SUFFIX.matcher(text).replaceFirst("").trim();
    }

    private static String sceneCreatureKey(SceneCreature creature) {
        String link = creature.link == null ? "" : creature.link.trim();
        if (!link.isEmpty()) {
            return link;
        }
        return baseCreatureName(creature.name).toLowerCase(Locale.ROOT);
    }

    private static boolean normalizeSceneCreatureNumbers(Scene scene) {
        if (scene == null) {
            return false;
        }
        boolean changed = false;
        Map<String, List<Integer>> groups = new LinkedHashMap<>();
        for (int index = 0; index < scene.creatures.size(); index++) {
            SceneCreature creature = scene.creatures.get(index);
            if (creature == null) {
                continue;
            }
            if (creature.number < 0) {
                creature.number = 0;
                changed = true;
            }
            String key = sceneCreatureKey(creature);
            List<Integer> positions = groups.get(key);
            if (positions == null) {
                positions = new ArrayList<>();
                groups.put(key, positions);
            }
            positions.add(Integer.valueOf(index));
        }
        for (List<Integer> positions : groups.values()) {
            Set<Integer> used = new HashSet<>();
            for (Integer position : positions) {
                SceneCreature creature =
                        scene.creatures.get(position.intValue());
                if (creature.number <= 0) {
                    continue;
                }
                if (!used.add(Integer.valueOf(creature.number))) {
                    creature.number = 0;
                    changed = true;
                }
            }
            if (positions.size() <= 1 && used.isEmpty()) {
                continue;
            }
            int next = 1;
            for (Integer number : used) {
                if (number.intValue() >= next) {
                    next = number.intValue() + 1;
                }
            }
            for (Integer position : positions) {
                SceneCreature creature =
                        scene.creatures.get(position.intValue());
                if (creature.number > 0) {
                    continue;
                }
                creature.number = next++;
                changed = true;
            }
        }
        return changed;
    }

    public static List<String> sceneCreatureLabels(Scene scene) {
        List<String> labels = new ArrayList<>();
        if (scene == null) {
            return labels;
        }
        normalizeSceneCreatureNumbers(scene);
        Map<String, String> bases = new LinkedHashMap<>();
        for (SceneCreature creature : scene.creatures) {
            String link = creature.link == null ? "" : creature.link.trim();
            String name = baseCreatureName(creature.name);
            String key = link.isEmpty() ? name.toLowerCase(Locale.ROOT) : link;
            if (!bases.containsKey(key)) {
                bases.put(key, name.isEmpty()
                        ? (link.isEmpty() ? "Существо" : link) : name);
            }
        }
        for (SceneCreature creature : scene.creatures) {
            String link = creature.link == null ? "" : creature.link.trim();
            String name = baseCreatureName(creature.name);
            String key = link.isEmpty() ? name.toLowerCase(Locale.ROOT) : link;
            String base = bases.get(key);
            if (base == null || base.isEmpty()) {
                base = "Существо";
            }
            if (creature.number > 0) {
                labels.add(base + " №" + creature.number);
            } else {
                labels.add(base);
            }
        }
        return labels;
    }

    public boolean deleteCharacter(String name) {
        Character character = getCharacter(name);
        if (character == null) {
            return false;
        }
        this.characters.remove(character);
        save();
        return true;
    }

    public List<Spell> getSpells(String name) {
        Character character = getCharacter(name);
        if (character == null) {
            return new ArrayList();
        }
        return new ArrayList(character.spells);
    }

    public void addSpell(String characterName, Spell spell) {
        Character character = getCharacter(characterName);
        if (character == null) {
            character = createCharacter(characterName);
        }
        if (hasSpell(characterName, spell)) {
            return;
        }
        character.spells.add(spell);
        save();
    }

    public boolean hasSpell(String characterName, Spell spell) {
        Character character = getCharacter(characterName);
        if (character == null || spell == null) {
            return false;
        }
        for (Spell candidate : character.spells) {
            if (sameSpell(candidate, spell)) {
                return true;
            }
        }
        return false;
    }

    private static boolean sameSpell(Spell first, Spell second) {
        if (first == null || second == null) {
            return false;
        }
        List<String> keys = descriptionKeys(second);
        for (String key : descriptionKeys(first)) {
            if (keys.contains(key)) {
                return true;
            }
        }
        return false;
    }

    public boolean deleteSpell(String characterName, Spell spell) {
        Character character = getCharacter(characterName);
        if (character == null) {
            return false;
        }
        boolean removed = false;
        for (int i = 0; i < character.spells.size(); i++) {
            Spell candidate = character.spells.get(i);
            if (candidate == spell || (spell != null && candidate.key().equals(spell.key()))) {
                character.spells.remove(i);
                removed = true;
                break;
            }
        }
        if (removed) {
            save();
        }
        return removed;
    }

    public List<String> listCharacters() {
        List<String> names = new ArrayList<>();
        for (Character character : this.characters) {
            names.add(character.name);
        }
        return names;
    }

    private static List<String> descriptionKeys(Spell spell) {
        List<String> keys = new ArrayList<>();
        String link = spell.link == null ? "" : spell.link.trim();
        if (!link.isEmpty()) {
            keys.add(link);
        }
        String name = spell.name != null ? spell.name.trim().toLowerCase(Locale.ROOT) : "";
        if (!name.isEmpty() && !keys.contains(name)) {
            keys.add(name);
        }
        return keys;
    }

    public List<DescriptionBlock> getDescription(Spell spell) {
        for (String key : descriptionKeys(spell)) {
            List<DescriptionBlock> value = this.descriptions.get(key);
            if (value != null && !value.isEmpty()) {
                return value;
            }
        }
        return new ArrayList();
    }

    public void setDescription(Spell spell, List<DescriptionBlock> blocks) {
        List<DescriptionBlock> value = DescriptionBlock.sanitize(blocks);
        if (value.isEmpty()) {
            return;
        }
        String key = spell.key();
        if (!key.isEmpty()) {
            this.descriptions.put(key, value);
        }
    }

    public boolean isSpellOwned(Spell spell) {
        Set<String> wanted = new HashSet<>(descriptionKeys(spell));
        if (wanted.isEmpty()) {
            return false;
        }
        for (Character character : this.characters) {
            for (Spell candidate : character.spells) {
                for (String key : descriptionKeys(candidate)) {
                    if (wanted.contains(key)) {
                        return true;
                    }
                }
            }
        }
        return false;
    }

    private Set<String> usedDescriptionKeys() {
        Set<String> used = new HashSet<>();
        for (Character character : this.characters) {
            for (Spell spell : character.spells) {
                used.addAll(descriptionKeys(spell));
            }
        }
        return used;
    }

    public void pruneDescriptions() {
        Set<String> used = usedDescriptionKeys();
        Iterator<String> iterator = this.descriptions.keySet().iterator();
        while (iterator.hasNext()) {
            if (!used.contains(iterator.next())) {
                iterator.remove();
            }
        }
    }

    public Creature getCreature(String path) {
        String key = DescriptionBlock.creaturePath(path);
        if (key.isEmpty()) {
            return null;
        }
        return this.creatures.get(key);
    }

    public boolean hasCreature(String path) {
        return getCreature(path) != null;
    }

    public void setCreature(String path, String name, List<DescriptionBlock> blocks) {
        String key = DescriptionBlock.creaturePath(path);
        if (key.isEmpty()) {
            return;
        }
        List<DescriptionBlock> value = DescriptionBlock.sanitize(blocks);
        if (value.isEmpty()) {
            return;
        }
        String title = name == null ? "" : name.trim();
        if (title.isEmpty()) {
            Creature existing = this.creatures.get(key);
            title = existing != null ? existing.name : "";
        }
        if (title.isEmpty()) {
            title = key;
        }
        Creature creature = new Creature();
        creature.name = title;
        creature.link = key;
        creature.blocks.addAll(value);
        this.creatures.put(key, creature);
    }

    private Set<String> usedCreaturePaths() {
        Set<String> used = new HashSet<>();
        for (List<DescriptionBlock> blocks : this.descriptions.values()) {
            used.addAll(DescriptionBlock.collectCreatures(blocks).keySet());
        }
        for (Scene scene : this.scenes) {
            for (SceneCreature creature : scene.creatures) {
                if (creature.link != null && !creature.link.isEmpty()) {
                    used.add(creature.link);
                }
            }
        }
        return used;
    }

    public void pruneCreatures() {
        Set<String> used = usedCreaturePaths();
        Iterator<String> iterator = this.creatures.keySet().iterator();
        while (iterator.hasNext()) {
            if (!used.contains(iterator.next())) {
                iterator.remove();
            }
        }
    }

    public void save() {
        pruneDescriptions();
        pruneCreatures();
        for (Character character : this.characters) {
            if (character.id == null || character.id.isEmpty()) {
                character.id = UUID.randomUUID().toString();
            }
            normalizeCharacterItems(character);
        }
        pruneMagicItems();
        try {
            JSONObject jSONObject = new JSONObject();
            jSONObject.put("version", 2);
            JSONArray jSONArray = new JSONArray();
            for (Character character : this.characters) {
                JSONObject jSONObject2 = new JSONObject();
                jSONObject2.put("id", character.id);
                jSONObject2.put("name", character.name);
                JSONArray spellArray = new JSONArray();
                for (Spell spell : character.spells) {
                    JSONObject spellObject = new JSONObject();
                    spellObject.put("id", spell.id);
                    spellObject.put("name", spell.name);
                    spellObject.put("level", spell.level);
                    spellObject.put("is_curse", spell.isCurse);
                    spellObject.put("link", spell.link);
                    spellArray.put(spellObject);
                }
                jSONObject2.put("spells", spellArray);
                JSONArray itemArray = new JSONArray();
                for (CharacterItem instance : character.items) {
                    JSONObject itemObject = new JSONObject();
                    itemObject.put("id", instance.id);
                    itemObject.put("item_id", instance.itemId);
                    itemObject.put("character_id", instance.characterId);
                    itemObject.put("number", instance.number);
                    itemObject.put("charges_enabled",
                            instance.chargesEnabled);
                    itemObject.put("charges_manual", instance.chargesManual);
                    itemObject.put("charges_current",
                            instance.chargesCurrent);
                    itemObject.put("charges_max", instance.chargesMax);
                    itemObject.put("charges_max_manual",
                            instance.chargesMaxManual);
                    itemObject.put("rarity",
                            instance.rarity == null ? "" : instance.rarity);
                    itemArray.put(itemObject);
                }
                jSONObject2.put("items", itemArray);
                jSONArray.put(jSONObject2);
            }
            jSONObject.put("characters", jSONArray);
            JSONObject descriptionObject = new JSONObject();
            for (Map.Entry<String, List<DescriptionBlock>> entry : this.descriptions.entrySet()) {
                descriptionObject.put(entry.getKey(), DescriptionBlock.storedValue(entry.getValue()));
            }
            jSONObject.put("descriptions", descriptionObject);
            JSONObject creatureObject = new JSONObject();
            for (Map.Entry<String, Creature> entry2 : this.creatures.entrySet()) {
                Creature creature = entry2.getValue();
                JSONObject item = new JSONObject();
                item.put("name", creature.name == null ? "" : creature.name);
                item.put("link", entry2.getKey());
                item.put("blocks", DescriptionBlock.storedValue(creature.blocks));
                creatureObject.put(entry2.getKey(), item);
            }
            jSONObject.put("creatures", creatureObject);
            JSONObject magicItemObject = new JSONObject();
            for (Map.Entry<String, MagicItemInfo> entryMagic
                    : this.magicItems.entrySet()) {
                MagicItemInfo info = entryMagic.getValue();
                JSONObject infoObject = new JSONObject();
                infoObject.put("name", info.name == null
                        ? "" : info.name);
                infoObject.put("link", info.link == null
                        ? "" : info.link);
                JSONArray typesArray = new JSONArray();
                for (String value : info.types) {
                    typesArray.put(value);
                }
                infoObject.put("types", typesArray);
                JSONArray raritiesArray = new JSONArray();
                for (String value : info.rarities) {
                    raritiesArray.put(value);
                }
                infoObject.put("rarities", raritiesArray);
                JSONArray attunementsArray = new JSONArray();
                for (String value : info.attunements) {
                    attunementsArray.put(value);
                }
                infoObject.put("attunements", attunementsArray);
                infoObject.put("charges_detected", info.chargesDetected);
                infoObject.put("charges_max", info.chargesMax);
                infoObject.put("blocks",
                        DescriptionBlock.storedValue(info.blocks));
                magicItemObject.put(entryMagic.getKey(), infoObject);
            }
            jSONObject.put("magic_items", magicItemObject);
            JSONArray scenesArray = new JSONArray();
            for (Scene scene : this.scenes) {
                JSONObject sceneObject = new JSONObject();
                sceneObject.put("id", scene.id);
                sceneObject.put("name", scene.name);
                JSONArray sceneCreatures = new JSONArray();
                for (SceneCreature creature : scene.creatures) {
                    JSONObject item = new JSONObject();
                    item.put("id", creature.id);
                    item.put("type", isPlayer(creature)
                            ? "player" : "creature");
                    item.put("link", creature.link == null
                            ? "" : creature.link);
                    item.put("name", creature.name == null
                            ? "" : creature.name);
                    item.put("hp", creature.hp);
                    item.put("max_hp", creature.maxHp);
                    item.put("dead", creature.dead);
                    item.put("initiative", clampInitiative(
                            creature.initiative));
                    item.put("number", Math.max(0, creature.number));
                    sceneCreatures.put(item);
                }
                sceneObject.put("creatures", sceneCreatures);
                scenesArray.put(sceneObject);
            }
            jSONObject.put("scenes", scenesArray);
            backupCurrent();
            writeText(jSONObject.toString(2));
        } catch (Exception e) {
        }
    }

    private void backupCurrent() {
        String text;
        if (this.file != null && this.backup != null && this.file.exists() && (text = readText(this.file)) != null && isValidJson(text)) {
            copyToBackup();
        }
    }

    private void copyToBackup() {
        if (this.file == null || this.backup == null || !this.file.exists()) {
            return;
        }
        File temp = new File(this.backup.getAbsolutePath() + ".tmp");
        try {
            FileInputStream input = new FileInputStream(this.file);
            try {
                FileOutputStream output = new FileOutputStream(temp);
                try {
                    byte[] buffer = new byte[8192];
                    while (true) {
                        int read = input.read(buffer);
                        if (read <= 0) {
                            break;
                        } else {
                            output.write(buffer, 0, read);
                        }
                    }
                    output.flush();
                    output.getFD().sync();
                    output.close();
                    input.close();
                    if (!temp.renameTo(this.backup)) {
                        this.backup.delete();
                        if (!temp.renameTo(this.backup)) {
                            temp.delete();
                        }
                    }
                } finally {
                }
            } finally {
            }
        } catch (Exception e) {
            temp.delete();
        }
    }

    private void writeText(String text) throws IOException {
        File parent = this.file.getParentFile();
        if (parent != null && !parent.exists()) {
            parent.mkdirs();
        }
        File temp = new File(this.file.getAbsolutePath() + ".tmp");
        FileOutputStream output = new FileOutputStream(temp);
        try {
            output.write(text.getBytes(StandardCharsets.UTF_8));
            output.flush();
            output.getFD().sync();
            output.close();
            if (!temp.renameTo(this.file)) {
                output = new FileOutputStream(this.file);
                try {
                    output.write(text.getBytes(StandardCharsets.UTF_8));
                    output.flush();
                    output.getFD().sync();
                    output.close();
                    temp.delete();
                } catch (Throwable th) {
                    throw th;
                }
            }
        } finally {
            try {
                output.close();
            } catch (Throwable th2) {
            }
        }
    }

    private void load() {
        String text;
        String text2;
        if (this.file == null) {
            return;
        }
        if (this.file.exists() && (text2 = readText(this.file)) != null && parse(text2)) {
            copyToBackup();
        } else if (this.backup != null && this.backup.exists() && (text = readText(this.backup)) != null) {
            parse(text);
        }
    }

    private static String readText(File source) {
        try {
            return new String(Files.readAllBytes(source.toPath()), StandardCharsets.UTF_8);
        } catch (Exception e) {
            return null;
        }
    }

    private static boolean isValidJson(String text) {
        String trimmed = text == null ? "" : text.trim();
        if (trimmed.isEmpty()) {
            return false;
        }
        try {
            if (trimmed.startsWith("[")) {
                new JSONArray(trimmed);
                return true;
            }
            new JSONObject(trimmed);
            return true;
        } catch (JSONException e) {
            return false;
        }
    }

    private boolean parse(String text) {
        boolean needsSave = false;
        JSONArray items;
        JSONArray items2;
        JSONArray items3;
        JSONObject item;
        JSONArray items4;
        String trimmed = text == null ? "" : text.trim();
        if (trimmed.isEmpty()) {
            return false;
        }
        List<Character> loadedCharacters = new ArrayList<>();
        Map<String, List<DescriptionBlock>> loadedDescriptions = new LinkedHashMap<>();
        Map<String, Creature> loadedCreatures = new LinkedHashMap<>();
        Map<String, MagicItemInfo> loadedMagicItems = new LinkedHashMap<>();
        List<Scene> loadedScenes = new ArrayList<>();
        try {
            try {
                if (trimmed.startsWith("[")) {
                    items2 = new JSONArray(trimmed);
                } else {
                    JSONObject root = new JSONObject(trimmed);
                    if (!root.has("characters") && !root.has("version")
                            && !root.has("descriptions") && !root.has("creatures")
                            && !root.has("scenes")) {
                        return false;
                    }
                    JSONArray storedScenes = root.optJSONArray("scenes");
                    if (storedScenes != null) {
                        for (int index = 0; index < storedScenes.length(); index++) {
                            JSONObject sceneObject = storedScenes.optJSONObject(index);
                            if (sceneObject == null) {
                                continue;
                            }
                            String sceneId = sceneObject.optString("id", "");
                            if (sceneId.isEmpty()) {
                                sceneId = java.util.UUID.randomUUID().toString();
                                needsSave = true;
                            }
                            String sceneName = sceneObject.optString("name", "").trim();
                            Scene scene = new Scene(sceneId,
                                    sceneName.isEmpty()
                                            ? "Боевая сцена " + (loadedScenes.size() + 1)
                                            : sceneName);
                            JSONArray sceneCreatures = sceneObject.optJSONArray("creatures");
                            if (sceneCreatures != null) {
                                for (int j = 0; j < sceneCreatures.length(); j++) {
                                    JSONObject entry = sceneCreatures.optJSONObject(j);
                                    if (entry == null) {
                                        continue;
                                    }
                                    String kind = "player".equals(
                                            entry.optString("type", "creature"))
                                            ? "player" : "creature";
                                    String link = DescriptionBlock.creaturePath(
                                            entry.optString("link", ""));
                                    if (link.isEmpty()) {
                                        link = entry.optString("link", "").trim();
                                    }
                                    if (link.isEmpty() && !"player".equals(kind)) {
                                        continue;
                                    }
                                    String title = entry.optString("name", "").trim();
                                    if (title.isEmpty() && !"player".equals(kind)) {
                                        title = link;
                                    }
                                    if (title.isEmpty()) {
                                        continue;
                                    }
                                    int maxHp = entry.optInt("max_hp", -1);
                                    if (maxHp <= 0) {
                                        maxHp = -1;
                                    }
                                    if ("player".equals(kind) && maxHp <= 0) {
                                        continue;
                                    }
                                    int hp = entry.optInt("hp", maxHp);
                                    if (maxHp > 0) {
                                        hp = Math.max(0, Math.min(hp, maxHp));
                                    } else {
                                        hp = -1;
                                    }
                                    SceneCreature loadedCreature =
                                            new SceneCreature(kind, link,
                                                    title, maxHp);
                                    String storedId = entry.optString(
                                            "id", "").trim();
                                    if (!storedId.isEmpty()) {
                                        loadedCreature.id = storedId;
                                    } else {
                                        needsSave = true;
                                    }
                                    if (!entry.has("type")
                                            || !entry.has("dead")
                                            || !entry.has("initiative")) {
                                        needsSave = true;
                                    }
                                    loadedCreature.initiative = clampInitiative(
                                            entry.optInt("initiative", 0));
                                    loadedCreature.number = Math.max(0,
                                            entry.optInt("number", 0));
                                    if (!entry.has("number")) {
                                        needsSave = true;
                                    }
                                    loadedCreature.hp = hp;
                                    loadedCreature.dead = maxHp > 0 && hp <= 0;
                                    scene.creatures.add(loadedCreature);
                                }
                            }
                            sortScene(scene);
                            if (normalizeSceneCreatureNumbers(scene)) {
                                needsSave = true;
                            }
                            loadedScenes.add(scene);
                        }
                    }
                    JSONArray items5 = root.optJSONArray("characters");
                    if (items5 == null) {
                        items5 = new JSONArray();
                    }
                    JSONObject storedDescriptions = root.optJSONObject("descriptions");
                    if (storedDescriptions != null) {
                        Iterator<String> keys = storedDescriptions.keys();
                        while (keys.hasNext()) {
                            String key = keys.next();
                            Object raw = storedDescriptions.opt(key);
                            List<DescriptionBlock> blocks = DescriptionBlock.fromStored(raw);
                            if (!key.isEmpty() && !blocks.isEmpty()) {
                                loadedDescriptions.put(key, blocks);
                            }
                        }
                    }
                    JSONObject storedCreatures = root.optJSONObject("creatures");
                    if (storedCreatures == null) {
                        items = items5;
                    } else {
                        Iterator<String> keys2 = storedCreatures.keys();
                        while (keys2.hasNext()) {
                            String key2 = keys2.next();
                            JSONObject item2 = storedCreatures.optJSONObject(key2);
                            if (item2 != null) {
                                String path = DescriptionBlock.creaturePath(item2.optString("link", key2));
                                if (!path.isEmpty()) {
                                    JSONArray items6 = items5;
                                    List<DescriptionBlock> blocks2 = DescriptionBlock.fromStored(item2.opt("blocks"));
                                    if (blocks2.isEmpty()) {
                                        items5 = items6;
                                    } else {
                                        Creature creature = new Creature();
                                        String trimmed2 = trimmed;
                                        try {
                                            JSONObject storedCreatures2 = storedCreatures;
                                            creature.name = item2.optString("name", "").trim();
                                            if (creature.name.isEmpty()) {
                                                creature.name = path;
                                            }
                                            creature.link = path;
                                            creature.blocks.addAll(blocks2);
                                            loadedCreatures.put(path, creature);
                                            items5 = items6;
                                            storedCreatures = storedCreatures2;
                                            trimmed = trimmed2;
                                        } catch (Exception e) {
                                            return false;
                                        }
                                    }
                                }
                            }
                        }
                        items = items5;
                    }
                    JSONObject storedMagicItems = root.optJSONObject("magic_items");
                    if (storedMagicItems != null) {
                        Iterator<String> keysM = storedMagicItems.keys();
                        while (keysM.hasNext()) {
                            String keyM = keysM.next();
                            JSONObject objM = storedMagicItems.optJSONObject(keyM);
                            if (objM == null) {
                                continue;
                            }
                            String itemKey = DescriptionBlock.itemId(keyM);
                            if (itemKey.isEmpty()) {
                                itemKey = DescriptionBlock.itemId(
                                        objM.optString("link", ""));
                            }
                            if (itemKey.isEmpty()) {
                                continue;
                            }
                            MagicItemInfo infoM = new MagicItemInfo();
                            String nameM = objM.optString("name", "").trim();
                            infoM.name = nameM.isEmpty() ? itemKey : nameM;
                            String linkRaw = objM.optString("link", "");
                            String linkPath = DescriptionBlock.itemPath(linkRaw);
                            infoM.link = linkPath.isEmpty()
                                    ? linkRaw.trim() : linkPath;
                            JSONArray typesM = objM.optJSONArray("types");
                            if (typesM != null) {
                                for (int k = 0; k < typesM.length(); k++) {
                                    String value = typesM.optString(k, "").trim();
                                    if (!value.isEmpty()
                                            && !infoM.types.contains(value)) {
                                        infoM.types.add(value);
                                    }
                                }
                            }
                            JSONArray raritiesM = objM.optJSONArray("rarities");
                            if (raritiesM != null) {
                                for (int k = 0; k < raritiesM.length(); k++) {
                                    String value = raritiesM.optString(k, "").trim();
                                    if (!value.isEmpty()
                                            && !infoM.rarities.contains(value)) {
                                        infoM.rarities.add(value);
                                    }
                                }
                            }
                            JSONArray attunementsM = objM.optJSONArray("attunements");
                            if (attunementsM != null) {
                                for (int k = 0; k < attunementsM.length(); k++) {
                                    String value = attunementsM.optString(k, "").trim();
                                    if (!value.isEmpty()
                                            && !infoM.attunements.contains(value)) {
                                        infoM.attunements.add(value);
                                    }
                                }
                            }
                            infoM.blocks.addAll(
                                    DescriptionBlock.fromStored(objM.opt("blocks")));
                            if (!infoM.blocks.isEmpty()) {
                                refreshMagicItemCharges(infoM);
                            } else {
                                infoM.chargesDetected = objM.optBoolean(
                                        "charges_detected", false);
                                infoM.chargesMax =
                                        ItemCharges
                                                .normalizeMax(
                                                        objM.optInt(
                                                                "charges_max",
                                                                0));
                            }
                            loadedMagicItems.put(itemKey, infoM);
                        }
                    }
                    items2 = items;
                }
                int i = 0;
                while (i < items2.length()) {
                    JSONObject item3 = items2.optJSONObject(i);
                    if (item3 == null) {
                        items3 = items2;
                    } else {
                        Character character = new Character(item3.optString("name", ""));
                        String storedCharId = item3.optString("id", "").trim();
                        if (!storedCharId.isEmpty()) {
                            character.id = storedCharId;
                        } else {
                            needsSave = true;
                        }
                        JSONArray storedItems = item3.optJSONArray("items");
                        if (storedItems != null) {
                            for (int k = 0; k < storedItems.length(); k++) {
                                JSONObject itemObj = storedItems.optJSONObject(k);
                                if (itemObj == null) {
                                    continue;
                                }
                                String itemKey = DescriptionBlock.itemId(
                                        itemObj.optString("item_id",
                                                itemObj.optString("link", "")));
                                if (itemKey.isEmpty()) {
                                    continue;
                                }
                                String instanceId = itemObj.optString("id", "").trim();
                                if (instanceId.isEmpty()) {
                                    instanceId = UUID.randomUUID().toString();
                                    needsSave = true;
                                }
                                String ownerId = itemObj.optString("character_id", "").trim();
                                if (!ownerId.equals(character.id)) {
                                    ownerId = character.id;
                                    needsSave = true;
                                }
                                int rawNumber = itemObj.optInt("number", 0);
                                int number = rawNumber < 0 ? 0 : rawNumber;
                                if (number != rawNumber) {
                                    needsSave = true;
                                }
                                boolean hasChargeFields =
                                        itemObj.has("charges_enabled")
                                        || itemObj.has("charges_manual")
                                        || itemObj.has("charges_current")
                                        || itemObj.has("charges_max");
                                boolean chargesEnabled;
                                boolean chargesManual;
                                boolean chargesMaxManual;
                                int chargesCurrent;
                                int chargesMax;
                                if (!hasChargeFields) {
                                    MagicItemInfo chargeInfo =
                                            loadedMagicItems.get(itemKey);
                                    chargesEnabled = chargeInfo != null
                                            && chargeInfo.chargesDetected;
                                    chargesManual = false;
                                    chargesMaxManual = false;
                                    chargesCurrent = 0;
                                    chargesMax = chargeInfo == null ? 0
                                            : chargeInfo.chargesMax;
                                    needsSave = true;
                                } else {
                                    chargesEnabled = itemObj.optBoolean(
                                            "charges_enabled", false);
                                    chargesManual = itemObj.optBoolean(
                                            "charges_manual", false);
                                    chargesMaxManual = itemObj.optBoolean(
                                            "charges_max_manual", false);
                                    chargesMax = ItemCharges.normalizeMax(
                                            itemObj.optInt("charges_max", 0));
                                    chargesCurrent = ItemCharges.clamp(
                                            itemObj.optInt(
                                                    "charges_current", 0),
                                            chargesMax);
                                    if (!itemObj.has("charges_enabled")
                                            || !itemObj.has("charges_manual")
                                            || !itemObj.has("charges_current")
                                            || !itemObj.has("charges_max")
                                            || !itemObj.has(
                                                    "charges_max_manual")) {
                                        needsSave = true;
                                    }
                                }
                                String rarityValue = itemObj.optString(
                                        "rarity", "").trim();
                                character.items.add(new CharacterItem(
                                        instanceId, itemKey, ownerId, number,
                                        chargesEnabled, chargesManual,
                                        chargesCurrent, chargesMax,
                                        chargesMaxManual, rarityValue));
                            }
                        }
                        if (normalizeCharacterItems(character)) {
                            needsSave = true;
                        }
                        JSONArray spellArray = item3.optJSONArray("spells");
                        if (spellArray == null) {
                            items3 = items2;
                        } else {
                            int j = 0;
                            while (j < spellArray.length()) {
                                JSONObject spellObject = spellArray.optJSONObject(j);
                                if (spellObject == null) {
                                    items4 = items2;
                                    item = item3;
                                } else {
                                    item = item3;
                                    Spell spell = new Spell(spellObject.optInt("id", 0), spellObject.optString("name", ""), spellObject.optInt("level", 1), spellObject.optBoolean("is_curse", false), spellObject.optString("link", ""));
                                    String legacy = spellObject.optString("description", "");
                                    if (legacy.isEmpty()) {
                                        items4 = items2;
                                    } else {
                                        String key3 = spell.key();
                                        List<DescriptionBlock> blocks3 = DescriptionBlock.fromText(legacy);
                                        if (key3.isEmpty() || blocks3.isEmpty()) {
                                            items4 = items2;
                                        } else {
                                            items4 = items2;
                                            loadedDescriptions.put(key3, blocks3);
                                        }
                                    }
                                    JSONArray items7 = null;
                                    Iterator<Spell> it = character.spells.iterator();
                                    while (true) {
                                        if (!it.hasNext()) {
                                            break;
                                        }
                                        Spell existing = it.next();
                                        JSONArray jSONArray = items7;
                                        if (sameSpell(existing, spell)) {
                                            items7 = new JSONArray();
                                            break;
                                        }
                                        items7 = jSONArray;
                                    }
                                    if (items7 == null) {
                                        character.spells.add(spell);
                                    }
                                }
                                j++;
                                item3 = item;
                                items2 = items4;
                            }
                            items3 = items2;
                        }
                        loadedCharacters.add(character);
                    }
                    i++;
                    items2 = items3;
                }
                this.characters.clear();
                this.characters.addAll(loadedCharacters);
                this.descriptions.clear();
                this.descriptions.putAll(loadedDescriptions);
                this.creatures.clear();
                this.creatures.putAll(loadedCreatures);
                this.magicItems.clear();
                this.magicItems.putAll(loadedMagicItems);
                this.scenes.clear();
                this.scenes.addAll(loadedScenes);
                pruneDescriptions();
                pruneCreatures();
                pruneMagicItems();
                if (needsSave) {
                    save();
                }
                return true;
            } catch (JSONException e2) {
                return false;
            }
        } catch (Exception e3) {
            return false;
        }
    }
}
