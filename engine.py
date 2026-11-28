"""
Game engine for 骑士vs魔龙 (Knight vs Dragon).

Everything that decides the outcome of the game lives here, on the server:
stats, leveling, movement, chests, shops, the inn, elemental turn-based
battles with status ailments, story dialogues and the five endings.
The browser only draws what public_state() returns.

The whole game state is one plain dict (JSON-serialisable), stored in SQLite
as text and copied into save slots unchanged. Messages are stored as
[key, params] pairs and translated by i18n.render() when they are shown.

Written with AI assistance (Claude); formulas, story and balance by the author.
"""

import random

import i18n
from gamedata import (ELEMENT_STATUS, ELEMENTS, ENEMY_SKILLS, FINAL_BOSS, HIDDEN_BOSS, ITEMS, LAST_STAGE,
                      LORE_PAGES, MONSTERS, RESIST_MULT, SPELLS, STAGES, STATUSES, WEAK_MULT, desc_of, name_of)

MAX_LEVEL = 100
HP_CAP = 9999
MP_CAP = 9999
SLOTS = ("weapon", "armor", "helmet", "shield", "accessory")
STATS = ("atk", "def", "spi", "spd", "luk")
BLOCKED = set("#T~HN")
SKIP_STATUSES = ("freeze", "stun", "sleep")
DOT_STATUSES = ("burn", "poison")


class GameError(Exception):
    """An action that isn't allowed right now. Carries a message key."""

    def __init__(self, key, **params):
        super().__init__(key)
        self.key = key
        self.params = params


def msg(key, **params):
    return [key, params]


# --------------------------------------------------------------------------
# Stats & leveling
# --------------------------------------------------------------------------

def base_stats(level):
    """Stats from level alone. HP/MP reach exactly 9999 at level 100."""
    n = level - 1
    return {
        "maxhp": min(HP_CAP, 100 + 101 * n),
        "maxmp": min(MP_CAP, 100 + 101 * n),
        "atk": 12 + 3 * n,
        "def": 8 + 2 * n,
        "spi": 10 + 3 * n,
        "spd": 10 + 2 * n,
        "luk": 5 + n,
    }


def exp_to_next(level):
    return 0 if level >= MAX_LEVEL else int(15 * level ** 1.65)


def derived_stats(state):
    """Final stats = level base + permanent seed bonus + equipment."""
    stats = base_stats(state["level"])
    for slot in SLOTS:
        item_id = state["equipment"].get(slot)
        if item_id:
            for k, v in ITEMS[item_id].get("stats", {}).items():
                stats[k] += v
    for k, v in state["bonus"].items():
        stats[k] += v
    stats["maxhp"] = max(1, min(HP_CAP, stats["maxhp"]))
    stats["maxmp"] = max(0, min(MP_CAP, stats["maxmp"]))
    for k in STATS:
        stats[k] = max(1, stats[k])          # no upper cap on the other stats
    return stats


def weapon_element(state):
    weapon = state["equipment"].get("weapon")
    return ITEMS[weapon].get("element") if weapon else None


def known_spells(level):
    return [sid for sid, s in SPELLS.items() if s["level"] <= level]


def clamp_vitals(state):
    st = derived_stats(state)
    state["hp"] = max(0, min(state["hp"], st["maxhp"]))
    state["mp"] = max(0, min(state["mp"], st["maxmp"]))


def gain_exp(state, amount, log):
    state["exp"] += amount
    while state["level"] < MAX_LEVEL and state["exp"] >= exp_to_next(state["level"]):
        state["exp"] -= exp_to_next(state["level"])
        before = derived_stats(state)
        old = set(known_spells(state["level"]))
        state["level"] += 1
        after = derived_stats(state)
        state["hp"] += after["maxhp"] - before["maxhp"]
        state["mp"] += after["maxmp"] - before["maxmp"]
        log.append(msg("levelup", name=state["name"], level=state["level"]))
        for sid in known_spells(state["level"]):
            if sid not in old:
                log.append(msg("learned", spell=sid))
    if state["level"] >= MAX_LEVEL:
        state["exp"] = 0
    clamp_vitals(state)


# --------------------------------------------------------------------------
# New game / map helpers
# --------------------------------------------------------------------------

def new_game(name):
    stage = STAGES[1]
    state = {
        "version": 2,
        "name": name,
        "level": 1, "exp": 0, "hp": 100, "mp": 100, "gold": 150,
        "stage": 1, "max_stage": 1,
        "x": stage["start"][0], "y": stage["start"][1], "facing": "down",
        "inventory": {"herb": 3, "mana_water": 1, "antidote": 1},
        "equipment": {"weapon": "wooden_sword", "armor": "cloth_armor", "helmet": None,
                      "shield": None, "accessory": None},
        "bonus": {},
        "bosses": [],
        "chests": [],
        "talks": {},
        "flags": {},
        "steps": 0,
        "battles_won": 0,
        "battle": None,
        "dialog": None,
        "endings": [],
        "pending_ending": None,
        "cleared": False,
        "message": [msg("story", story=1)],
    }
    clamp_vitals(state)
    return state


