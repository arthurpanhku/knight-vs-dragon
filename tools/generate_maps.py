"""
Generates data/maps.json – the single map file containing all eight stages,
from the starter village to the Dragon's Citadel.

Run:  python tools/generate_maps.py

The generator is deterministic (seeded per stage), so the committed maps.json
can always be rebuilt. Every map is validated with a BFS: the start, shop, inn,
every chest and the boss must be reachable, and the exit stairs must only be
reachable *through* the boss tile.

Tile legend
  #  wall / rock / mountain (blocked)     T  tree / cactus / pillar (blocked)
  ~  water / lava / bog (blocked)         H  house (blocked)
  .  wild ground (random encounters)      ,  road / village floor (safe)
  S  shop    I  inn    C  chest    B  boss    >  stairs to next stage
  N  villager (talk to them; in Dawnhold this is the Elder)
  <  stairs back to previous stage

Written with AI assistance (Claude); design and tuning by the author.
"""

import json
import os
import random
from collections import deque

W, H = 31, 21
MID = 11                 # odd row so maze cells line up with the gate
CHAMBER_X = W - 5        # column of the wall that seals the boss chamber
BLOCKED = set("#T~HN")

STAGES = [
    {
        "name": "晨曦平原", "name_en": "Dawn Plains", "village": "晨曦村", "village_en": "Dawnhold",
        "theme": "plains", "layout": "open", "density": 0.40, "obstacles": "TT~#", "encounter": 0.08,
        "monsters": ["green_jelly", "big_mouth_bat", "wild_boar", "goblin"], "boss": "goblin_chief",
        "inn": 6,
        "shop": ["wooden_sword", "copper_sword", "oak_staff", "cloth_armor", "leather_armor",
                 "leather_hat", "pot_lid", "wood_shield", "herb", "mana_water", "antidote",
                 "poison_dart", "flame_oil", "smoke_bomb", "return_wing"],
        "chests": ["gold:60", "herb", "life_seed"],
        "story": "艾尔德兰王国，魔法与剑的时代。每隔百年，魔龙便会在世界尽头苏醒。年轻的骑士从晨曦村出发了。",
        "story_en": "The Kingdom of Eldran, an age of sword and sorcery. Every hundred years the Demon Dragon wakes at the edge of the world. A young knight sets out from Dawnhold.",
    },
    {
        "name": "翠绿森林", "name_en": "Verdant Forest", "village": "荆棘镇", "village_en": "Thornwick",
        "theme": "forest", "layout": "open", "density": 0.42, "obstacles": "TTT~", "encounter": 0.09,
        "monsters": ["mushroom_man", "forest_wolf", "killer_bee", "treant"], "boss": "ancient_guard",
        "inn": 15,
        "shop": ["copper_sword", "iron_sword", "magic_staff", "leather_armor", "mage_robe", "chain_mail",
                 "iron_helm", "wood_shield", "iron_shield", "herb", "medicinal_herb", "mana_water",
                 "antidote", "fire_bomb", "flame_oil", "venom_oil", "smoke_bomb", "return_wing"],
        "chests": ["gold:200", "medicinal_herb", "swift_seed", "diary_1"],
        "story": "古老的森林被黑暗侵蚀，连树木都开始攻击旅人。",
        "story_en": "Darkness has seeped into the old forest; even the trees attack travellers.",
    },
    {
        "name": "幽暗洞窟", "name_en": "Gloom Cave", "village": "深掘营地", "village_en": "Deepdelve Camp",
        "theme": "cave", "layout": "maze", "loops": 0.12, "obstacles": "#", "encounter": 0.10,
        "monsters": ["cave_spider", "skeleton", "gargoyle", "shadow_bat"], "boss": "rock_troll",
        "inn": 30,
        "shop": ["iron_sword", "viper_fang", "steel_sword", "magic_staff", "chain_mail", "iron_armor",
                 "iron_helm", "steel_helm", "iron_shield", "lucky_coin", "medicinal_herb", "mana_water",
                 "antidote", "panacea", "sleep_powder", "fire_bomb", "storm_oil", "holy_oil", "return_wing"],
        "chests": ["gold:500", "spirit_seed", "potion", "magic_seed", "diary_2"],
        "story": "穿过山脉的唯一道路，是一条被骷髅骑士占据的古老矿道。",
        "story_en": "The only road through the mountains is an old mine held by skeleton knights.",
    },
    {
        "name": "炎热沙漠", "name_en": "Scorching Desert", "village": "绿洲集市", "village_en": "Oasis Bazaar",
        "theme": "desert", "layout": "open", "density": 0.36, "obstacles": "#T", "encounter": 0.10,
        "monsters": ["sand_worm", "scorpion", "mummy", "desert_bandit"], "boss": "sphinx",
        "inn": 60,
        "shop": ["steel_sword", "flame_blade", "sage_staff", "iron_armor", "mithril_mail", "steel_helm",
                 "tower_shield", "swift_boots", "potion", "medicinal_herb", "mana_potion", "antidote",
                 "panacea", "ice_crystal", "frost_oil", "holy_oil", "sleep_powder", "return_wing"],
        "chests": ["gold:1200", "power_seed", "potion", "luck_seed"],
        "story": "烈日下的金色沙海。狮身人面兽守护着通往北方的古代神殿。",
        "story_en": "A golden sea of sand under a merciless sun. A sphinx guards the ancient temple to the north.",
    },
    {
        "name": "冰封雪原", "name_en": "Frozen Tundra", "village": "霜火村", "village_en": "Frostfire Hamlet",
        "theme": "snow", "layout": "open", "density": 0.40, "obstacles": "T#~", "encounter": 0.11,
        "monsters": ["snow_wolf", "ice_sprite", "yeti", "frost_knight"], "boss": "frost_dragon",
        "inn": 110,
        "shop": ["flame_blade", "storm_hammer", "sage_staff", "mithril_mail", "sage_robe", "crystal_circlet",
                 "tower_shield", "power_ring", "potion", "mana_potion", "panacea", "fire_bomb",
                 "thunder_orb", "flame_oil", "storm_oil", "holy_water", "return_wing"],
        "chests": ["gold:2500", "guard_seed", "mana_potion", "life_seed", "diary_3"],
        "story": "永不融化的冰原上，沉睡着一头冰霜巨龙。",
        "story_en": "On the never-melting ice sleeps a great frost wyrm.",
    },
    {
        "name": "亡灵沼泽", "name_en": "Deadmire Swamp", "village": "灯火庇护所", "village_en": "Lantern Refuge",
        "theme": "swamp", "layout": "open", "density": 0.36, "obstacles": "~~T", "encounter": 0.11,
        "monsters": ["bog_horror", "ghost", "zombie_mage", "young_hydra"], "boss": "necromancer",
        "inn": 180,
        "shop": ["frost_brand", "moon_blade", "star_staff", "sage_robe", "dragon_mail", "crystal_circlet",
                 "dragon_helm", "mirror_shield", "spirit_pendant", "potion", "mana_potion", "panacea",
                 "ice_crystal", "thunder_orb", "holy_water", "holy_oil", "sleep_powder", "return_wing"],
        "chests": ["gold:4000", "dragon_eye", "ether", "spirit_seed", "diary_4"],
        "story": "死灵法师在毒雾弥漫的沼泽中召唤着亡者大军。",
        "story_en": "In the poisoned mists of the swamp, a necromancer raises an army of the dead.",
    },
    {
        "name": "熔岩火山", "name_en": "Ashen Volcano", "village": "灰烬哨站", "village_en": "Ashfoot Outpost",
        "theme": "volcano", "layout": "open", "density": 0.34, "obstacles": "~#", "encounter": 0.12,
        "monsters": ["fire_lizard", "lava_golem", "fire_elemental", "hellhound"], "boss": "inferno_dragon",
        "inn": 260,
        "shop": ["moon_blade", "dragonbane", "star_staff", "dragon_mail", "holy_armor", "dragon_helm",
                 "mirror_shield", "guardian_charm", "holy_potion", "ether", "panacea", "ice_crystal",
                 "frost_oil", "holy_water", "return_wing"],
        "chests": ["gold:6000", "world_tree_staff", "holy_potion", "power_seed", "diary_5"],
        "story": "沸腾的岩浆之河环绕着火山口，炎狱魔龙在那里等待挑战者。",
        "story_en": "Rivers of magma ring the crater, where an inferno drake awaits challengers.",
    },
    {
        "name": "魔龙城", "name_en": "Dragon's Citadel", "village": "最后的营地", "village_en": "The Last Camp",
        "theme": "castle", "layout": "maze", "loops": 0.10, "obstacles": "#", "encounter": 0.12,
        "monsters": ["demon_knight", "dark_priest", "castle_golem", "nightmare"], "boss": "demon_dragon",
        "inn": 400,
        "shop": ["dragonbane", "holy_armor", "guardian_charm", "holy_potion", "ether", "elixir", "panacea",
                 "ice_crystal", "thunder_orb", "holy_water", "storm_oil", "holy_oil", "return_wing"],
        "chests": ["hero_sword", "hero_armor", "hero_shield", "hero_crown", "elixir"],
        "story": "漆黑的魔龙城耸立在世界尽头。传说每一代骑士都在这里与魔龙决战……",
        "story_en": "The black citadel looms at the world's end. Legend says every generation's knight fought the Dragon here...",
    },
]


