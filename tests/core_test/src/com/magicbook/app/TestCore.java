package com.magicbook.app;

import com.magicbook.app.api.BestiaryApi;
import com.magicbook.app.api.BestiaryLinks;
import com.magicbook.app.api.DndApi;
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