def tile_at(state, x, y, stage_id=None):
    stage = STAGES[stage_id or state["stage"]]
    if not (0 <= x < stage["width"] and 0 <= y < stage["height"]):
        return "#"
    t = stage["tiles"][y][x]
    if t == "C" and f"{stage['id']}:{x},{y}" in state["chests"]:
        return "."
    if t == "B" and stage["id"] in state["bosses"]:
        return ","
    if t == "N" and stage["id"] == 1 and state["flags"].get("elder_defeated"):
        return ","
    return t


def current_tiles(state):
    stage = STAGES[state["stage"]]
    return ["".join(tile_at(state, x, y) for x in range(stage["width"]))
            for y in range(stage["height"])]


def add_item(state, item_id, qty=1):
    state["inventory"][item_id] = state["inventory"].get(item_id, 0) + qty


def remove_item(state, item_id, qty=1):
    have = state["inventory"].get(item_id, 0)
    if have < qty:
        raise GameError("err_no_item")
    if have == qty:
        del state["inventory"][item_id]
    else:
        state["inventory"][item_id] = have - qty


def teleport(state, stage_id, pos):
    state["stage"] = stage_id
    state["max_stage"] = max(state["max_stage"], stage_id)
    state["x"], state["y"] = pos
    state["steps"] = 0


def pages_found(state):
    return sum(1 for p in LORE_PAGES if state["inventory"].get(p))


def _busy(state):
    if state["battle"]:
        raise GameError("err_battle_move")
    if state["dialog"]:
        raise GameError("err_dialog")


# --------------------------------------------------------------------------
# Movement & villagers
# --------------------------------------------------------------------------

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


def move(state, direction, rng=random):
    _busy(state)
    if direction not in DIRS:
        raise GameError("err_dir")
    state["facing"] = direction
    dx, dy = DIRS[direction]
    nx, ny = state["x"] + dx, state["y"] + dy
    tile = tile_at(state, nx, ny)
    stage = STAGES[state["stage"]]
    state["message"] = []

    if tile == "N":
        talk(state)
        return {"moved": False, "event": "talk" if not state["dialog"] else "dialog"}
    if tile in BLOCKED:
        return {"moved": False, "event": None}
    if tile == "B":
        if stage["boss"] == FINAL_BOSS:
            open_dialog(state, "dragon_offer")
            return {"moved": False, "event": "dialog"}
        start_battle(state, stage["boss"], boss=True)
        return {"moved": False, "event": "battle"}

    state["x"], state["y"] = nx, ny
    event = None
    if tile == ">":
        if state["stage"] < LAST_STAGE:
            nxt = STAGES[state["stage"] + 1]
            teleport(state, nxt["id"], nxt["start"])
            state["message"] = [msg("stage_enter", village=nxt["id"], story=nxt["id"])]
            event = "stage"
        else:
            state["message"] = [msg("citadel_gate")]
    elif tile == "<":
        prev = STAGES[state["stage"] - 1]
        teleport(state, prev["id"], [prev["exit"][0] - 1, prev["exit"][1]])
        state["message"] = [msg("stage_back", stage=prev["id"])]
        event = "stage"
    elif tile == "S":
        state["message"] = [msg("shop_welcome", village=stage["id"])]
        event = "shop"
    elif tile == "I":
        state["message"] = [msg("inn_offer", price=stage["inn_price"])]
        event = "inn"
    elif tile == "C":
        open_chest(state, nx, ny)
        event = "chest"
    elif tile == ".":
        state["steps"] += 1
        if state["steps"] > 3 and rng.random() < stage["encounter_rate"]:
            # only meet monsters up to one level above the knight, so a fresh
            # level-1 knight isn't flattened by a level-4 goblin
            pool = [m for m in stage["monsters"] if MONSTERS[m]["level"] <= state["level"] + 1]
            start_battle(state, rng.choice(pool or stage["monsters"][:1]))
            event = "battle"
    return {"moved": True, "event": event}


def talk(state):
    sid = state["stage"]
    npc = i18n.NPCS[sid]
    if sid == 1:
        flags = state["flags"]
        if flags.get("truth") and not flags.get("elder_defeated"):
            open_dialog(state, "elder_reveal")
            return
        if set(state["endings"]) & {"triumph", "cycle"}:
            line = i18n.ELDER_AFTER
        elif pages_found(state) >= 3:
            line = i18n.ELDER_SUSPICIOUS
        else:
            line = None
        if line:
            state["message"] = [msg("npc_says", npc=sid, line=list(line))]
            return
    count = state["talks"].get(str(sid), 0)
    state["talks"][str(sid)] = count + 1
    line = npc["lines"][count % len(npc["lines"])]
    state["message"] = [msg("npc_says", npc=sid, line=list(line))]