def neighbours(x, y):
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < W and 0 <= ny < H:
            yield nx, ny


def bfs(grid, start, passable):
    seen = {start}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for nx, ny in neighbours(x, y):
            if (nx, ny) not in seen and passable(grid[ny][nx]):
                seen.add((nx, ny))
                queue.append((nx, ny))
    return seen


def build_village(grid, stage_no, theme):
    fence = "#" if theme in ("cave", "castle") else "T"
    for y in range(1, H - 1):
        for x in range(1, 8):
            grid[y][x] = ","
        grid[y][8] = fence
    grid[MID][8] = ","                       # village gate
    for x in (2, 3, 5, 6):                   # houses
        grid[2][x] = "H"
        grid[H - 3][x] = "H"
    grid[3][4] = "S"
    grid[6][6] = "N"                         # the village's NPC
    grid[H - 4][4] = "I"
    if stage_no > 1:
        grid[MID][1] = "<"
    return (3, MID)


def build_boss_chamber(grid):
    for y in range(1, H - 1):
        grid[y][CHAMBER_X] = "#"
        for x in range(CHAMBER_X + 1, W - 1):
            grid[y][x] = ","
    grid[MID][CHAMBER_X] = "B"
    grid[MID][W - 3] = ">"


def open_wilds(grid, rng, cfg):
    x0, x1 = 9, CHAMBER_X - 1
    for y in range(1, H - 1):
        for x in range(x0, x1 + 1):
            grid[y][x] = rng.choice(cfg["obstacles"]) if rng.random() < cfg["density"] else "."
    # cellular smoothing -> clumps of trees / lakes instead of noise
    for _ in range(2):
        copy = [row[:] for row in grid]
        for y in range(1, H - 1):
            for x in range(x0, x1 + 1):
                walls = sum(1 for nx, ny in neighbours(x, y) if copy[ny][nx] in BLOCKED)
                if walls >= 3:
                    grid[y][x] = rng.choice(cfg["obstacles"])
                elif walls <= 1:
                    grid[y][x] = "."
    # carve a guaranteed winding road from the gate to the boss
    x, y = 8, MID
    while (x, y) != (CHAMBER_X - 1, MID):
        if x < CHAMBER_X - 1 and rng.random() < 0.55:
            x += 1
        else:
            step = rng.choice((-1, 1))
            if x == CHAMBER_X - 1:
                step = 1 if y < MID else -1
            y = min(H - 2, max(1, y + step))
        if grid[y][x] in BLOCKED:
            grid[y][x] = "."


