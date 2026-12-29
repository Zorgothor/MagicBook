package com.magicbook.app;

import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public final class Dice {
        public int count;
        public int sides;
        public int bonus;
        public int multiplier;

        Dice(int count, int sides, int bonus, int multiplier) {
            this.count = count;
            this.sides = sides;
            this.bonus = bonus;
            this.multiplier = multiplier;
        }
    public static final Pattern DICE_PATTERN = Pattern.compile(
            "(?<![\\p{L}\\p{N}])(\\d{0,3})\\s*[кk]\\s*(\\d{1,4})"
                    + "(?:\\s*([+\\-−])\\s*(\\d{1,5}))?"
                    + "(?:\\s*[×x*]\\s*(\\d{1,5}))?"
                    + "(?![\\p{L}\\p{N}])",
            Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
    private static final SecureRandom DICE_RANDOM = new SecureRandom();

    public static Dice parseDice(String value) {
        if (value == null) {
            return null;
        }
        Matcher match = DICE_PATTERN.matcher(value);
        if (!match.matches()) {
            return null;
        }
        try {
            int count = match.group(1) == null || match.group(1).isEmpty()
                    ? 1 : Integer.parseInt(match.group(1));
            int sides = Integer.parseInt(match.group(2));
            int bonus = match.group(4) == null
                    ? 0 : Integer.parseInt(match.group(4));
            if ("-".equals(match.group(3)) || "−".equals(match.group(3))) {
                bonus = -bonus;
            }
            int multiplier = match.group(5) == null
                    ? 1 : Integer.parseInt(match.group(5));
            if (count <= 0 || sides <= 0 || count > 1000 || sides > 1000
                    || multiplier <= 0 || multiplier > 10000) {
                return null;
            }
            return new Dice(count, sides, bonus, multiplier);
        } catch (Exception e) {
            return null;
        }
    }

    public static final class DiceRoll {
        public final int total;
        public final boolean critical;

        DiceRoll(int total, boolean critical) {
            this.total = total;
            this.critical = critical;
        }
    }

    public static DiceRoll rollDiceResult(Dice dice) {
        if (dice == null) {
            return new DiceRoll(0, false);
        }
        int total = 0;
        boolean critical = false;
        for (int index = 0; index < dice.count; index++) {
            int value = DICE_RANDOM.nextInt(dice.sides) + 1;
            total += value;
            if (dice.sides == 20 && value == 20) {
                critical = true;
            }
        }
        long result = (long) total * dice.multiplier + dice.bonus;
        if (result > Integer.MAX_VALUE) {
            result = Integer.MAX_VALUE;
        } else if (result < Integer.MIN_VALUE) {
            result = Integer.MIN_VALUE;
        }
        return new DiceRoll((int) result, critical);
    }

    public static int rollDice(Dice dice) {
        return rollDiceResult(dice).total;
    }

    public static List<Run> diceRuns(List<Run> runs) {
        List<Run> result = new ArrayList<>();
        if (runs == null) {
            return result;
        }
        for (Run run : runs) {
            if (run == null) {
                continue;
            }
            String text = run.text == null ? "" : run.text;
            if (text.isEmpty() || run.br || !run.creature.isEmpty()
                    || !run.spell.isEmpty()
                    || (run.item != null && !run.item.isEmpty())
                    || !run.bestiary.isEmpty()) {
                result.add(run);
                continue;
            }
            Matcher match = DICE_PATTERN.matcher(text);
            int position = 0;
            boolean found = false;
            while (match.find()) {
                Dice dice = parseDice(match.group(0));
                if (dice == null) {
                    continue;
                }
                found = true;
                if (match.start() > position) {
                    result.add(copyRun(run, text.substring(position,
                            match.start()), null));
                }
                result.add(copyRun(run, match.group(0), dice));
                position = match.end();
            }
            if (!found) {
                result.add(run);
            } else if (position < text.length()) {
                result.add(copyRun(run, text.substring(position), null));
            }
        }
        return result;
    }

    private static Run copyRun(Run source, String text, Dice dice) {
        Run copy = new Run(text);
        copy.bold = source.bold;
        copy.italic = source.italic;
        copy.sup = source.sup;
        copy.creature = source.creature;
        copy.spell = source.spell;
        copy.item = source.item != null ? source.item : "";
        copy.bestiary = source.bestiary;
        copy.dice = dice;
        return copy;
    }
}
