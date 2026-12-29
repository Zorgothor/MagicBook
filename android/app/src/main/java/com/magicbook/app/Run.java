package com.magicbook.app;

public class Run {
        public boolean bold;
        boolean br;
        public String creature;
        public String spell;
        public String item;
        public String bestiary;
        public Dice dice;
        public boolean italic;
        public boolean sup;
        public String text;

        public Run() {
            this.text = "";
            this.creature = "";
            this.spell = "";
            this.item = "";
            this.bestiary = "";
        }

        public Run(String text) {
            this.text = "";
            this.creature = "";
            this.spell = "";
            this.item = "";
            this.bestiary = "";
            this.text = text != null ? text : "";
        }

        boolean sameFlags(Run other) {
            return this.bold == other.bold && this.italic == other.italic
                    && this.sup == other.sup
                    && this.creature.equals(other.creature)
                    && this.spell.equals(other.spell)
                    && this.item.equals(other.item)
                    && this.bestiary.equals(other.bestiary);
        }
    }