def maze_wilds(grid, rng, cfg):
    x0, x1 = 9, CHAMBER_X - 1
    for y in range(1, H - 1):
        for x in range(x0, x1 + 1):
            grid[y][x] = "#"
    cells = [(x, y) for x in range(x0, x1 + 1, 2) for y in range(1, H - 1, 2)]
    start = (x0, MID)
    stack, seen = [start], {start}
    grid[MID][x0] = "."
    while stack:
        cx, cy = stack[-1]
        options = [(cx + dx, cy + dy, dx // 2, dy // 2)
                   for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))
                   if (cx + dx, cy + dy) in cells and (cx + dx, cy + dy) not in seen]
        if not options:
            stack.pop()
            continue
        nx, ny, hx, hy = rng.choice(options)
        grid[cy + hy][cx + hx] = "."
        grid[ny][nx] = "."
        seen.add((nx, ny))
        stack.append((nx, ny))
    # knock out extra walls to create loops
    for y in range(1, H - 1):
        for x in range(x0, x1 + 1):
            if grid[y][x] == "#" and rng.random() < cfg["loops"]:
                horiz = grid[y][x - 1] == "." and grid[y][min(x + 1, x1)] == "."
                vert = grid[y - 1][x] == "." and grid[y + 1][x] == "."
                if horiz or vert:
                    grid[y][x] = "."