def open_chest(state, x, y):
    state["chests"].append(f"{state['stage']}:{x},{y}")
    content = STAGES[state["stage"]]["chests"][f"{x},{y}"]
    if content.startswith("gold:"):
        amount = int(content.split(":")[1])
        state["gold"] += amount
        state["message"] = [msg("chest_gold", amount=amount)]
    else:
        add_item(state, content)
        state["message"] = [msg("chest_item", item=content)]
        if content in LORE_PAGES:
            state["message"].append(msg("chest_page"))


# --------------------------------------------------------------------------
# Story dialogues & endings
# --------------------------------------------------------------------------

def dialog_options(state, dialog_id):
    if dialog_id == "dragon_offer":
        opts = ["fight", "accept"]
        if pages_found(state) == len(LORE_PAGES):
            opts.append("listen")       # the hidden route
        return opts
    return list(i18n.DIALOG_TEXT[dialog_id]["options"])


def open_dialog(state, dialog_id):
    state["dialog"] = {"id": dialog_id}


def reach_ending(state, ending):
    state["pending_ending"] = ending
    if ending not in state["endings"]:
        state["endings"].append(ending)
    state["cleared"] = True


def choose(state, option):
    dialog = state["dialog"]
    if not dialog:
        raise GameError("err_no_dialog")
    did = dialog["id"]
    if option not in dialog_options(state, did):
        raise GameError("err_bad_option")
    state["dialog"] = None
    state["message"] = []

    if did == "dragon_offer":
        if option == "fight":
            start_battle(state, FINAL_BOSS, boss=True)
        elif option == "accept":
            state["bosses"].append(LAST_STAGE)
            reach_ending(state, "dark")
        else:
            open_dialog(state, "dragon_truth")
    elif did == "dragon_defeated":
        state["bosses"].append(LAST_STAGE)
        if option == "spare":
            state["message"] = [msg("spare")]
            reach_ending(state, "truce")
        elif state["equipment"].get("weapon") == "hero_sword":
            reach_ending(state, "cycle")      # the Elder's sword claims you
        else:
            reach_ending(state, "triumph")
    elif did == "dragon_truth":
        state["flags"]["truth"] = True
        state["bosses"].append(LAST_STAGE)
        if not state["inventory"].get("dragon_heart") and state["equipment"].get("accessory") != "dragon_heart":
            add_item(state, "dragon_heart")
        state["message"] = [msg("dragon_ally")]
    elif did == "elder_reveal":
        start_battle(state, HIDDEN_BOSS, boss=True)


# --------------------------------------------------------------------------
# Village services
# --------------------------------------------------------------------------

def _require_tile(state, wanted, err):
    if state["battle"] or state["dialog"] or tile_at(state, state["x"], state["y"]) != wanted:
        raise GameError(err)


def buy(state, item_id, qty=1):
    _require_tile(state, "S", "err_no_shop")
    if item_id not in STAGES[state["stage"]]["shop"]:
        raise GameError("err_not_sold")
    qty = max(1, min(99, int(qty)))
    cost = ITEMS[item_id]["price"] * qty
    if state["gold"] < cost:
        raise GameError("err_gold")
    state["gold"] -= cost
    add_item(state, item_id, qty)
    state["message"] = [msg("bought", item=item_id, qty=qty)]


