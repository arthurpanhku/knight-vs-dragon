"""
Loads the static game data (items, spells, monsters, maps) once, and defines
the five elements and the status effects. Shared by engine.py and i18n.py.

Written with AI assistance (Claude); design by the author.
"""

import json
import os

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def _load(name):
    with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
        data = json.load(f)
    return {k: v for k, v in data.items() if not k.startswith("_")}


ITEMS = _load("items.json")
SPELLS = _load("spells.json")
_monsters = _load("monsters.json")
MONSTERS = _monsters["monsters"]
ENEMY_SKILLS = _monsters["skills"]
STAGES = {s["id"]: s for s in _load("maps.json")["stages"]}
LAST_STAGE = max(STAGES)

# The five elements. Hitting a weakness deals +50% damage and may inflict
# the element's status effect.
ELEMENTS = ("fire", "ice", "thunder", "venom", "holy")
ELEMENT_STATUS = {
    "fire": "burn",        # damage over time
    "ice": "freeze",       # loses turns
    "thunder": "stun",     # loses one turn
    "venom": "poison",     # long damage over time
    "holy": "confuse",     # dazzled: may hit itself
}
WEAK_MULT = 1.5
RESIST_MULT = 0.5

# turns: how long it lasts; boss_turns: shorter on bosses
# dot: share of max HP lost per turn (boss_dot for bosses / hero_dot for the knight)
STATUSES = {
    "burn":    {"turns": 3, "boss_turns": 3, "dot": 0.07, "boss_dot": 0.015, "hero_dot": 0.05},
    "poison":  {"turns": 5, "boss_turns": 4, "dot": 0.05, "boss_dot": 0.01, "hero_dot": 0.04},
    "freeze":  {"turns": 2, "boss_turns": 1, "skip": True},
    "stun":    {"turns": 1, "boss_turns": 1, "skip": True},
    "sleep":   {"turns": 3, "boss_turns": 1, "skip": True, "wake_on_hit": True},
    "confuse": {"turns": 3, "boss_turns": 2},
}

LORE_PAGES = ("diary_1", "diary_2", "diary_3", "diary_4", "diary_5")
FINAL_BOSS = "demon_dragon"
HIDDEN_BOSS = "elder_true"


def name_of(obj, lang):
    """Data entries carry `name` (Chinese) and `name_en`."""
    return obj.get("name_en", obj["name"]) if lang == "en" else obj["name"]


def desc_of(obj, lang):
    return obj.get("desc_en", obj.get("desc", "")) if lang == "en" else obj.get("desc", "")