def place_chests(grid, rng, items, start):
    reachable = bfs(grid, start, lambda t: t not in BLOCKED and t != "B")
    candidates = []
    for (x, y) in reachable:
        if grid[y][x] != "." or x < 10:
            continue
        walls = sum(1 for nx, ny in neighbours(x, y) if grid[ny][nx] in BLOCKED)
        candidates.append((walls, rng.random(), x, y))
    candidates.sort(reverse=True)            # dead ends first
    chests, used = {}, []
    for _, _, x, y in candidates:
        if len(chests) == len(items):
            break
        if all(abs(x - ux) + abs(y - uy) > 5 for ux, uy in used):
            chests[f"{x},{y}"] = items[len(chests)]
            used.append((x, y))
            grid[y][x] = "C"
    assert len(chests) == len(items), "not enough room for chests"
    return chests


def validate(grid, start, chests):
    walk = lambda t: t not in BLOCKED and t not in "B>"
    reach = bfs(grid, start, walk)
    assert (4, 3) in reach and (4, H - 4) in reach, "shop/inn unreachable"
    for key in chests:
        x, y = map(int, key.split(","))
        assert (x, y) in reach, f"chest {key} unreachable"
    assert any((nx, ny) in reach for nx, ny in neighbours(CHAMBER_X, MID)), "boss unreachable"
    assert (W - 3, MID) not in reach, "exit reachable without beating the boss"


def generate_stage(index, cfg):
    stage_no = index + 1
    rng = random.Random(stage_no * 7919)
    grid = [["#"] * W for _ in range(H)]
    start = build_village(grid, stage_no, cfg["theme"])
    build_boss_chamber(grid)
    if cfg["layout"] == "maze":
        maze_wilds(grid, rng, cfg)
    else:
        open_wilds(grid, rng, cfg)
    # make sure the tile in front of the boss is open
    grid[MID][CHAMBER_X - 1] = "."
    # remove pockets of ground that can't be reached (keeps maps tidy)
    reach = bfs(grid, start, lambda t: t not in BLOCKED and t != "B")
    for y in range(1, H - 1):
        for x in range(9, CHAMBER_X):
            if grid[y][x] == "." and (x, y) not in reach:
                grid[y][x] = cfg["obstacles"][0]
    chests = place_chests(grid, rng, cfg["chests"], start)
    validate(grid, start, chests)
    return {
        "id": stage_no,
        "name": cfg["name"],
        "name_en": cfg["name_en"],
        "village": cfg["village"],
        "village_en": cfg["village_en"],
        "theme": cfg["theme"],
        "story": cfg["story"],
        "story_en": cfg["story_en"],
        "npc": [6, 6],
        "width": W,
        "height": H,
        "start": list(start),
        "back_stairs": [1, MID] if stage_no > 1 else None,
        "exit": [W - 3, MID],
        "boss_pos": [CHAMBER_X, MID],
        "encounter_rate": cfg["encounter"],
        "monsters": cfg["monsters"],
        "boss": cfg["boss"],
        "inn_price": cfg["inn"],
        "shop": cfg["shop"],
        "chests": chests,
        "tiles": ["".join(row) for row in grid],
    }


def main():
    stages = [generate_stage(i, cfg) for i, cfg in enumerate(STAGES)]
    out = os.path.join(os.path.dirname(__file__), "..", "data", "maps.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"stages": stages}, f, ensure_ascii=False, indent=1)
    for s in stages:
        print(f"Stage {s['id']}: {s['name']} ({s['theme']})")
        print("\n".join(s["tiles"]))
        print()


if __name__ == "__main__":
    main()
