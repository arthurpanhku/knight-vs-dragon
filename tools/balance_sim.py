"""
Balance simulator: a simple bot plays through all eight stages using the real
engine (grind -> buy best gear -> challenge boss) and prints the level, number
of fights and boss attempts per stage. Used while tuning the formulas.

Run:  python tools/balance_sim.py [seed]
Written with AI assistance (Claude).
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import engine as E  # noqa: E402
from gamedata import WEAK_MULT, RESIST_MULT, HIDDEN_BOSS  # noqa: E402
E.WEAK_MULT, E.RESIST_MULT, E.HIDDEN_BOSS = WEAK_MULT, RESIST_MULT, HIDDEN_BOSS


def expected(state, battle, element, base):
    m = E.MONSTERS[battle["monster"]]
    if element in m.get("weak", []):
        return base * E.WEAK_MULT
    if element in m.get("resist", []):
        return base * E.RESIST_MULT
    return base


def best_spell(state, battle):
    m = E.MONSTERS[battle["monster"]]
    mst = E.monster_stats(battle["monster"])
    st = E.derived_stats(state)
    best, best_val = None, 0
    for sid in E.known_spells(state["level"]):
        sp = E.SPELLS[sid]
        if sp["mp"] > state["mp"]:
            continue
        if sp["kind"] == "magic":
            base = sp["power"] + st["spi"] * sp["scale"] - mst["spi"] * 0.3
            val = expected(state, battle, sp["element"], base)
        elif sp["kind"] == "skill":
            el = sp["element"] if sp["element"] != "weakness" else (m.get("weak") or ["none"])[0]
            val = expected(state, battle, el, st["atk"] * sp["mult"] - mst["def"] * 0.5)
        else:
            continue
        if val > best_val:
            best, best_val = sid, val
    return best, best_val


def best_heal(state):
    heals = [s for s in E.known_spells(state["level"])
             if E.SPELLS[s]["kind"] == "heal" and E.SPELLS[s]["mp"] <= state["mp"]]
    return max(heals, key=lambda s: E.SPELLS[s]["power"]) if heals else None


def fight(state, monster, boss, rng):
    E.start_battle(state, monster, boss=boss)
    b = state["battle"]
    while not b["over"]:
        st = E.derived_stats(state)
        mst = E.monster_stats(monster)
        heal = best_heal(state)
        if b["hero_status"].get("poison") or b["hero_status"].get("burn"):
            if state["inventory"].get("antidote"):
                E.battle_action(state, "item", "antidote", rng)
                continue
        if state["hp"] < st["maxhp"] * 0.4 and heal:
            E.battle_action(state, "magic", heal, rng)
            continue
        if state["hp"] < st["maxhp"] * 0.4:
            for it in ("holy_potion", "potion", "medicinal_herb", "herb"):
                if state["inventory"].get(it):
                    E.battle_action(state, "item", it, rng)
                    break
            else:
                E.battle_action(state, "attack", None, rng)
            continue
        if boss and "rage" in E.known_spells(state["level"]) and "atk" not in b["buffs"] \
                and state["mp"] > 40:
            E.battle_action(state, "magic", "rage", rng)
            continue
        sid, val = best_spell(state, b)
        phys = expected(state, b, E.attack_element(state, b), max(st["atk"] * 0.1, st["atk"] - mst["def"] * 0.5))
        keep_mp = 0.3 if not boss else 0.15
        if sid and val > phys * 1.2 and state["mp"] > st["maxmp"] * keep_mp:
            E.battle_action(state, "magic", sid, rng)
        else:
            E.battle_action(state, "attack", None, rng)
    result = b["over"]
    E.end_battle(state)
    if state["dialog"]:                       # the Dragon asks for the final blow
        E.choose(state, "strike")
    return result


def shop(state):
    stage = E.STAGES[state["stage"]]
    for slot in E.SLOTS:
        cur = state["equipment"].get(slot)
        def score(i):
            s = E.ITEMS[i].get("stats", {})
            elem = 8 if E.ITEMS[i].get("element") else 0
            return s.get("atk", 0) + s.get("def", 0) + 0.3 * s.get("spi", 0) + 0.2 * s.get("luk", 0) + elem
        options = [i for i in stage["shop"] if E.ITEMS[i]["type"] == slot]
        options += [i for i in state["inventory"] if E.ITEMS[i]["type"] == slot]
        options.sort(key=score, reverse=True)
        for i in options:
            if cur and score(i) <= score(cur):
                break
            if i in state["inventory"]:
                E.equip(state, i)
                break
            if E.ITEMS[i]["price"] <= state["gold"]:
                state["gold"] -= E.ITEMS[i]["price"]
                E.add_item(state, i)
                E.equip(state, i)
                break
    # potions
    if "antidote" in stage["shop"]:
        while state["inventory"].get("antidote", 0) < 3 and state["gold"] > 100:
            state["gold"] -= E.ITEMS["antidote"]["price"]
            E.add_item(state, "antidote")
    for it in ("holy_potion", "potion", "medicinal_herb", "herb"):
        if it in stage["shop"]:
            while state["inventory"].get(it, 0) < 5 and state["gold"] > E.ITEMS[it]["price"] * 4:
                state["gold"] -= E.ITEMS[it]["price"]
                E.add_item(state, it)
            break


def rest(state):
    st = E.derived_stats(state)
    state["hp"], state["mp"] = st["maxhp"], st["maxmp"]


def main(seed=1, hidden=False):
    rng = random.Random(seed)
    s = E.new_game("Bot")
    for sid in range(1, 9):
        stage = E.STAGES[sid]
        E.teleport(s, sid, stage["start"])
        for item in stage["chests"].values():
            if item.startswith("gold:"):
                s["gold"] += int(item[5:])
            else:
                E.add_item(s, item)
                if E.ITEMS[item]["type"] == "seed":
                    s["inventory"].pop(item)
                    for k, v in E.ITEMS[item]["effect"]["bonus"].items():
                        s["bonus"][k] = s["bonus"].get(k, 0) + v
        fights = attempts = deaths = 0
        rest(s)
        shop(s)
        while True:
            # grind until a round of 8 fights, then try the boss
            for _ in range(8):
                r = fight(s, rng.choice(stage["monsters"]), False, rng)
                fights += 1
                deaths += r == "lose"
                st = E.derived_stats(s)
                if s["hp"] < st["maxhp"] * 0.5 or s["mp"] < st["maxmp"] * 0.3:
                    rest(s)
                shop(s)
            rest(s)
            attempts += 1
            if fight(s, stage["boss"], True, rng) == "win":
                break
            rest(s)
        gear = {k: (E.ITEMS[v]["name"] if v else "-") for k, v in s["equipment"].items()}
        print(f"Stage {sid} {stage['name']:6} cleared at Lv{s['level']:3}  fights={fights:3} "
              f"boss_tries={attempts} deaths={deaths} gold={s['gold']} gear={list(gear.values())}")


    print("endings:", s["endings"])
    # the hidden boss, fought at the level the bot finished on
    stage = E.STAGES[1]
    E.teleport(s, 1, stage["start"])
    s["flags"]["truth"] = True
    E.equip(s, "dragon_heart") if s["inventory"].get("dragon_heart") else E.add_item(s, "dragon_heart")
    if s["inventory"].get("dragon_heart"):
        E.equip(s, "dragon_heart")
    tries = 0
    while True:
        tries += 1
        rest(s)
        if fight(s, E.HIDDEN_BOSS, True, rng) == "win":
            break
        for _ in range(8):
            fight(s, rng.choice(E.STAGES[8]["monsters"]), False, rng)
            rest(s)
    print(f"Hidden boss beaten at Lv{s['level']} after {tries} tries; endings: {s['endings']}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
