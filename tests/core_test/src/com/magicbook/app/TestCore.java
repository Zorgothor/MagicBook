package com.magicbook.app;

import com.magicbook.app.api.BestiaryApi;
import com.magicbook.app.api.BestiaryLinks;
import com.magicbook.app.api.DndApi;
import com.magicbook.app.api.MagicItemsApi;
import com.magicbook.app.api.UpdateService;
import com.magicbook.app.data.Spell;
import com.magicbook.app.data.Store;
import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;

public class TestCore {
    private static int failures = 0;

    private static String esc(String value) {
        StringBuilder out = new StringBuilder();
        for (char c : value.toCharArray()) {
            if (c < 128) {
                out.append(c);
            } else {
                out.append(String.format("\\u%04x", (int) c));
            }
        }
        return out.toString();
    }

    private static void check(String label, boolean condition) {
        System.out.println((condition ? "PASS " : "FAIL ") + label);
        if (!condition) {
            failures++;
        }
    }

    private static Run run(String text) {
        return new Run(text);
    }

    private static List<Run> runs(String text) {
        List<Run> list = new ArrayList<>();
        list.add(run(text));
        return list;
    }

    private static List<List<String>> rows(String[][] values) {
        List<List<String>> result = new ArrayList<>();
        for (String[] source : values) {
            List<String> row = new ArrayList<>();
            for (String cell : source) {
                row.add(cell);
            }
            result.add(row);
        }
        return result;
    }

    private static int sceneIndex(Store.Scene scene, String name) {
        for (int index = 0; index < scene.creatures.size(); index++) {
            if (scene.creatures.get(index).name.equals(name)) {
                return index;
            }
        }
        return -1;
    }

    private static String sceneNames(Store.Scene scene) {
        StringBuilder text = new StringBuilder();
        for (Store.SceneCreature creature : scene.creatures) {
            if (text.length() > 0) {
                text.append(",");
            }
            text.append(creature.name);
        }
        return text.toString();
    }

    private static String initiativeNames(Store.Scene scene) {
        StringBuilder text = new StringBuilder();
        for (Store.SceneCreature creature : Store.initiativeOrder(scene)) {
            if (text.length() > 0) {
                text.append(",");
            }
            text.append(creature.name);
        }
        return text.toString();
    }

    private static List<DescriptionBlock> sampleBlocks() {
        List<DescriptionBlock> blocks = new ArrayList<>();
        blocks.add(DescriptionBlock.head(runs("8 уровень, преобразование")));
        List<Run> label = new ArrayList<>();
        Run bold = run("Время накладывания:");
        bold.bold = true;
        label.add(bold);
        blocks.add(DescriptionBlock.param(label, runs("10 минут")));
        blocks.add(DescriptionBlock.paragraph(runs("Вы получаете контроль над погодой.")));
        blocks.add(DescriptionBlock.heading("Осадки"));
        blocks.add(DescriptionBlock.table(true, rows(new String[][]{
                {"Сила", "Состояние"},
                {"1", "Чистое небо"},
                {"2", "Дождь"},
        })));
        return blocks;
    }