def sell_price(item_id):
    price = ITEMS[item_id]["price"]
    return max(1, price // 2) if price else 50


def sell(state, item_id, qty=1):
    _require_tile(state, "S", "err_no_shop")
    if item_id not in ITEMS or ITEMS[item_id]["type"] == "key":
        raise GameError("err_cannot_sell")
    qty = max(1, int(qty))
    remove_item(state, item_id, qty)
    state["gold"] += sell_price(item_id) * qty
    state["message"] = [msg("sold", item=item_id, qty=qty, gold=sell_price(item_id) * qty)]


def rest_at_inn(state):
    _require_tile(state, "I", "err_no_inn")
    price = STAGES[state["stage"]]["inn_price"]
    if state["gold"] < price:
        raise GameError("err_inn_gold")
    state["gold"] -= price
    st = derived_stats(state)
    state["hp"], state["mp"] = st["maxhp"], st["maxmp"]
    state["message"] = [msg("inn_rest")]


# --------------------------------------------------------------------------
# Equipment & items outside battle
# --------------------------------------------------------------------------

def equip(state, item_id):
    if state["battle"]:
        raise GameError("err_equip_battle")
    item = ITEMS.get(item_id)
    if not item or item["type"] not in SLOTS:
        raise GameError("err_cannot_equip")
    remove_item(state, item_id)
    old = state["equipment"].get(item["type"])
    if old:
        add_item(state, old)
    state["equipment"][item["type"]] = item_id
    clamp_vitals(state)
    state["message"] = [msg("equipped", item=item_id)]


def unequip(state, slot):
    if state["battle"]:
        raise GameError("err_equip_battle")
    if slot not in SLOTS or not state["equipment"].get(slot):
        raise GameError("err_no_slot")
    add_item(state, state["equipment"][slot])
    state["equipment"][slot] = None
    clamp_vitals(state)
    state["message"] = [msg("unequipped", slot=slot)]


def _restore(state, effect, log):
    st = derived_stats(state)
    if "heal_hp" in effect:
        before = state["hp"]
        state["hp"] = min(st["maxhp"], state["hp"] + effect["heal_hp"])
        log.append(msg("hp_restored", n=state["hp"] - before))
    if "heal_mp" in effect:
        before = state["mp"]
        state["mp"] = min(st["maxmp"], state["mp"] + effect["heal_mp"])
        log.append(msg("mp_restored", n=state["mp"] - before))


def use_item_field(state, item_id):
    if state["battle"]:
        raise GameError("err_use_battle")
    item = ITEMS.get(item_id)
    if not item or not item.get("field") or state["inventory"].get(item_id, 0) < 1:
        raise GameError("err_cannot_use")
    effect = item["effect"]
    if effect.get("read"):                       # diary pages are read, not consumed
        state["message"] = [msg("item_desc", text_item=item_id)]
        return
    remove_item(state, item_id)
    log = [msg("used_item", item=item_id)]
    if "bonus" in effect:
        for k, v in effect["bonus"].items():
            state["bonus"][k] = state["bonus"].get(k, 0) + v
        log.append(msg("item_desc", text_item=item_id))
    if effect.get("return"):
        stage = STAGES[state["stage"]]
        teleport(state, stage["id"], stage["start"])
        log.append(msg("returned", village=stage["id"]))
    _restore(state, effect, log)
    clamp_vitals(state)
    state["message"] = log


def heal_amount(spell, stats):
    return int(spell["power"] + stats["spi"] * spell["scale"])


def cast_field(state, spell_id):
    if state["battle"]:
        raise GameError("err_use_battle")
    spell = SPELLS.get(spell_id)
    if not spell or spell_id not in known_spells(state["level"]) or not spell.get("field"):
        raise GameError("err_cannot_use")
    if state["mp"] < spell["mp"]:
        raise GameError("err_mp")
    st = derived_stats(state)
    state["mp"] -= spell["mp"]
    before = state["hp"]
    state["hp"] = min(st["maxhp"], state["hp"] + heal_amount(spell, st))
    state["message"] = [msg("cast_field_heal", spell=spell_id, n=state["hp"] - before)]


# --------------------------------------------------------------------------
# Monsters
# --------------------------------------------------------------------------

def monster_stats(monster_id):
    """
    Monster stats are derived from its level by estimating how strong a
    knight of the same level (with stage-appropriate gear) would be, then
    applying the monster's multipliers. 41 monsters stay balanced without
    hand-tuning every number (see tools/balance_sim.py).
    """
    m = MONSTERS[monster_id]
    lv = m["level"]
    hp_mul, atk_mul, def_mul, spi_mul, spd_mul = m["mult"]
    hero = base_stats(lv)
    hero_atk = hero["atk"] + 2.8 * lv
    hero_def = hero["def"] + 2.6 * lv
    hero_spi = hero["spi"] + 1.0 * lv
    boss = m.get("boss", False)
    return {
        "maxhp": int(2.1 * hero_atk * hp_mul),
        "atk": int((hero["maxhp"] / 11 + 0.5 * hero_def) * atk_mul),
        "def": int(0.5 * hero_atk * def_mul),
        "spi": int((hero["maxhp"] / 11 + 0.35 * hero_spi) * spi_mul),
        "spd": int((10 + 2 * (lv - 1)) * spd_mul),
        "exp": int((6 * lv ** 1.7 + 4) * (6 if boss else 1)),
        "gold": int((10 + lv ** 1.9) * (5 if boss else 1)),
    }


# --------------------------------------------------------------------------
# Battle
# --------------------------------------------------------------------------

def start_battle(state, monster_id, boss=False):
    m = MONSTERS[monster_id]
    st = monster_stats(monster_id)
    if m.get("hidden"):
        intro = "appear_hidden"
    elif m.get("final"):
        intro = "appear_final"
    elif boss:
        intro = "appear_boss"
    else:
        intro = "appear"
    state["battle"] = {
        "monster": monster_id, "boss": boss,
        "hp": st["maxhp"], "maxhp": st["maxhp"],
        "buffs": {},              # knight buffs: stat -> [mult, turns]
        "enemy_rage": 1.0,
        "enemy_status": {},       # status -> turns left
        "hero_status": {},
        "enchant": None,          # element from a blade oil
        "defending": False,
        "over": None,             # None | "win" | "lose" | "fled"
        "turn": 0,
        "log": [msg(intro, monster=monster_id)],
    }
    state["steps"] = 0
    state["message"] = []


def _rand(rng, lo=0.88, hi=1.12):
    return rng.uniform(lo, hi)


def _hero_stat(state, battle, stat):
    value = derived_stats(state)[stat]
    buff = battle["buffs"].get(stat)
    return value * buff[0] if buff else value


def attack_element(state, battle=None):
    if battle and battle.get("enchant"):
        return battle["enchant"]
    return weapon_element(state)


def _inflict_enemy(state, battle, status, log, chance, rng):
    m = MONSTERS[battle["monster"]]
    boss = battle["boss"]
    if boss:
        chance *= 0.5
    if rng.random() >= chance:
        return False
    info = STATUSES[status]
    battle["enemy_status"][status] = info["boss_turns"] if boss else info["turns"]
    log.append(msg("status_enemy", monster=battle["monster"], status=status))
    return True


def _inflict_hero(state, battle, status, log, chance, rng):
    luk = derived_stats(state)["luk"]
    chance *= 1 - min(0.5, luk / 400)
    if rng.random() >= chance:
        return
    battle["hero_status"][status] = STATUSES[status]["turns"]
    log.append(msg("status_hero", name=state["name"], status=status))


def _damage_enemy(state, battle, dmg, element, log, rng, physical):
    """Apply element multiplier, wake-up, ailments; returns final damage."""
    m = MONSTERS[battle["monster"]]
    weak = False
    if element and element in ELEMENTS:
        log.append(msg("elemental_hit", element=element))
        if element in m.get("weak", []):
            dmg *= WEAK_MULT
            weak = True
            log.append(msg("weak_hit"))
        elif element in m.get("resist", []):
            dmg *= RESIST_MULT
            log.append(msg("resist_hit"))
    dmg = max(1, int(dmg))
    battle["hp"] -= dmg
    log.append(msg("dmg_to_enemy", monster=battle["monster"], dmg=dmg))
    if physical and "sleep" in battle["enemy_status"]:
        del battle["enemy_status"]["sleep"]
        log.append(msg("wake_enemy", monster=battle["monster"]))
    if weak and battle["hp"] > 0:
        luk = derived_stats(state)["luk"]
        _inflict_enemy(state, battle, ELEMENT_STATUS[element], log, min(0.7, 0.35 + luk / 600), rng)
    return dmg


def _physical(state, battle, mult, element, rng, log):
    mst = monster_stats(battle["monster"])
    atk = _hero_stat(state, battle, "atk") * mult
    dmg = max(atk * 0.1, atk - mst["def"] * 0.5) * _rand(rng)
    if rng.random() < min(0.35, 0.03 + derived_stats(state)["luk"] / 400):
        dmg *= 1.8
        log.append(msg("crit"))
    _damage_enemy(state, battle, dmg, element, log, rng, physical=True)


def _hero_spell(state, battle, spell_id, rng, log):
    spell = SPELLS[spell_id]
    state["mp"] -= spell["mp"]
    st = derived_stats(state)
    m = MONSTERS[battle["monster"]]
    kind = spell["kind"]
    if kind == "skill":
        element = spell["element"]
        if element == "weakness":
            element = (m.get("weak") or ["none"])[0]
        log.append(msg("sword_art", name=state["name"], spell=spell_id))
        _physical(state, battle, spell["mult"], element, rng, log)
        return
    log.append(msg("cast", name=state["name"], spell=spell_id))
    if kind == "magic":
        mst = monster_stats(battle["monster"])
        raw = spell["power"] + st["spi"] * spell["scale"] - mst["spi"] * 0.3
        dmg = max(raw, spell["power"] * 0.3) * _rand(rng)
        _damage_enemy(state, battle, dmg, spell["element"], log, rng, physical=False)
    elif kind == "heal":
        before = state["hp"]
        state["hp"] = min(st["maxhp"], state["hp"] + heal_amount(spell, st))
        log.append(msg("hp_restored", n=state["hp"] - before))
    elif kind == "buff":
        battle["buffs"][spell["stat"]] = [spell["mult"], spell["turns"]]
        log.append(msg("buff_up", stat=spell["stat"]))
    elif kind == "cure":
        log.append(msg("cured" if battle["hero_status"] else "nothing_to_cure"))
        battle["hero_status"] = {}
    elif kind == "status":
        chance = spell["chance"] * (0.8 if battle["boss"] else 1)
        if not _inflict_enemy(state, battle, spell["status"], log, chance, rng):
            log.append(msg("status_miss"))


def _hero_item(state, battle, item_id, rng, log):
    item = ITEMS[item_id]
    effect = item["effect"]
    remove_item(state, item_id)
    log.append(msg("battle_item", name=state["name"], item=item_id))
    if effect.get("escape"):
        log.append(msg("smoke"))
        battle["over"] = "fled"
        return
    if "enchant" in effect:
        battle["enchant"] = effect["enchant"]
        log.append(msg("enchant", element=effect["enchant"]))
    if "damage" in effect:
        _damage_enemy(state, battle, effect["damage"] * _rand(rng), effect["element"], log, rng, physical=False)
    if "status" in effect:
        if not _inflict_enemy(state, battle, effect["status"], log, effect["chance"], rng):
            log.append(msg("status_miss"))
    if "cure" in effect:
        cure = effect["cure"]
        before = dict(battle["hero_status"])
        if cure == "all":
            battle["hero_status"] = {}
        else:
            for s in cure:
                battle["hero_status"].pop(s, None)
        if before != battle["hero_status"]:
            log.append(msg("cured"))
    _restore(state, effect, log)


def _start_of_turn(battle, who, log, name_params):
    """Skip-type ailments are counted down on the afflicted side's own turn.
    Returns the status that stops it from acting, if any."""
    statuses = battle["enemy_status"] if who == "enemy" else battle["hero_status"]
    for s in SKIP_STATUSES:
        if s in statuses:
            statuses[s] -= 1
            log.append(msg(f"skip_{who}", status=s, **name_params))
            if statuses[s] <= 0:
                del statuses[s]
            return s
    return None


def _confused(battle, who, rng):
    statuses = battle["enemy_status"] if who == "enemy" else battle["hero_status"]
    if "confuse" not in statuses:
        return False
    statuses["confuse"] -= 1
    if statuses["confuse"] <= 0:
        del statuses["confuse"]
    return rng.random() < 0.5


def _enemy_turn(state, battle, rng, log):
    mid = battle["monster"]
    m = MONSTERS[mid]
    mst = monster_stats(mid)
    if _start_of_turn(battle, "enemy", log, {"monster": mid}):
        return
    if _confused(battle, "enemy", rng):
        dmg = max(1, int(max(mst["atk"] * 0.1, mst["atk"] - mst["def"] * 0.5) * 0.6 * _rand(rng)))
        battle["hp"] -= dmg
        log.append(msg("confused_enemy", monster=mid, dmg=dmg))
        return
    st = derived_stats(state)
    defense = _hero_stat(state, battle, "def")
    guard = 0.5 if battle["defending"] else 1.0
    skills = m.get("skills", [])
    if skills and rng.random() < m.get("skill_rate", 0.3):
        sid = rng.choice(skills)
        skill = ENEMY_SKILLS[sid]
        kind = skill["kind"]
        log.append(msg("enemy_skill", monster=mid, skill=sid))
        if kind == "heal":
            amount = int(mst["maxhp"] * skill["mult"])
            battle["hp"] = min(battle["maxhp"], battle["hp"] + amount)
            log.append(msg("enemy_heal", monster=mid, n=amount))
            return
        if kind == "buff":
            battle["enemy_rage"] = min(2.0, battle["enemy_rage"] * skill["mult"])
            log.append(msg("enemy_buff", monster=mid))
            return
        if kind == "magic":
            dmg = max(mst["spi"] * 0.15, mst["spi"] * skill["mult"] - st["spi"] * 0.35)
        else:
            atk = mst["atk"] * battle["enemy_rage"] * skill["mult"]
            dmg = max(mst["atk"] * 0.1, atk - defense * 0.5)
        dmg = max(1, int(dmg * guard * _rand(rng)))
        state["hp"] -= dmg
        log.append(msg("hero_hurt", name=state["name"], dmg=dmg))
        if kind == "drain":
            battle["hp"] = min(battle["maxhp"], battle["hp"] + dmg)
            log.append(msg("drain", monster=mid))
        if kind != "magic" and "sleep" in battle["hero_status"]:
            del battle["hero_status"]["sleep"]
            log.append(msg("wake_hero", name=state["name"]))
        if "status" in skill and state["hp"] > 0:
            _inflict_hero(state, battle, skill["status"][0], log, skill["status"][1], rng)
        return
    dodge = min(0.2, max(0.0, 0.02 + (st["spd"] - mst["spd"]) / 300 + st["luk"] / 1500))
    if "sleep" not in battle["hero_status"] and rng.random() < dodge:
        log.append(msg("dodge", monster=mid, name=state["name"]))
        return
    atk = mst["atk"] * battle["enemy_rage"]
    dmg = max(1, int(max(atk * 0.1, atk - defense * 0.5) * guard * _rand(rng)))
    state["hp"] -= dmg
    log.append(msg("enemy_attack", monster=mid, name=state["name"], dmg=dmg))
    if "sleep" in battle["hero_status"]:
        del battle["hero_status"]["sleep"]
        log.append(msg("wake_hero", name=state["name"]))


def _end_of_round(state, battle, log):
    """Damage-over-time ailments tick once per round, on both sides."""
    st = derived_stats(state)
    for s in DOT_STATUSES:
        info = STATUSES[s]
        if s in battle["enemy_status"] and battle["hp"] > 0:
            share = info["boss_dot"] if battle["boss"] else info["dot"]
            dmg = max(1, int(battle["maxhp"] * share))
            battle["hp"] -= dmg
            log.append(msg("dot_enemy", monster=battle["monster"], status=s, dmg=dmg))
            battle["enemy_status"][s] -= 1
            if battle["enemy_status"][s] <= 0:
                del battle["enemy_status"][s]
                log.append(msg("status_end_enemy", monster=battle["monster"], status=s))
        if s in battle["hero_status"] and state["hp"] > 0:
            dmg = max(1, int(st["maxhp"] * info["hero_dot"]))
            state["hp"] -= dmg
            log.append(msg("dot_hero", name=state["name"], status=s, dmg=dmg))
            battle["hero_status"][s] -= 1
            if battle["hero_status"][s] <= 0:
                del battle["hero_status"][s]
                log.append(msg("status_end_hero", name=state["name"], status=s))
    for stat in list(battle["buffs"]):
        battle["buffs"][stat][1] -= 1
        if battle["buffs"][stat][1] <= 0:
            del battle["buffs"][stat]
            log.append(msg("buff_end"))


def _victory(state, battle, log, rng):
    mid = battle["monster"]
    m = MONSTERS[mid]
    mst = monster_stats(mid)
    battle["over"] = "win"
    battle["hp"] = 0
    state["battles_won"] += 1
    log.append(msg("victory", monster=mid, exp=mst["exp"], gold=mst["gold"]))
    state["gold"] += mst["gold"]
    for item_id, chance in m.get("drops", []):
        if rng.random() < chance:
            add_item(state, item_id)
            log.append(msg("drop", monster=mid, item=item_id))
    gain_exp(state, mst["exp"], log)
    if battle["boss"] and not (m.get("final") or m.get("hidden")) and state["stage"] not in state["bosses"]:
        state["bosses"].append(state["stage"])
        log.append(msg("boss_cleared"))


def _defeat(state, battle, log):
    battle["over"] = "lose"
    state["hp"] = 0
    lost = state["gold"] // 2
    log.append(msg("defeat", name=state["name"]))
    log.append(msg("lost_gold", gold=lost))
    state["gold"] -= lost


def _validate(state, battle, action, target):
    """Check the choice before anything happens, so a bad click can't cost a turn."""
    if action == "magic":
        spell = SPELLS.get(target)
        if not spell or target not in known_spells(state["level"]):
            raise GameError("err_spell_unknown")
        if state["mp"] < spell["mp"]:
            raise GameError("err_mp")
    elif action == "item":
        item = ITEMS.get(target)
        if not item or not item.get("battle") or state["inventory"].get(target, 0) < 1:
            raise GameError("err_item_battle")
        if item["effect"].get("escape") and battle["boss"]:
            raise GameError("err_flee_boss")
    elif action == "flee" and battle["boss"]:
        raise GameError("err_flee_boss")
    elif action not in ("attack", "defend", "flee", "magic", "item"):
        raise GameError("err_unknown_action")


def battle_action(state, action, target=None, rng=random):
    battle = state["battle"]
    if not battle or battle["over"]:
        raise GameError("err_no_battle")
    _validate(state, battle, action, target)
    log = []
    battle["defending"] = False
    mst = monster_stats(battle["monster"])
    st = derived_stats(state)
    hero_first = st["spd"] * _rand(rng, 0.8, 1.2) >= mst["spd"] * _rand(rng, 0.8, 1.2)

    def hero_act():
        if _start_of_turn(battle, "hero", log, {"name": state["name"]}):
            return
        if _confused(battle, "hero", rng):
            atk = _hero_stat(state, battle, "atk")
            dmg = max(1, int(max(atk * 0.1, atk - st["def"] * 0.5) * 0.5 * _rand(rng)))
            state["hp"] -= dmg
            log.append(msg("confused_hero", name=state["name"], dmg=dmg))
            return
        if action == "attack":
            log.append(msg("hero_attack", name=state["name"]))
            _physical(state, battle, 1.0, attack_element(state, battle), rng, log)
        elif action == "magic":
            _hero_spell(state, battle, target, rng, log)
        elif action == "item":
            _hero_item(state, battle, target, rng, log)
        elif action == "defend":
            battle["defending"] = True
            log.append(msg("defend", name=state["name"]))
        elif action == "flee":
            chance = 0.5 + (st["spd"] - mst["spd"]) / 100 + st["luk"] / 300
            if rng.random() < min(0.95, max(0.2, chance)):
                log.append(msg("flee_ok", name=state["name"]))
                battle["over"] = "fled"
            else:
                log.append(msg("flee_fail"))

    def enemy_down():
        if not battle["over"] and battle["hp"] <= 0:
            _victory(state, battle, log, rng)
        return battle["over"]

    if hero_first or action == "defend":     # defending always comes first
        hero_act()
        if not enemy_down() and state["hp"] > 0:
            _enemy_turn(state, battle, rng, log)
            enemy_down()
    else:
        _enemy_turn(state, battle, rng, log)
        if not enemy_down() and state["hp"] > 0:
            hero_act()
            enemy_down()

    if not battle["over"] and state["hp"] > 0:
        _end_of_round(state, battle, log)
        enemy_down()
    if not battle["over"] and state["hp"] <= 0:
        _defeat(state, battle, log)

    battle["turn"] += 1
    battle["log"] = log
    clamp_vitals(state)
    return log


def end_battle(state):
    """Called when the player closes the battle result screen."""
    battle = state["battle"]
    if not battle or not battle["over"]:
        raise GameError("err_battle_not_over")
    mid, result = battle["monster"], battle["over"]
    state["battle"] = None
    state["message"] = []
    if result == "lose":
        stage = STAGES[state["stage"]]
        teleport(state, stage["id"], stage["start"])
        st = derived_stats(state)
        state["hp"], state["mp"] = st["maxhp"], st["maxmp"]
        state["message"] = [msg("revived")]
    elif result == "win" and mid == FINAL_BOSS:
        open_dialog(state, "dragon_defeated")
    elif result == "win" and mid == HIDDEN_BOSS:
        state["flags"]["elder_defeated"] = True
        reach_ending(state, "true")


# --------------------------------------------------------------------------
# What the browser gets to see (in the player's language)
# --------------------------------------------------------------------------

def item_view(item_id, lang, qty=None):
    item = ITEMS[item_id]
    view = {"id": item_id, "name": name_of(item, lang), "type": item["type"], "desc": desc_of(item, lang),
            "price": item["price"], "sell": sell_price(item_id), "stats": item.get("stats", {}),
            "element": item.get("element") or item.get("effect", {}).get("element")
            or item.get("effect", {}).get("enchant"),
            "battle": item.get("battle", False), "field": item.get("field", False),
            "read": bool(item.get("effect", {}).get("read"))}
    if qty is not None:
        view["qty"] = qty
    return view


def spell_view(spell_id, lang):
    s = SPELLS[spell_id]
    return {"id": spell_id, "name": name_of(s, lang), "desc": desc_of(s, lang), "mp": s["mp"],
            "level": s["level"], "kind": s["kind"], "element": s.get("element"), "field": s.get("field", False)}


def dialog_view(state, lang):
    dialog = state["dialog"]
    if not dialog:
        return None
    text = i18n.DIALOG_TEXT[dialog["id"]]
    return {
        "id": dialog["id"],
        "speaker": i18n.pick(text["speaker"], lang),
        "pages": [i18n.pick(p, lang) for p in text["pages"]],
        "options": [{"id": o, "label": i18n.pick(text["options"][o], lang)} for o in dialog_options(state, dialog["id"])],
    }


def ending_view(ending, lang):
    e = i18n.ENDINGS[ending]
    return {"id": ending, "no": e["no"], "hidden": e["hidden"],
            "title": i18n.pick(e["title"], lang), "text": i18n.pick(e["text"], lang)}


def public_state(state, lang="zh"):
    stage = STAGES[state["stage"]]
    battle = None
    if state["battle"]:
        b = state["battle"]
        m = MONSTERS[b["monster"]]
        battle = {
            "monster": b["monster"], "name": name_of(m, lang), "boss": b["boss"], "level": m["level"],
            "hp": max(0, b["hp"]), "maxhp": b["maxhp"], "over": b["over"],
            "log": [i18n.render(e, lang) for e in b["log"]],
            "buffs": {k: v[1] for k, v in b["buffs"].items()},
            "weak": m.get("weak", []), "resist": m.get("resist", []),
            "enemy_status": b["enemy_status"], "hero_status": b["hero_status"],
            "enchant": b["enchant"],
        }
    tile = tile_at(state, state["x"], state["y"])
    return {
        "name": state["name"], "level": state["level"], "exp": state["exp"],
        "exp_next": exp_to_next(state["level"]), "hp": state["hp"], "mp": state["mp"],
        "gold": state["gold"], "stats": derived_stats(state), "bonus": state["bonus"],
        "attack_element": attack_element(state, state["battle"]),
        "x": state["x"], "y": state["y"], "facing": state["facing"],
        "stage": {"id": stage["id"], "name": i18n.stage_name(stage["id"], lang),
                  "village": i18n.village_name(stage["id"], lang), "theme": stage["theme"],
                  "inn_price": stage["inn_price"], "boss": stage["boss"],
                  "width": stage["width"], "height": stage["height"]},
        "tiles": current_tiles(state),
        "here": tile,
        "shop": [item_view(i, lang) for i in stage["shop"]] if tile == "S" else None,
        "inventory": [item_view(i, lang, q) for i, q in sorted(
            state["inventory"].items(), key=lambda kv: (ITEMS[kv[0]]["type"], ITEMS[kv[0]]["price"]))],
        "equipment": {slot: (item_view(i, lang) if i else None) for slot, i in state["equipment"].items()},
        "spells": [spell_view(s, lang) for s in known_spells(state["level"])],
        "battle": battle,
        "dialog": dialog_view(state, lang),
        "pages": pages_found(state),
        "endings": state["endings"],
        "cleared": state["cleared"],
        "message": i18n.render_all(state.get("message"), lang),
    }


def save_summary(state):
    return {"name": state["name"], "level": state["level"], "stage": state["stage"]}