    public static void main(String[] args) throws Exception {
        // ---------- Разбор HTML ----------
        String html = "<ul class=\"params card__article-body\">"
                + "<li class=\"size-type-alignment\">8 уровень, преобразование</li>"
                + "<li><strong>Время накладывания:</strong> 10 минут</li>"
                + "<li class=\"subsection\"><ul class=\"params card__article-body\">"
                + "<li><strong>Классы:</strong> волшебник</li></ul></li></ul>"
                + "<div itemprop=\"description\">"
                + "<p>Вы получаете <strong>контроль</strong> над <em>погодой</em>.</p>"
                + "<h4 class=\"tableTitle\">Осадки</h4>"
                + "<table><tr class=\"table_header\"><td>Сила</td><td>Состояние</td></tr>"
                + "<tr><td>1</td><td>Чистое небо</td></tr></table>"
                + "<ul><li>Первый пункт</li><li>Второй пункт</li></ul>"
                + "</div>";
        List<DescriptionBlock> parsed = DescriptionBlock.fromHtml(html);
        List<String> kinds = new ArrayList<>();
        for (DescriptionBlock block : parsed) {
            kinds.add(block.type);
        }
        check("html head", kinds.size() > 0 && kinds.get(0).equals(DescriptionBlock.HEAD));
        check("html params", countType(parsed, DescriptionBlock.PARAM) == 2);
        check("html paragraph", countType(parsed, DescriptionBlock.PARAGRAPH) == 1);
        check("html heading", countType(parsed, DescriptionBlock.HEADING) == 1);
        check("html table", countType(parsed, DescriptionBlock.TABLE) == 1);
        check("html list", countType(parsed, DescriptionBlock.LIST) == 1);

        DescriptionBlock param = firstType(parsed, DescriptionBlock.PARAM);
        check("param label bold", param != null && !param.label.isEmpty()
                && param.label.get(0).bold
                && param.label.get(0).text.contains("Время накладывания"));
        check("param value", param != null
                && DescriptionBlock.runsText(param.value).trim().equals("10 минут"));

        DescriptionBlock table = firstType(parsed, DescriptionBlock.TABLE);
        check("table header", table != null && table.header);
        check("table rows", table != null && table.rows.size() == 2
                && table.rows.get(1).get(1).equals("Чистое небо"));

        DescriptionBlock paragraph = firstType(parsed, DescriptionBlock.PARAGRAPH);
        boolean boldFound = false;
        boolean italicFound = false;
        if (paragraph != null) {
            for (Run item : paragraph.runs) {
                boldFound |= item.bold && item.text.contains("контроль");
                italicFound |= item.italic && item.text.contains("погодой");
            }
        }
        check("inline bold", boldFound);
        check("inline italic", italicFound);
        check("no html tags", !DescriptionBlock.toPlainText(parsed).contains("<"));

        // ---------- Миграция старого текста ----------
        List<DescriptionBlock> legacyText = DescriptionBlock.fromText(
                "3 уровень, воплощение\nВремя накладывания: 1 действие\n"
                        + "Дистанция: 150 футов\n\nЯркий луч устремляется к цели.");
        check("legacy head", legacyText.size() > 0
                && legacyText.get(0).type.equals(DescriptionBlock.HEAD));
        check("legacy params", countType(legacyText, DescriptionBlock.PARAM) == 2);
        check("legacy paragraph", countType(legacyText, DescriptionBlock.PARAGRAPH) == 1);

        // ---------- JSON ----------
        List<DescriptionBlock> sample = sampleBlocks();
        JSONObject stored = DescriptionBlock.storedValue(sample);
        List<DescriptionBlock> restored = DescriptionBlock.fromStored(stored);
        check("json roundtrip", DescriptionBlock.toPlainText(restored)
                .equals(DescriptionBlock.toPlainText(sample)));
        DescriptionBlock restoredTable = firstType(restored, DescriptionBlock.TABLE);
        check("json table cells", restoredTable != null
                && restoredTable.rows.get(1).get(1).equals("Чистое небо"));

        // ---------- Хранилище ----------
        File dir = Files.createTempDirectory("magicbook_test").toFile();
        File file = new File(dir, "characters.json");

        Store store = new Store(file);
        store.createCharacter("A");
        store.createCharacter("B");
        Spell fireball = new Spell(1, "Огненный шар", 3, false, "/spells/201-fireball");
        store.addSpell("A", fireball);
        store.addSpell("B", new Spell(1, "Огненный шар", 3, false, "/spells/201-fireball"));
        store.setDescription(fireball, sampleBlocks());
        store.save();
        check("shared description stored",
                !store.descriptions.get("/spells/201-fireball").isEmpty());
        check("stored description keeps table",
                countType(store.descriptions.get("/spells/201-fireball"),
                        DescriptionBlock.TABLE) == 1);

        store.deleteCharacter("A");
        check("description kept while other owner exists",
                !store.descriptions.get("/spells/201-fireball").isEmpty());

        Store reloaded = new Store(file);
        check("description persisted",
                !reloaded.descriptions.get("/spells/201-fireball").isEmpty());
        List<DescriptionBlock> reloadedBlocks = reloaded.getDescription(fireball);
        check("description loaded as blocks", countType(reloadedBlocks,
                DescriptionBlock.TABLE) == 1);

        reloaded.deleteSpell("B", reloaded.getSpells("B").get(0));
        check("description pruned after last owner",
                !reloaded.descriptions.containsKey("/spells/201-fireball"));
        reloaded.save();
        String saved = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
        check("pruned absent on disk", !saved.contains("/spells/201-fireball"));

        Store unowned = new Store(file);
        unowned.setDescription(new Spell(9, "Ускорение", 3, false, "/spells/9-haste"),
                sampleBlocks());
        unowned.save();
        check("unowned description dropped",
                !unowned.descriptions.containsKey("/spells/9-haste"));

        // ---------- Боевые сцены ----------
        File sceneFile = new File(dir, "scenes.json");
        Store sceneStore = new Store(sceneFile);
        Store.Scene firstScene = sceneStore.createScene("");
        Store.Scene secondScene = sceneStore.createScene("");
        check("scenes created independently",
                !firstScene.id.equals(secondScene.id)
                        && sceneStore.listScenes().size() == 2);
        check("scene creature added", sceneStore.addCreatureToScene(
                firstScene.id, "/bestiary/70-manes/", "Мэйн"));
        check("duplicate scene creature allowed", sceneStore.addCreatureToScene(
                firstScene.id, "/bestiary/70-manes/", "Мэйн"));
        sceneStore.addCreatureToScene(
                secondScene.id, "/bestiary/66-dretch/", "Дретч");
        Store sceneReloaded = new Store(sceneFile);
        Store.Scene firstReloaded = sceneReloaded.getScene(firstScene.id);
        check("scenes persisted", sceneReloaded.listScenes().size() == 2);
        check("scene contents isolated",
                firstReloaded != null && firstReloaded.creatures.size() == 2
                        && sceneReloaded.getScene(secondScene.id).creatures.size() == 1);
        check("scene creature link kept", firstReloaded != null
                && firstReloaded.creatures.get(0).link.equals("/bestiary/70-manes/"));
        sceneStore.addCreatureToScene(
                firstScene.id, "/bestiary/70-manes/", "Мэйн");
        List<String> numbered = Store.sceneCreatureLabels(
                sceneStore.getScene(firstScene.id));
        check("scene duplicates numbered", numbered.size() == 3
                && numbered.get(0).equals("Мэйн №1")
                && numbered.get(1).equals("Мэйн №2")
                && numbered.get(2).equals("Мэйн №3"));
        List<String> single = Store.sceneCreatureLabels(
                sceneStore.getScene(secondScene.id));
        check("single scene creature not numbered",
                single.size() == 1 && single.get(0).equals("Дретч"));

        List<DescriptionBlock> hpBlocks = new ArrayList<>();
        List<Run> hpLabel = new ArrayList<>();
        hpLabel.add(new Run("Хиты"));
        List<Run> hpValue = new ArrayList<>();
        hpValue.add(new Run("7 (2к6)"));
        hpBlocks.add(DescriptionBlock.param(hpLabel, hpValue));
        check("creature hit points parsed",
                Store.creatureHitPoints(hpBlocks) == 7);

        Store.Scene hpScene = sceneStore.createScene("");
        sceneStore.addCreatureToScene(
                hpScene.id, "/bestiary/598-goblin/", "Гоблин", 7);
        sceneStore.addCreatureToScene(
                hpScene.id, "/bestiary/598-goblin/", "Гоблин", 7);
        sceneStore.addCreatureToScene(
                hpScene.id, "/bestiary/598-goblin/", "Гоблин", 7);
        Store.Scene fighters = sceneStore.getScene(hpScene.id);
        check("new scene creatures start at full health",
                fighters.creatures.get(0).hp == 7
                        && fighters.creatures.get(1).hp == 7
                        && fighters.creatures.get(2).hp == 7);
        sceneStore.setSceneCreatureHp(hpScene.id, 0, 4);
        fighters = sceneStore.getScene(hpScene.id);
        check("damage affects only one scene instance",
                fighters.creatures.get(0).hp == 4
                        && fighters.creatures.get(1).hp == 7
                        && fighters.creatures.get(2).hp == 7);
        sceneStore.setSceneCreatureHp(hpScene.id, 1, -4);
        check("scene damage clamped at zero",
                sceneStore.getScene(hpScene.id).creatures.get(1).hp == 0);
        sceneStore.setSceneCreatureHp(hpScene.id, 1, 99);
        check("scene heal clamped at maximum",
                sceneStore.getScene(hpScene.id).creatures.get(1).hp == 7);
        sceneStore.setSceneCreatureHp(hpScene.id, 2, 0);
        check("dead follows current hp",
                sceneStore.getScene(hpScene.id).creatures.get(2).hp == 0);

        Store.Scene otherScene = sceneStore.createScene("");
        sceneStore.addCreatureToScene(
                otherScene.id, "/bestiary/598-goblin/", "Гоблин", 7);
        sceneStore.setSceneCreatureHp(otherScene.id, 0, 2);
        check("scene health isolated between scenes",
                sceneStore.getScene(otherScene.id).creatures.get(0).hp == 2
                        && sceneStore.getScene(hpScene.id).creatures.get(2).hp == 0);

        Store.Scene legacyScene = new Store.Scene("legacy", "Старая сцена");
        legacyScene.creatures.add(new Store.SceneCreature(
                "/bestiary/70-manes/", "Мэйн"));
        sceneStore.scenes.add(legacyScene);
        java.util.Map<String, Integer> legacyHp = new java.util.HashMap<>();
        legacyHp.put("/bestiary/70-manes/", 9);
        check("legacy scene health filled",
                sceneStore.fillSceneHealth("legacy", legacyHp) == 1
                        && legacyScene.creatures.get(0).maxHp == 9
                        && legacyScene.creatures.get(0).hp == 9);

        Store hpReloaded = new Store(sceneFile);
        Store.Scene hpSaved = hpReloaded.getScene(hpScene.id);
        check("scene health persisted",
                hpSaved != null
                        && hpSaved.creatures.get(0).hp == 4
                        && hpSaved.creatures.get(1).hp == 7
                        && hpSaved.creatures.get(2).hp == 0
                        && hpSaved.creatures.get(0).maxHp == 7);

        Dice diceOne = Dice.parseDice("1к6");
        Dice diceNoCount = Dice.parseDice("к20");
        Dice diceMany = Dice.parseDice("12к6");
        check("dice notation parsed",
                diceOne != null && diceOne.count == 1
                        && diceOne.sides == 6
                        && diceNoCount != null && diceNoCount.count == 1
                        && diceNoCount.sides == 20
                        && diceMany != null && diceMany.count == 12
                        && diceMany.sides == 6);
        check("ordinary numbers are not dice",
                Dice.parseDice("2024") == null
                        && Dice.parseDice("14") == null);
        List<Run> diceSource = new ArrayList<>();
        diceSource.add(new Run(
                "Урон 1к6, затем 12к6 и число 2024."));
        List<Run> diceSplit =
                Dice.diceRuns(diceSource);
        int diceCount = 0;
        for (Run run : diceSplit) {
            if (run.dice != null) {
                diceCount++;
            }
        }
        check("dice split finds only dice", diceCount == 2);
        boolean diceRange = true;
        for (int index = 0; index < 100; index++) {
            int rolled = Dice.rollDice(diceMany);
            if (rolled < 12 || rolled > 72) {
                diceRange = false;
                break;
            }
        }
        check("dice roll stays in range", diceRange);

        Store cacheStore = new Store(new File(dir, "cache.json"));
        Store.Scene cacheScene = cacheStore.createScene("Кэш");
        cacheStore.addCreatureToScene(cacheScene.id,
                "/bestiary/598-goblin/", "Гоблин", 7);
        List<DescriptionBlock> cachedBlocks = sampleBlocks();
        cacheStore.setCreature("/bestiary/598-goblin/", "Гоблин", cachedBlocks);
        cacheStore.save();
        Store cacheReloaded = new Store(new File(dir, "cache.json"));
        Store.Creature cachedCreature =
                cacheReloaded.getCreature("/bestiary/598-goblin/");
        check("creature description cached",
                cachedCreature != null && !cachedCreature.blocks.isEmpty()
                        && cachedCreature.name.equals("Гоблин"));

        Store.Scene initScene = sceneStore.createScene("Инициатива");
        sceneStore.addCreatureToScene(
                initScene.id, "/bestiary/598-goblin/", "Гоблин", 7);
        check("player added to scene", sceneStore.addPlayerToScene(
                initScene.id, "Ария", 20)
                && sceneStore.addPlayerToScene(initScene.id, "Борис", 15));
        Store.Scene initiative = sceneStore.getScene(initScene.id);
        check("player stored as player",
                Store.isPlayer(initiative.creatures.get(
                        sceneIndex(initiative, "Ария"))));
        check("player starts at full hp",
                initiative.creatures.get(sceneIndex(initiative, "Ария")).hp == 20
                        && initiative.creatures.get(
                                sceneIndex(initiative, "Ария")).maxHp == 20);
        check("new participants start at zero initiative",
                initiative.creatures.get(0).initiative == 0
                        && initiative.creatures.get(1).initiative == 0
                        && initiative.creatures.get(2).initiative == 0);
        check("participants have unique ids",
                !initiative.creatures.get(0).id.equals(
                        initiative.creatures.get(1).id)
                        && !initiative.creatures.get(1).id.equals(
                                initiative.creatures.get(2).id));
        check("zero initiative order empty",
                Store.initiativeOrder(initiative).isEmpty());

        sceneStore.setSceneCreatureInitiative(
                initScene.id, sceneIndex(initiative, "Гоблин"), 10);
        initiative = sceneStore.getScene(initScene.id);
        sceneStore.setSceneCreatureInitiative(
                initScene.id, sceneIndex(initiative, "Ария"), 15);
        initiative = sceneStore.getScene(initScene.id);
        sceneStore.setSceneCreatureInitiative(
                initScene.id, sceneIndex(initiative, "Борис"), 20);
        initiative = sceneStore.getScene(initScene.id);
        check("scene sorted by initiative",
                sceneNames(initiative).equals("Борис,Ария,Гоблин"));
        check("initiative order sorted",
                initiativeNames(initiative).equals("Борис,Ария,Гоблин"));
        sceneStore.setSceneCreatureInitiative(
                initScene.id, sceneIndex(initiative, "Ария"), 20);
        initiative = sceneStore.getScene(initScene.id);
        check("equal initiative sorted by name",
                sceneNames(initiative).equals("Ария,Борис,Гоблин"));

        sceneStore.setSceneCreatureHp(
                initScene.id, sceneIndex(initiative, "Гоблин"), 0);
        initiative = sceneStore.getScene(initScene.id);
        check("dead creature hidden from order",
                initiativeNames(initiative).equals("Ария,Борис"));
        check("dead creature stays in scene",
                sceneNames(initiative).equals("Ария,Борис,Гоблин"));
        sceneStore.setSceneCreatureHp(
                initScene.id, sceneIndex(initiative, "Гоблин"), 7);
        initiative = sceneStore.getScene(initScene.id);
        check("healed creature returns to order",
                initiativeNames(initiative).equals("Ария,Борис,Гоблин"));
        sceneStore.setSceneCreatureHp(
                initScene.id, sceneIndex(initiative, "Ария"), 0);
        initiative = sceneStore.getScene(initScene.id);
        check("player with zero hp stays in order",
                initiativeNames(initiative).equals("Ария,Борис,Гоблин"));
        sceneStore.setSceneCreatureInitiative(
                initScene.id, sceneIndex(initiative, "Ария"), 0);
        initiative = sceneStore.getScene(initScene.id);
        check("player with zero initiative hidden",
                initiativeNames(initiative).equals("Борис,Гоблин"));

        sceneStore.setSceneCreatureInitiative(
                initScene.id, sceneIndex(initiative, "Ария"), 56);
        initiative = sceneStore.getScene(initScene.id);
        sceneStore.setSceneCreatureInitiative(
                initScene.id, sceneIndex(initiative, "Борис"), 1);
        initiative = sceneStore.getScene(initScene.id);
        check("large initiative gap has no gaps",
                sceneNames(initiative).equals("Ария,Гоблин,Борис"));
        int hpBefore = initiative.creatures.get(
                sceneIndex(initiative, "Гоблин")).hp;
        check("clear initiative", sceneStore.clearSceneInitiative(initScene.id));
        initiative = sceneStore.getScene(initScene.id);
        check("clear resets all initiative",
                initiative.creatures.get(0).initiative == 0
                        && initiative.creatures.get(1).initiative == 0
                        && initiative.creatures.get(2).initiative == 0);
        check("clear keeps participants and hp",
                initiative.creatures.size() == 3
                        && initiative.creatures.get(
                                sceneIndex(initiative, "Гоблин")).hp == hpBefore);
        check("cleared order empty",
                Store.initiativeOrder(initiative).isEmpty());

        sceneStore.setSceneCreatureInitiative(
                initScene.id, sceneIndex(initiative, "Борис"), 33);
        initiative = sceneStore.getScene(initScene.id);
        sceneStore.setSceneCreatureHp(
                initScene.id, sceneIndex(initiative, "Борис"), 0);
        Store initReloaded = new Store(sceneFile);
        Store.Scene savedInitiative = initReloaded.getScene(initScene.id);
        Store.SceneCreature savedPlayer = savedInitiative.creatures.get(
                sceneIndex(savedInitiative, "Борис"));
        check("initiative persisted",
                savedPlayer.initiative == 33
                        && savedPlayer.type.equals("player")
                        && savedPlayer.hp == 0
                        && savedPlayer.dead);
        check("initiative order persisted",
                initiativeNames(savedInitiative).equals("Борис"));
        check("player scene numbering",
                Store.sceneCreatureLabels(savedInitiative).size() == 3);

        Store.Scene managed = sceneStore.createScene("Временная сцена");
        sceneStore.addCreatureToScene(
                managed.id, "/bestiary/598-harpy/", "Гарпия", 7);
        sceneStore.addCreatureToScene(
                managed.id, "/bestiary/598-harpy/", "Гарпия", 7);
        check("scene can be renamed",
                sceneStore.renameScene(managed.id, "Новая сцена")
                        && sceneStore.getScene(managed.id).name.equals("Новая сцена")
                        && sceneStore.getScene(managed.id).id.equals(managed.id));
        check("participant can be deleted",
                sceneStore.deleteSceneCreature(managed.id, 0)
                        && sceneStore.getScene(managed.id).creatures.size() == 1
                        && sceneStore.getScene(hpScene.id).creatures.size() == 3);
        check("scene can be deleted",
                sceneStore.deleteScene(managed.id)
                        && sceneStore.getScene(managed.id) == null
                        && sceneStore.getScene(hpScene.id) != null);

        sceneStore.createCharacter("Ария");
        sceneStore.addSpell("Ария",
                new Spell(1, "Свет", 0, false, "/spells/1-light/"));
        sceneStore.createCharacter("Борис");
        check("character can be renamed",
                sceneStore.renameCharacter("Ария", "Ария Новая")
                        && sceneStore.getCharacter("Ария") == null
                        && sceneStore.getCharacter("Ария Новая") != null);
        check("character rename keeps spells",
                sceneStore.getSpells("Ария Новая").size() == 1
                        && sceneStore.getSpells("Ария Новая").get(0).name.equals("Свет"));
        check("character rename rejects duplicate",
                !sceneStore.renameCharacter("Ария Новая", "Борис"));

        Store manageReloaded = new Store(sceneFile);
        check("scene management persisted",
                manageReloaded.getScene(hpScene.id) != null
                        && manageReloaded.getScene(managed.id) == null);
        check("character rename persisted",
                manageReloaded.getCharacter("Ария Новая") != null
                        && manageReloaded.getSpells("Ария Новая").size() == 1);

        check("spell link path parsed",
                DescriptionBlock.spellPath("/spells/353-darkness/")
                        .equals("/spells/353-darkness/")
                        && DescriptionBlock.spellPath(
                                "https://dnd.su/spells/353-darkness/")
                        .equals("/spells/353-darkness/"));
        List<DescriptionBlock> spellLinked = DescriptionBlock.fromHtml(
                "<div itemprop=\"description\"><p><a href='/spells/353-darkness/'>тьма</a></p></div>");
        boolean spellRunFound = false;
        for (DescriptionBlock block : spellLinked) {
            if (block.runs != null) {
                for (Run run : block.runs) {
                    if ("/spells/353-darkness/".equals(run.spell)) {
                        spellRunFound = true;
                    }
                }
            }
        }
        check("spell link preserved in creature html", spellRunFound);
        List<DescriptionBlock> spellStored = DescriptionBlock.fromStored(
                DescriptionBlock.storedValue(spellLinked));
        boolean spellStoredFound = false;
        for (DescriptionBlock block : spellStored) {
            if (block.runs != null) {
                for (Run run : block.runs) {
                    if ("/spells/353-darkness/".equals(run.spell)) {
                        spellStoredFound = true;
                    }
                }
            }
        }
        check("spell link survives storage", spellStoredFound);

        check("update semver comparison",
                UpdateService.isNewer("1.9.0", "v1.10.0")
                        && !UpdateService.isNewer("3.4.0", "v3.4.0")
                        && !UpdateService.isNewer("3.4.1", "v3.4.0"));
        check("update notes stay short before marker",
                "Коротко".equals(UpdateService.releaseNotes(
                        "Коротко\n<!-- app-summary-end -->\nДлинно"))
                        && "Текст".equals(
                                UpdateService.releaseNotes("  Текст  ")));
        String releaseJson = "{\"tag_name\":\"v3.4.1\","
                + "\"name\":\"MagicBook 3.4.1\","
                + "\"body\":\"Исправления\","
                + "\"html_url\":\"https://github.com/Zorgothor/MagicBook/releases/tag/v3.4.1\","
                + "\"draft\":false,\"prerelease\":false,"
                + "\"assets\":["
                + "{\"name\":\"MagicBook-Setup.exe\",\"browser_download_url\":\"https://example.com/setup.exe\"},"
                + "{\"name\":\"MagicBook.apk\",\"browser_download_url\":\"https://example.com/app.apk\"}]}";
        UpdateService.Release update = UpdateService.parse(releaseJson);
        check("github release parsed", update != null
                && update.version.equals("3.4.1"));
        check("windows update asset selected", update != null
                && UpdateService.pickAsset(update, "windows")
                .url.endsWith("setup.exe"));
        check("android update asset selected", update != null
                && UpdateService.pickAsset(update, "android")
                .url.endsWith("app.apk"));
        check("draft update rejected", UpdateService.parse(
                releaseJson.replace("\"draft\":false", "\"draft\":true")) == null);

        check("search finds last word",
                SearchUtils.matchesName("Огненный шар", "шар"));
        check("search finds several words any order",
                SearchUtils.matchesName(
                        "Древний Красный Дракон", "дракон красный"));
        check("search requires all words",
                !SearchUtils.matchesName("Огненный шар", "огненный меч"));
        check("search ignores case",
                SearchUtils.matchesName("Огненный шар", "ОГНЕННЫЙ ШАР"));

        // ---------- Резервная копия и восстановление ----------
        File backupDir = Files.createTempDirectory("magicbook_backup").toFile();
        File mainFile = new File(backupDir, "characters.json");
        File backupFile = new File(backupDir, "characters.backup.json");

        Store keeper = new Store(mainFile);
        keeper.createCharacter("Резерв");
        keeper.addSpell("Резерв", new Spell(7, "Свет", 0, false, "/spells/307-light"));
        keeper.save();
        check("first save writes main", mainFile.exists());
        check("backup created while writing", backupFile.exists());

        keeper.save();
        check("backup stays valid", backupFile.exists() && backupFile.length() > 0);

        try (FileOutputStream output = new FileOutputStream(mainFile)) {
            output.write("{ broken".getBytes(StandardCharsets.UTF_8));
        }
        Store restoredStore = new Store(mainFile);
        check("corrupted main restored from backup",
                restoredStore.listCharacters().contains("Резерв"));
        check("restored spells kept", restoredStore.getSpells("Резерв").size() == 1);

        String backupBefore = new String(
                Files.readAllBytes(backupFile.toPath()), StandardCharsets.UTF_8);
        restoredStore.save();
        String backupAfter = new String(
                Files.readAllBytes(backupFile.toPath()), StandardCharsets.UTF_8);
        check("backup not overwritten by corrupted main",
                backupAfter.equals(backupBefore));
        Store again = new Store(mainFile);
        check("data survives reload", again.listCharacters().contains("Резерв"));

        try (FileOutputStream output = new FileOutputStream(mainFile)) {
            output.write("not json".getBytes(StandardCharsets.UTF_8));
        }
        try (FileOutputStream output = new FileOutputStream(backupFile)) {
            output.write("not json".getBytes(StandardCharsets.UTF_8));
        }
        Store broken = new Store(mainFile);
        broken.save();
        check("broken files do not crash", mainFile.exists());

        // ---------- Защита от повторного добавления ----------
        Store dupStore = new Store(new File(backupDir, "dups.json"));
        dupStore.createCharacter("Дубли");
        Spell lightSpell = new Spell(7, "Свет", 0, false, "/spells/307-light");
        dupStore.addSpell("Дубли", lightSpell);
        dupStore.addSpell("Дубли", new Spell(7, "Свет", 0, false, "/spells/307-light"));
        check("duplicate spell not added", dupStore.getSpells("Дубли").size() == 1);
        check("hasSpell finds by link", dupStore.hasSpell("Дубли", lightSpell));
        check("hasSpell finds by name", dupStore.hasSpell("Дубли",
                new Spell(0, "свет", 0, false, "")));
        check("hasSpell ignores other spell", !dupStore.hasSpell("Дубли",
                new Spell(9, "Щит", 1, false, "/spells/309-shield")));

        JSONObject dupRoot = new JSONObject();
        dupRoot.put("version", 2);
        JSONArray dupCharacters = new JSONArray();
        JSONObject dupCharacter = new JSONObject();
        dupCharacter.put("name", "Старые дубли");
        JSONArray dupSpells = new JSONArray();
        for (int i = 0; i < 2; i++) {
            JSONObject item = new JSONObject();
            item.put("name", "Свет");
            item.put("level", 0);
            item.put("link", "/spells/307-light");
            dupSpells.put(item);
        }
        dupCharacter.put("spells", dupSpells);
        dupCharacters.put(dupCharacter);
        dupRoot.put("characters", dupCharacters);
        dupRoot.put("descriptions", new JSONObject());
        File dupFile = new File(backupDir, "legacy_dups.json");
        try (FileOutputStream output = new FileOutputStream(dupFile)) {
            output.write(dupRoot.toString().getBytes(StandardCharsets.UTF_8));
        }
        Store dupLegacy = new Store(dupFile);
        check("legacy duplicates collapsed on load",
                dupLegacy.getSpells("Старые дубли").size() == 1);

        // ---------- Старый файл ----------
        JSONArray legacy = new JSONArray();
        JSONObject legacyCharacter = new JSONObject();
        legacyCharacter.put("name", "Старый");
        JSONArray legacySpells = new JSONArray();
        JSONObject oldSpell = new JSONObject();
        oldSpell.put("id", 5);
        oldSpell.put("name", "Свет");
        oldSpell.put("level", 0);
        oldSpell.put("is_curse", true);
        oldSpell.put("link", "/spells/5-light");
        oldSpell.put("description", "СТАРОЕ ОПИСАНИЕ");
        legacySpells.put(oldSpell);
        JSONObject second = new JSONObject();
        second.put("id", 6);
        second.put("name", "Щит");
        second.put("level", 1);
        second.put("is_curse", false);
        second.put("link", "");
        legacySpells.put(second);
        legacyCharacter.put("spells", legacySpells);
        legacy.put(legacyCharacter);
        try (FileOutputStream output = new FileOutputStream(file)) {
            output.write(legacy.toString().getBytes(StandardCharsets.UTF_8));
        }

        Store migrated = new Store(file);
        check("legacy character loaded", migrated.listCharacters().size() == 1
                && migrated.listCharacters().get(0).equals("Старый"));
        check("legacy spells loaded", migrated.getSpells("Старый").size() == 2);
        check("legacy description migrated",
                DescriptionBlock.toPlainText(migrated.descriptions.get("/spells/5-light"))
                        .contains("СТАРОЕ ОПИСАНИЕ"));
        migrated.save();
        String migratedText = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
        JSONObject migratedRoot = new JSONObject(migratedText);
        check("migrated file version 2", migratedRoot.optInt("version") == 2);
        check("migrated descriptions wrapped",
                migratedRoot.optJSONObject("descriptions")
                        .optJSONObject("/spells/5-light")
                        .optJSONArray("blocks") != null);

        migrated.deleteCharacter("Старый");
        check("character deleted", migrated.listCharacters().isEmpty());
        check("its description pruned",
                !migrated.descriptions.containsKey("/spells/5-light"));

        // ---------- Призванные существа ----------
        check("creature relative link",
                DescriptionBlock.creaturePath("/bestiary/70-manes/")
                        .equals("/bestiary/70-manes/"));
        check("creature absolute link",
                DescriptionBlock.creaturePath("https://dnd.su/bestiary/66-dretch/")
                        .equals("/bestiary/66-dretch/"));
        check("creature homebrew link",
                DescriptionBlock.creaturePath(
                        "https://5e14.dnd.su/homebrew/bestiary/8401-reaper_spirit/")
                        .equals("/homebrew/bestiary/8401-reaper_spirit/"));
        check("creature filter link ignored",
                DescriptionBlock.creaturePath("/bestiary/?search=демон").isEmpty());
        check("creature foreign host ignored",
                DescriptionBlock.creaturePath("https://example.com/bestiary/70-manes/")
                        .isEmpty());
        check("creature spell link ignored",
                DescriptionBlock.creaturePath("/spells/201-fireball/").isEmpty());

        String summonHtml = "<div itemprop=\"description\"><p>Вы призываете "
                + "<a href=\"/bestiary/70-manes/\">мэйнов [manes]</a> и "
                + "<a href=\"https://dnd.su/bestiary/66-dretch/\">дретчей [dretch]</a>. "
                + "<a href=\"/bestiary/?search=демон\">фильтр демонов</a>.</p></div>";
        List<DescriptionBlock> summon = DescriptionBlock.fromHtml(summonHtml);
        java.util.LinkedHashMap<String, String> summonLinks =
                DescriptionBlock.collectCreatures(summon);
        check("spell keeps creature links", summonLinks.size() == 2
                && summonLinks.containsKey("/bestiary/70-manes/")
                && summonLinks.containsKey("/bestiary/66-dretch/"));
        check("spell creature label", summonLinks.get("/bestiary/70-manes/") != null
                && summonLinks.get("/bestiary/70-manes/").contains("мэйнов"));
        check("filter link has no creature",
                DescriptionBlock.toPlainText(summon).contains("фильтр демонов"));
        JSONObject summonStored = DescriptionBlock.storedValue(summon);
        check("creature survives storage",
                DescriptionBlock.collectCreatures(
                        DescriptionBlock.fromStored(summonStored)).size() == 2);

        String creatureHtml = "<ul class=\"params card__article-body\">"
                + "<li class=\"size-type-alignment\">Маленькое Исчадие (демон), "
                + "хаотично-злое<sup><span class=\"no-decor\">?</span></sup></li>"
                + "<li><strong>Класс Доспеха</strong> 9</li>"
                + "<li class=\"abilities\">"
                + "<div class=\"stat\"><div>Сил</div><div>10 (+0)</div></div>"
                + "<div class=\"stat\"><div>Лов</div><div>9 (-1)</div></div>"
                + "<div class=\"stat\"><div>Тел</div><div>13 (+1)</div></div>"
                + "<div class=\"stat\"><div>Инт</div><div>3 (-4)</div></div>"
                + "<div class=\"stat\"><div>Мдр</div><div>8 (-1)</div></div>"
                + "<div class=\"stat\"><div>Хар</div><div>4 (-3)</div></div>"
                + "</li>"
                + "<li class=\"subsection desc\"><h3 class=\"subsection-title\">Действия</h3>"
                + "<div><p><strong>Когти.</strong> Рукопашная атака: +2 к попаданию.</p></div>"
                + "</li></ul>";
        List<DescriptionBlock> creatureBlocks =
                DescriptionBlock.fromCreatureHtml(creatureHtml);
        String creatureText = DescriptionBlock.toPlainText(creatureBlocks);
        check("creature size line", creatureText.contains("Маленькое Исчадие"));
        check("creature tooltip dropped",
                !creatureText.split("\n")[0].contains("?"));
        check("creature armor line", creatureText.contains("Класс Доспеха 9"));
        check("creature ability table",
                creatureText.contains("Сил | Лов | Тел | Инт | Мдр | Хар")
                        && creatureText.contains("10 (+0) | 9 (-1) | 13 (+1) | 3 (-4) | 8 (-1) | 4 (-3)"));
        check("creature section heading", creatureText.contains("\nДействия"));
        check("creature attack paragraph", creatureText.contains("Когти."));

        String variantHtml = "<ul class=\"params card__article-body\">"
                + "<li class=\"size-type-alignment\">Большое Исчадие (демон), "
                + "хаотично-злое</li>"
                + "<li class=\"subsection desc\"><div class=\"additionalInfo\">"
                + "<h3 class=\"smallSectionTitle\">ВАРИАНТ: ПРИЗЫВ ДЕМОНА</h3>"
                + "<p>У некоторых демонов может быть действие, позволяющее им "
                + "призывать других демонов.</p>"
                + "<p>Призыв демона (1/день). Барлгура получает 30% шанс призыва.</p>"
                + "<span>Призванный демон появляется в свободном пространстве "
                + "в пределах 60 футов от призывателя</span>"
                + "<span style=\"font-size: 15px;\"> и действует как его союзник, "
                + "пока призыватель не отпустит.</span>"
                + "</div></li></ul>";
        List<DescriptionBlock> variantBlocks =
                DescriptionBlock.fromCreatureHtml(variantHtml);
        String variantText = DescriptionBlock.toPlainText(variantBlocks)
                .replace("\n", " ");
        check("variant heading kept",
                variantText.contains("ВАРИАНТ: ПРИЗЫВ ДЕМОНА"));
        check("variant tail span kept",
                variantText.contains("призыватель не отпустит."));
        check("variant tail paragraph complete",
                variantText.contains("Призванный демон появляется в свободном "
                        + "пространстве в пределах 60 футов от призывателя и "
                        + "действует как его союзник, пока призыватель не отпустит."));

        String shyHtml = "<ul class=\"params card__article-body\">"
                + "<li class=\"size-type-alignment\">Средний Гуманоид</li>"
                + "<li class=\"subsection desc\"><h3>Описание</h3><div>"
                + "<p>Большинство культистов воздуха ненавидят жре&shy;цов.</p>"
                + "</div></li></ul>";
        String shyText = DescriptionBlock.toPlainText(
                DescriptionBlock.fromCreatureHtml(shyHtml));
        check("soft hyphen joined", shyText.contains("жрецов")
                && !shyText.contains("\u00ad"));

        File creatureFile = new File(backupDir, "creatures.json");
        Store summonStore = new Store(creatureFile);
        summonStore.createCharacter("Призыватель");
        Spell summonSpell = new Spell(2202, "Призыв низших демонов", 3, false,
                "/spells/2202-summon-lesser-demons/");
        summonStore.addSpell("Призыватель", summonSpell);
        summonStore.setDescription(summonSpell, summon);
        summonStore.setCreature("/bestiary/70-manes/", "Мэйн [Manes]", creatureBlocks);
        summonStore.save();
        check("creature saved", summonStore.hasCreature("/bestiary/70-manes/"));
        check("creature name saved",
                summonStore.getCreature("/bestiary/70-manes/").name.equals("Мэйн [Manes]"));
        summonStore.setCreature("/spells/1-x/", "Нет", creatureBlocks);
        check("invalid creature path ignored", summonStore.creatures.size() == 1);

        Store summonReloaded = new Store(creatureFile);
        check("creature loaded", summonReloaded.hasCreature("/bestiary/70-manes/"));
        check("creature blocks loaded", summonReloaded.getCreature("/bestiary/70-manes/")
                != null && DescriptionBlock.toPlainText(
                summonReloaded.getCreature("/bestiary/70-manes/").blocks)
                .contains("Класс Доспеха 9"));
        summonReloaded.deleteSpell("Призыватель",
                summonReloaded.getSpells("Призыватель").get(0));
        check("creature pruned with last owner",
                !summonReloaded.hasCreature("/bestiary/70-manes/"));

        // ---------- Живой dnd.su ----------
        List<Spell> catalog;
        try {
            catalog = DndApi.fetchSpells();
            check("catalog fetched", catalog.size() > 400);
            System.out.println("CATALOG_SIZE " + catalog.size());
        } catch (Exception exception) {
            check("catalog fetched", false);
            System.out.println("CATALOG_ERROR " + esc(String.valueOf(exception)));
            catalog = null;
        }

        if (catalog != null) {
            Spell fireballSpell = find(catalog, "Огненный шар");
            check("fireball found", fireballSpell != null);
            if (fireballSpell != null) {
                List<DescriptionBlock> blocks = DndApi.fetchDescription(fireballSpell.link);
                check("description fetched", blocks != null && !blocks.isEmpty());
                if (blocks != null) {
                    String text = DescriptionBlock.toPlainText(blocks);
                    check("description has parameters", text.contains("Время накладывания"));
                    check("description has damage", text.contains("8к6"));
                    check("html stripped", !text.contains("<"));
                    check("fireball no tables",
                            countType(blocks, DescriptionBlock.TABLE) == 0);
                }
            }

            try {
                DndApi.Creature manes = DndApi.fetchCreature("/bestiary/70-manes/");
                check("creature fetched live", manes != null && !manes.blocks.isEmpty());
                if (manes != null) {
                    check("creature name live", manes.name.contains("Мэйн"));
                    check("creature stats live", DescriptionBlock.toPlainText(manes.blocks)
                            .contains("Класс Доспеха"));
                    check("creature link live",
                            manes.link.equals("/bestiary/70-manes/"));
                }
            } catch (Exception exception) {
                check("creature fetched live", false);
                System.out.println("CREATURE_ERROR " + esc(String.valueOf(exception)));
            }

            Spell weather = find(catalog, "Власть над погодой");
            check("weather found", weather != null);            if (weather != null) {
                List<DescriptionBlock> blocks = DndApi.fetchDescription(weather.link);
                check("weather fetched", blocks != null && !blocks.isEmpty());
                if (blocks != null) {
                    List<String> headings = new ArrayList<>();
                    for (DescriptionBlock block : blocks) {
                        if (block.type.equals(DescriptionBlock.HEADING)) {
                            headings.add(block.text);
                        }
                    }
                    check("weather headings", headings.contains("Осадки")
                            && headings.contains("Температура")
                            && headings.contains("Ветер"));
                    check("weather tables",
                            countType(blocks, DescriptionBlock.TABLE) == 3);
                    DescriptionBlock firstTable = firstType(blocks, DescriptionBlock.TABLE);
                    check("weather table header", firstTable != null && firstTable.header);
                    check("weather table cells", firstTable != null
                            && firstTable.rows.get(1).get(1).equals("Чистое небо"));
                    JSONObject wrapped = DescriptionBlock.storedValue(blocks);
                    check("weather stored roundtrip", DescriptionBlock.toPlainText(
                            DescriptionBlock.fromStored(wrapped))
                            .equals(DescriptionBlock.toPlainText(blocks)));
                }
            }

            check("empty query filter works", catalog.stream()
                    .filter(s -> s.name.toLowerCase().startsWith("огн")).count() > 0);
        }

        // ---------- Ссылки на Бестиарий в описаниях ----------
        String bestiaryHtml = "<div itemprop=\"description\"><p>Выберите "
                + "<a href=\"/bestiary/?search=&kind=демон&type=31&danger=18\">"
                + "5 или ниже</a> и "
                + "<a href=\"/bestiary/70-manes/\">мэйна [manes]</a>.</p></div>";
        List<DescriptionBlock> bestiaryBlocks = DescriptionBlock.fromHtml(bestiaryHtml);
        String bestiaryHref = "";
        String creatureHref = "";
        for (DescriptionBlock block : bestiaryBlocks) {
            for (Run run : block.runs) {
                if (!run.bestiary.isEmpty()) {
                    bestiaryHref = run.bestiary;
                }
                if (!run.creature.isEmpty()) {
                    creatureHref = run.creature;
                }
            }
        }
        check("bestiary filter link parsed", bestiaryHref.contains("type=31"));
        check("bestiary creature link parsed",
                "/bestiary/70-manes/".equals(creatureHref));
        JSONObject bestiaryStored = DescriptionBlock.storedValue(bestiaryBlocks);
        List<DescriptionBlock> bestiaryRestored =
                DescriptionBlock.fromStored(bestiaryStored);
        boolean bestiaryKept = false;
        for (DescriptionBlock block : bestiaryRestored) {
            for (Run run : block.runs) {
                if (!run.bestiary.isEmpty() && run.bestiary.equals(bestiaryHref)) {
                    bestiaryKept = true;
                }
            }
        }
        check("bestiary link persisted", bestiaryKept);

        // ---------- Живой бестиарий ----------
        try {
            BestiaryApi.Snapshot bestiary = BestiaryApi.get(true);
            check("bestiary fetched", bestiary.creatures.size() > 2000);
            boolean sorted = true;
            String previous = "";
            for (BestiaryApi.Creature creature : bestiary.creatures) {
                String key = BestiaryApi.normalizeName(creature.name);
                if (previous.compareTo(key) > 0) {
                    sorted = false;
                    break;
                }
                previous = key;
            }
            check("bestiary sorted", sorted);
            check("bestiary letters", bestiary.letters.contains("а")
                    && bestiary.letters.contains("я"));
            check("bestiary cr values", bestiary.crValues.contains("0")
                    && bestiary.crValues.contains("30"));
            check("bestiary size categories", bestiary.sizeOrder.contains("Средний"));
            check("bestiary type categories", bestiary.typeOrder.contains("Исчадие"));
            check("bestiary type map", "Исчадие".equals(bestiary.typeByCode.get("31")));
            BestiaryLinks.Target linkTarget = BestiaryLinks.parse(
                    "https://dnd.su/bestiary/?type=31&danger=18", bestiary);
            check("bestiary external filters", linkTarget.filters.containsKey("type")
                    && linkTarget.filters.containsKey("cr")
                    && linkTarget.filters.get("type").contains("Исчадие")
                    && linkTarget.filters.get("cr").contains("5"));
            BestiaryApi.Creature target = null;
            for (BestiaryApi.Creature creature : bestiary.creatures) {
                if ("Аластра".equals(creature.name)) {
                    target = creature;
                    break;
                }
            }
            check("bestiary known creature", target != null);
            if (target != null) {
                DndApi.Creature loaded = BestiaryApi.fetchDetails(target.link);
                check("bestiary details", loaded != null && !loaded.blocks.isEmpty());
            }
        } catch (Exception exception) {
            check("bestiary fetched", false);
            System.out.println("BESTIARY_ERROR " + esc(String.valueOf(exception)));
        }

        // ---------- Магические предметы ----------
        check("item id from link", "94".equals(
                MagicItemsApi.normalizeItemId(
                        "https://dnd.su/items/94-ring-of-protection/")));
        check("item id raw", "2337".equals(
                MagicItemsApi.normalizeItemId("2337")));
        check("item path foreign ignored", DescriptionBlock.itemPath(
                "https://example.com/items/94-x/").isEmpty());
        String itemHtml = "<div itemprop=\"description\"><p>Наденьте "
                + "<a href=\"/items/94-ring-of-protection/\">кольцо</a>.</p></div>";
        List<DescriptionBlock> itemLinked = DescriptionBlock.fromHtml(itemHtml);
        String itemHref = "";
        for (DescriptionBlock block : itemLinked) {
            if (block.runs != null) {
                for (Run run : block.runs) {
                    if (run.item != null && !run.item.isEmpty()) {
                        itemHref = run.item;
                    }
                }
            }
        }
        check("item link parsed",
                "/items/94-ring-of-protection/".equals(itemHref));
        JSONObject itemStored = DescriptionBlock.storedValue(itemLinked);
        boolean itemStoredFound = false;
        for (DescriptionBlock block : DescriptionBlock.fromStored(itemStored)) {
            if (block.runs != null) {
                for (Run run : block.runs) {
                    if ("/items/94-ring-of-protection/".equals(run.item)) {
                        itemStoredFound = true;
                    }
                }
            }
        }
        check("item link persisted", itemStoredFound);

        try {
            MagicItemsApi.Snapshot itemsData = MagicItemsApi.get(true);
            check("items fetched", itemsData.items.size() > 800);
            boolean itemsSorted = true;
            String prevItem = "";
            for (MagicItemsApi.Item value : itemsData.items) {
                String key = SearchUtils.normalizeName(value.name);
                if (prevItem.compareTo(key) > 0) {
                    itemsSorted = false;
                    break;
                }
                prevItem = key;
            }
            check("items sorted", itemsSorted);
            check("items type categories",
                    itemsData.typeOrder.contains("Кольцо")
                    && itemsData.typeOrder.contains("Чудесный предмет"));
            check("items rarity categories",
                    itemsData.rarityOrder.contains("Редкий")
                    && itemsData.rarityOrder.contains("Легендарный"));
            check("items attunement categories",
                    itemsData.attunementOrder.contains("Требуется настройка")
                    && itemsData.attunementOrder.contains(
                            "Не требуется настройка"));
            MagicItemsApi.Item ring = MagicItemsApi.getItem("94");
            check("item by id", ring != null
                    && ring.name.contains("Кольцо защиты")
                    && ring.link.equals("/items/94-ring-of-protection/")
                    && ring.types.contains("Кольцо")
                    && ring.rarities.contains("Редкий")
                    && ring.requiresAttunement);
            MagicItemsApi.Item ringByLink = MagicItemsApi.getItem(
                    "/items/94-ring-of-protection/");
            check("item by link", ringByLink != null
                    && "94".equals(ringByLink.id));
            MagicItemsApi.Details details = MagicItemsApi.getDetails("94");
            check("item details", details != null && !details.blocks.isEmpty()
                    && details.name.contains("Кольцо защиты"));
            if (details != null) {
                String text = DescriptionBlock.toPlainText(details.blocks);
                check("item details formatting",
                        text.contains("требуется настройка")
                        && text.contains("Рекомендованная стоимость")
                        && text.contains("КД"));
            }
            MagicItemsApi.Details cachedDetails =
                    MagicItemsApi.getDetails("94");
            check("item details cached", cachedDetails == details);
            MagicItemsApi.Item bag = MagicItemsApi.getItem("227");
            check("bag item found", bag != null
                    && bag.name.contains("Сумка хранения"));
            if (bag != null) {
                MagicItemsApi.Details bagDetails =
                        MagicItemsApi.getDetails(bag.id);
                boolean hasItemLink = false;
                if (bagDetails != null) {
                    for (DescriptionBlock block : bagDetails.blocks) {
                        List<Run> runs = new ArrayList<>();
                        if (block.runs != null) {
                            runs.addAll(block.runs);
                        }
                        if (block.label != null) {
                            runs.addAll(block.label);
                        }
                        if (block.value != null) {
                            runs.addAll(block.value);
                        }
                        for (Run run : runs) {
                            if ("/items/242-heward_s_handy_haversack/"
                                    .equals(run.item)) {
                                hasItemLink = true;
                            }
                        }
                    }
                }
                check("item description keeps item links", hasItemLink);
            }
        } catch (Exception exception) {
            check("items fetched", false);
            System.out.println("ITEMS_ERROR " + esc(String.valueOf(exception)));
        }

        // ---------- Магические предметы персонажа ----------
        File ciFile = new File(backupDir, "character_items.json");
        Store ciStore = new Store(ciFile);
        Store.Character ariaChar = ciStore.createCharacter("Ария");
        Store.Character borisChar = ciStore.createCharacter("Борис");
        check("character id generated",
                ariaChar.id != null && !ariaChar.id.isEmpty()
                        && !ariaChar.id.equals(borisChar.id));
        List<String> ringTypes = new ArrayList<>();
        ringTypes.add("Кольцо");
        List<String> ringRarities = new ArrayList<>();
        ringRarities.add("Редкий");
        List<String> ringAttunement = new ArrayList<>();
        ringAttunement.add("Требуется настройка");
        Store.CharacterItem ci1 = ciStore.addCharacterItem("Ария", "94",
                "Кольцо защиты", "/items/94-ring-of-protection/",
                ringTypes, ringRarities, ringAttunement);
        check("character item created", ci1 != null
                && ci1.itemId.equals("94")
                && ci1.characterId.equals(ariaChar.id)
                && ci1.number == 1 && !ci1.id.isEmpty());
        check("single item displayed without number",
                "Кольцо защиты".equals(
                        ciStore.characterItemDisplayName("Ария", ci1)));
        Store.CharacterItem ci2 = ciStore.addCharacterItem("Ария", "94",
                "Кольцо защиты", "/items/94-ring-of-protection/",
                ringTypes, ringRarities, ringAttunement);
        Store.CharacterItem ci3 = ciStore.addCharacterItem("Ария", "94",
                "Кольцо защиты", "/items/94-ring-of-protection/",
                ringTypes, ringRarities, ringAttunement);
        check("duplicate instances numbered",
                ci2 != null && ci3 != null && !ci1.id.equals(ci2.id)
                        && !ci2.id.equals(ci3.id) && ci2.number == 2
                        && ci3.number == 3 && "Кольцо защиты №2".equals(
                                ciStore.characterItemDisplayName(
                                        "Ария", ci2)));
        Store.CharacterItem borisItem = ciStore.addCharacterItem("Борис",
                "94", "Кольцо защиты", "/items/94-ring-of-protection/",
                ringTypes, ringRarities, ringAttunement);
        check("other character numbering isolated",
                borisItem != null && borisItem.number == 1
                        && !borisItem.id.equals(ci1.id)
                        && ciStore.getCharacterItems("Борис").size() == 1);
        check("delete instance by id",
                ciStore.deleteCharacterItem("Ария", ci2.id)
                        && ciStore.getCharacterItems("Ария").size() == 2
                        && ciStore.getCharacterItem("Ария", ci2.id) == null);
        check("numbers preserved after delete",
                "Кольцо защиты №1".equals(
                        ciStore.characterItemDisplayName("Ария", ci1))
                        && "Кольцо защиты №3".equals(
                                ciStore.characterItemDisplayName(
                                        "Ария", ci3)));
        Store.CharacterItem ci4 = ciStore.addCharacterItem("Ария", "94",
                "Кольцо защиты", "/items/94-ring-of-protection/",
                ringTypes, ringRarities, ringAttunement);
        check("next number after delete", ci4 != null && ci4.number == 4);
        ciStore.cacheMagicItem("94", "Кольцо защиты",
                "/items/94-ring-of-protection/", sampleBlocks());
        Store ciReloaded = new Store(ciFile);
        check("character items persist",
                ciReloaded.getCharacter("Ария").id.equals(ariaChar.id)
                        && ciReloaded.getCharacterItems("Ария").size() == 3);
        List<Store.CharacterItem> reloadedAria =
                ciReloaded.getCharacterItems("Ария");
        check("numbering and ids persist", reloadedAria.size() == 3
                && reloadedAria.get(0).id.equals(ci1.id)
                && reloadedAria.get(0).number == 1
                && reloadedAria.get(1).id.equals(ci3.id)
                && reloadedAria.get(1).number == 3
                && reloadedAria.get(2).id.equals(ci4.id)
                && reloadedAria.get(2).number == 4);
        Store.MagicItemInfo ciInfo = ciReloaded.getMagicItemInfo("94");
        check("magic item cache persisted", ciInfo != null
                && "Кольцо защиты".equals(ciInfo.name)
                && !ciInfo.blocks.isEmpty());
        check("instance stored without full description",
                ciReloaded.deleteCharacterItem("Борис", borisItem.id)
                        && ciReloaded.getMagicItemInfo("94") != null);
        ciReloaded.deleteCharacterItem("Ария", ci1.id);
        ciReloaded.deleteCharacterItem("Ария", ci3.id);
        ciReloaded.deleteCharacterItem("Ария", ci4.id);
        check("unused magic item cache pruned",
                ciReloaded.getMagicItemInfo("94") == null);

        File legacyCiFile = new File(backupDir, "legacy_ci.json");
        JSONObject legacyCiRoot = new JSONObject();
        legacyCiRoot.put("version", 2);
        JSONArray legacyCiChars = new JSONArray();
        JSONObject legacyCiChar = new JSONObject();
        legacyCiChar.put("name", "Старый");
        legacyCiChar.put("spells", new JSONArray());
        legacyCiChars.put(legacyCiChar);
        legacyCiRoot.put("characters", legacyCiChars);
        try (FileOutputStream output = new FileOutputStream(legacyCiFile)) {
            output.write(legacyCiRoot.toString().getBytes(
                    StandardCharsets.UTF_8));
        }
        Store legacyCi = new Store(legacyCiFile);
        check("legacy character gets id",
                legacyCi.getCharacter("Старый").id != null
                        && !legacyCi.getCharacter("Старый").id.isEmpty()
                        && legacyCi.getCharacterItems("Старый").isEmpty());
        legacyCi.save();
        JSONObject legacyCiSaved = new JSONObject(new String(
                Files.readAllBytes(legacyCiFile.toPath()),
                StandardCharsets.UTF_8));
        JSONObject legacyCiSavedChar =
                legacyCiSaved.optJSONArray("characters").optJSONObject(0);
        check("legacy character migrated with items and cache",
                legacyCiSavedChar.has("id")
                        && legacyCiSavedChar.has("items")
                        && legacyCiSaved.has("magic_items"));

        // ---------- Заряды магических предметов ----------
        check("charges parser detects explicit phrase",
                ItemCharges.parseText("У этого предмета 7 зарядов.")
                        .detected
                        && ItemCharges.parseText(
                                "У этого предмета 7 зарядов.").max == 7);
        check("charges parser detects presence without maximum",
                ItemCharges.parseText("Предмет имеет заряды.").detected
                        && ItemCharges.parseText(
                                "Предмет имеет заряды.").max == 0);
        check("charges parser rejects negated phrase",
                !ItemCharges.parseText("Предмет не имеет зарядов.").detected
                        && !ItemCharges.parseText(
                                "У предмета нет зарядов.").detected);
        check("charges parser ignores random mention",
                !ItemCharges.parseText(
                        "На мече выгравирован знак заряда.").detected
                        && !ItemCharges.parseText(
                                "Каждый раз тратит 1 заряд.").detected);
        check("charges parser extracts maximum forms",
                ItemCharges.parseText(
                        "Максимальное количество зарядов: 5").max == 5
                        && ItemCharges.parseText(
                                "Содержит 10 зарядов.").max == 10
                        && ItemCharges.parseText(
                                "Зарядов у предмета: 7").max == 7
                        && ItemCharges.parseText(
                                "Заряды | 7").max == 7);
        check("charges input helpers validate values",
                ItemCharges.parseMaxValue("") == 0
                        && ItemCharges.parseMaxValue("0") == 0
                        && ItemCharges.parseMaxValue("7") == 7
                        && ItemCharges.parseMaxValue("1.5") == -1
                        && ItemCharges.parseMaxValue("120") == -1
                        && ItemCharges.parseCurrentValue("3", 7) == 3
                        && ItemCharges.parseCurrentValue("8", 7) == -1
                        && ItemCharges.parseCurrentValue("abc", 7) == -1
                        && ItemCharges.parseCurrentValue("0", 7) == 0);

        File cqFile = new File(backupDir, "character_charges.json");
        Store cqStore = new Store(cqFile);
        cqStore.createCharacter("Ария");
        cqStore.createCharacter("Борис");
        List<DescriptionBlock> chargedBlocks = DescriptionBlock.fromHtml(
                "<div itemprop=\"description\"><p>У этого предмета 7 "
                        + "зарядов. Вы можете потратить 1 заряд.</p></div>");
        List<DescriptionBlock> plainBlocks = DescriptionBlock.fromHtml(
                "<div itemprop=\"description\"><p>Простое кольцо.</p>"
                        + "</div>");
        List<String> cTypes = new ArrayList<>();
        cTypes.add("Палочка");
        List<String> cRarities = new ArrayList<>();
        cRarities.add("Необычный");
        List<String> cAttune = new ArrayList<>();
        cAttune.add("Требуется настройка");
        Store.CharacterItem cw1 = cqStore.addCharacterItem("Ария", "50",
                "Волшебная палочка", "/items/50-wand/",
                cTypes, cRarities, cAttune);
        cqStore.cacheMagicItem("50", "Волшебная палочка",
                "/items/50-wand/", chargedBlocks);
        check("android charged item detected automatically",
                cw1.chargesEnabled && !cw1.chargesManual
                        && cw1.chargesCurrent == 0 && cw1.chargesMax == 7
                        && "0/7".equals(
                                cqStore.characterItemChargesText(cw1)));
        Store.CharacterItem cw2 = cqStore.addCharacterItem("Ария", "50",
                "Волшебная палочка", "/items/50-wand/",
                cTypes, cRarities, cAttune);
        check("android duplicate instances independent",
                cw2 != null && cw2.chargesEnabled && cw2.chargesCurrent == 0
                        && cw2.chargesMax == 7
                        && !cw1.id.equals(cw2.id));
        cqStore.setCharacterItemChargesCurrent("Ария", cw1.id, 3);
        check("android current charges update selected instance only",
                cw1.chargesCurrent == 3 && cw2.chargesCurrent == 0);
        check("android charges clamp to maximum",
                cqStore.setCharacterItemChargesCurrent(
                        "Ария", cw1.id, 20).chargesCurrent == 7);
        cqStore.setCharacterItemChargesCurrent("Ария", cw1.id, 3);
        cqStore.setCharacterItemChargesEnabled("Ария", cw1.id, false);
        check("android manual disable isolated",
                !cw1.chargesEnabled && cw1.chargesManual
                        && cw2.chargesEnabled);
        cqStore.cacheMagicItem("50", "Волшебная палочка",
                "/items/50-wand/", chargedBlocks);
        check("android reparse keeps manual disable",
                !cw1.chargesEnabled && cw2.chargesEnabled);
        Store.CharacterItem cw1Enabled = cqStore
                .setCharacterItemChargesEnabled("Ария", cw1.id, true);
        check("android manual enable starts from zero keeps maximum",
                cw1Enabled != null && cw1Enabled.chargesEnabled
                        && cw1Enabled.chargesManual
                        && cw1Enabled.chargesCurrent == 0
                        && cw1Enabled.chargesMax == 7);
        cqStore.setCharacterItemChargesCurrent("Ария", cw1.id, 5);
        cqStore.setCharacterItemChargesEnabled("Ария", cw2.id, false);
        Store.CharacterItem cwBoris = cqStore.addCharacterItem("Борис",
                "50", "Волшебная палочка", "/items/50-wand/",
                cTypes, cRarities, cAttune);
        check("android other character isolated",
                cwBoris != null && cwBoris.chargesEnabled
                        && cwBoris.chargesCurrent == 0
                        && cw1.chargesCurrent == 5);
        Store.CharacterItem cPlain = cqStore.addCharacterItem("Ария", "51",
                "Кольцо", "/items/51-ring/",
                cTypes, cRarities, cAttune);
        cqStore.cacheMagicItem("51", "Кольцо", "/items/51-ring/",
                plainBlocks);
        check("android unrecognized item has no counter",
                !cPlain.chargesEnabled && cPlain.chargesMax == 0);
        Store.CharacterItem cPlainOn = cqStore
                .setCharacterItemChargesEnabled("Ария", cPlain.id, true);
        check("android manual enable creates zero counter",
                cPlainOn != null && cPlainOn.chargesEnabled
                        && cPlainOn.chargesManual
                        && cPlainOn.chargesCurrent == 0
                        && cPlainOn.chargesMax == 0);
        cqStore.setCharacterItemChargesCurrent("Ария", cPlain.id, 42);
        check("android unknown maximum allows 0..99",
                cqStore.setCharacterItemChargesCurrent(
                        "Ария", cPlain.id, 150).chargesCurrent == 99);
        Store cqReloaded = new Store(cqFile);
        Store.CharacterItem rcw1 =
                cqReloaded.getCharacterItem("Ария", cw1.id);
        Store.CharacterItem rcw2 =
                cqReloaded.getCharacterItem("Ария", cw2.id);
        Store.CharacterItem rcPlain =
                cqReloaded.getCharacterItem("Ария", cPlain.id);
        check("android charges persist after reload",
                rcw1 != null && rcw1.chargesEnabled
                        && rcw1.chargesManual && rcw1.chargesCurrent == 5
                        && rcw1.chargesMax == 7
                        && rcw2 != null && !rcw2.chargesEnabled
                        && rcw2.chargesManual
                        && rcPlain != null && rcPlain.chargesEnabled
                        && rcPlain.chargesCurrent == 99
                        && rcPlain.chargesMax == 0);
        cqReloaded.cacheMagicItem("50", "Волшебная палочка",
                "/items/50-wand/", chargedBlocks);
        check("android manual override survives reparse after reload",
                !cqReloaded.getCharacterItem("Ария", cw2.id).chargesEnabled);
        cqReloaded.deleteCharacterItem("Ария", cw1.id);
        check("android deleting instance removes charges",
                cqReloaded.getCharacterItem("Ария", cw1.id) == null
                        && cqReloaded.getCharacterItem("Ария", cw2.id)
                        != null);
        cqReloaded.save();
        JSONObject cqSaved = new JSONObject(new String(
                Files.readAllBytes(cqFile.toPath()),
                StandardCharsets.UTF_8));
        JSONObject cqItemJson = cqSaved.optJSONArray("characters")
                .optJSONObject(0).optJSONArray("items").optJSONObject(0);
        check("android saved item has charges fields",
                cqItemJson.has("charges_enabled")
                        && cqItemJson.has("charges_manual")
                        && cqItemJson.has("charges_current")
                        && cqItemJson.has("charges_max")
                        && cqItemJson.has("charges_max_manual"));

        File cmFile = new File(backupDir, "character_charges_max.json");
        Store cmStore = new Store(cmFile);
        cmStore.createCharacter("Ария");
        Store.CharacterItem cmItem = cmStore.addCharacterItem("Ария",
                "60", "Палочка максимума", "/items/60-wand/",
                cTypes, cRarities, cAttune);
        cmStore.cacheMagicItem("60", "Палочка максимума",
                "/items/60-wand/", chargedBlocks);
        cmStore.setCharacterItemChargesCurrent("Ария", cmItem.id, 6);
        Store.CharacterItem cmLowered = cmStore
                .setCharacterItemChargesMax("Ария", cmItem.id, 5);
        check("android manual max lowers max and clamps current",
                cmLowered != null && cmLowered.chargesMax == 5
                        && cmLowered.chargesMaxManual
                        && cmLowered.chargesCurrent == 5);
        Store.CharacterItem cmRaised = cmStore
                .setCharacterItemChargesMax("Ария", cmItem.id, 10);
        check("android manual max can be increased",
                cmRaised != null && cmRaised.chargesMax == 10
                        && cmRaised.chargesCurrent == 5);
        Store.CharacterItem cmCleared = cmStore
                .setCharacterItemChargesMax("Ария", cmItem.id, 0);
        check("android zero max means unknown",
                cmCleared != null && cmCleared.chargesMax == 0
                        && cmCleared.chargesMaxManual
                        && "5".equals(
                                cmStore.characterItemChargesText(cmCleared)));
        cmStore.cacheMagicItem("60", "Палочка максимума",
                "/items/60-wand/", chargedBlocks);
        check("android reparse does not overwrite manual max",
                cmStore.getCharacterItem("Ария", cmItem.id).chargesMax == 0);
        check("android manual max above 99 is capped",
                cmStore.setCharacterItemChargesMax(
                        "Ария", cmItem.id, 120).chargesMax == 99);
        cmStore.setCharacterItemChargesMax("Ария", cmItem.id, 12);
        cmStore.setCharacterItemChargesCurrent("Ария", cmItem.id, 9);
        Store cmReloaded = new Store(cmFile);
        Store.CharacterItem rcm =
                cmReloaded.getCharacterItem("Ария", cmItem.id);
        check("android manual max persists after reload",
                rcm != null && rcm.chargesMax == 12
                        && rcm.chargesMaxManual && rcm.chargesCurrent == 9);
        cmReloaded.cacheMagicItem("60", "Палочка максимума",
                "/items/60-wand/", chargedBlocks);
        check("android manual max survives reparse after reload",
                cmReloaded.getCharacterItem("Ария", cmItem.id).chargesMax
                        == 12);
        cmReloaded.setCharacterItemChargesEnabled(
                "Ария", cmItem.id, false);
        Store.CharacterItem rcmEnabled = cmReloaded
                .setCharacterItemChargesEnabled("Ария", cmItem.id, true);
        check("android toggle charges keeps manual max",
                rcmEnabled != null && rcmEnabled.chargesEnabled
                        && rcmEnabled.chargesMax == 12
                        && rcmEnabled.chargesMaxManual);

        System.out.println("FAILURES " + failures);
        if (failures > 0) {
            System.exit(1);
        }
    }

    private static int countType(List<DescriptionBlock> blocks, String type) {
        int count = 0;
        if (blocks != null) {
            for (DescriptionBlock block : blocks) {
                if (block.type.equals(type)) {
                    count++;
                }
            }
        }
        return count;
    }

    private static DescriptionBlock firstType(List<DescriptionBlock> blocks, String type) {
        if (blocks != null) {
            for (DescriptionBlock block : blocks) {
                if (block.type.equals(type)) {
                    return block;
                }
            }
        }
        return null;
    }

    private static Spell find(List<Spell> spells, String name) {
        for (Spell spell : spells) {
            if (spell.name.equalsIgnoreCase(name)) {
                return spell;
            }
        }
        return null;
    }
}
