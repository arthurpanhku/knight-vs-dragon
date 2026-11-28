"""
Chinese / English text for 骑士vs魔龙 (Knight vs Dragon).

The engine never builds sentences itself: it records message keys with
parameters, e.g. ["victory", {"monster": "goblin", "exp": 13, "gold": 42}],
and render() turns them into text in the player's language at the moment the
page asks for it. Switching language therefore also re-translates the battle
log and the message window.

Every entry is a (Chinese, English) pair.
Written with AI assistance (Claude); story and dialogue edited by the author.
"""

from gamedata import ITEMS, SPELLS, MONSTERS, ENEMY_SKILLS, STAGES, desc_of, name_of

LANGS = ("zh", "en")
DEFAULT_LANG = "zh"

# --------------------------------------------------------------------------
# Small vocabularies used inside messages
# --------------------------------------------------------------------------

ELEMENT_NAMES = {
    "fire": ("火", "Fire"), "ice": ("冰", "Ice"), "thunder": ("雷", "Thunder"),
    "venom": ("毒", "Venom"), "holy": ("圣", "Holy"), "none": ("无", "None"),
    "shadow": ("暗", "Shadow"), "weakness": ("弱点", "Weakness"),
}
STATUS_NAMES = {
    "burn": ("灼烧", "Burn"), "poison": ("中毒", "Poison"), "freeze": ("冰冻", "Frozen"),
    "stun": ("眩晕", "Stun"), "sleep": ("睡眠", "Sleep"), "confuse": ("混乱", "Confused"),
}
STAT_NAMES = {
    "atk": ("攻击", "ATK"), "def": ("防御", "DEF"), "spi": ("灵力", "SPI"), "spd": ("速度", "SPD"),
    "luk": ("幸运", "LUK"), "maxhp": ("HP上限", "Max HP"), "maxmp": ("MP上限", "Max MP"),
}
SLOT_NAMES = {
    "weapon": ("武器", "Weapon"), "armor": ("铠甲", "Armor"), "helmet": ("头盔", "Helm"),
    "shield": ("盾牌", "Shield"), "accessory": ("饰品", "Accessory"),
}
TYPE_NAMES = dict(SLOT_NAMES, consumable=("消耗品", "Item"), seed=("种子", "Seed"), key=("重要物品", "Key Item"))
KIND_NAMES = {
    "magic": ("魔法", "Spell"), "skill": ("剑技", "Sword Art"), "heal": ("治疗", "Healing"),
    "buff": ("增益", "Buff"), "cure": ("净化", "Cure"), "status": ("状态", "Status"),
}

# --------------------------------------------------------------------------
# Messages produced by engine.py (keys -> format strings)
# --------------------------------------------------------------------------

MESSAGES = {
    # map & village
    "stage_enter": ("来到了「{village}」。{story}", "You arrive at {village}. {story}"),
    "stage_back": ("回到了「{stage}」。", "You return to {stage}."),
    "story": ("{story}", "{story}"),
    "citadel_gate": ("魔龙城的大门外，阳光洒满了大地。", "Outside the citadel gates, sunlight bathes the land."),
    "shop_welcome": ("欢迎光临「{village}」道具屋！", "Welcome to the {village} shop!"),
    "inn_offer": ("旅馆老板：住一晚 {price} G，要休息吗？", "Innkeeper: A night's rest is {price} G. Will you stay?"),
    "chest_gold": ("打开宝箱，获得了 {amount} G！", "You open the chest and find {amount} G!"),
    "chest_item": ("打开宝箱，获得了「{item}」！", "You open the chest and find {item}!"),
    "chest_page": ("宝箱里有一页泛黄的日记……（在「道具」中阅读）", "Inside is a yellowed diary page... (read it from Items)"),
    "bought": ("购买了 {item} ×{qty}。", "Bought {item} ×{qty}."),
    "sold": ("卖出了 {item} ×{qty}，获得 {gold} G。", "Sold {item} ×{qty} for {gold} G."),
    "inn_rest": ("好好睡了一觉，HP 和 MP 完全恢复了！", "You sleep soundly. HP and MP fully restored!"),
    "equipped": ("装备了「{item}」。", "Equipped {item}."),
    "unequipped": ("卸下了{slot}。", "Removed your {slot}."),
    "used_item": ("使用了「{item}」。", "Used {item}."),
    "item_desc": ("{text}", "{text}"),
    "hp_restored": ("HP 恢复了 {n} 点。", "Recovered {n} HP."),
    "mp_restored": ("MP 恢复了 {n} 点。", "Recovered {n} MP."),
    "returned": ("一阵风吹过，回到了「{village}」。", "A gust of wind carries you back to {village}."),
    "cast_field_heal": ("施放了「{spell}」，HP 恢复了 {n} 点。", "Cast {spell} and recovered {n} HP."),
    "saved": ("冒险记录已保存到存档 {n}。", "Adventure saved to slot {n}."),
    "loaded": ("读取了存档 {n}。", "Loaded slot {n}."),
    "revived": ("神父：骑士啊，你还不能在这里倒下。", "Priest: Rise, knight. Your journey is not over."),
    "post_game": ("你可以继续冒险，挑战 100 级。", "You may keep adventuring and aim for level 100."),
    "npc_says": ("{npc}：「{line}」", "{npc}: \"{line}\""),
    "dragon_ally": ("魔龙将「魔龙之心」托付给了你。回晨曦村去，揭开村长的真面目！",
                    "The Dragon entrusts you with its Heart. Return to Dawnhold and unmask the Elder!"),

    # battle
    "appear": ("「{monster}」出现了！", "{monster} appears!"),
    "appear_boss": ("强敌「{monster}」出现了！", "A mighty foe, {monster}, appears!"),
    "appear_final": ("「{monster}」张开了双翼！", "{monster} spreads its wings!"),
    "appear_hidden": ("村长撕下了慈祥的面具——「{monster}」现出了真身！", "The Elder's kindly mask tears away: {monster} reveals his true form!"),
    "hero_attack": ("{name} 发动攻击！", "{name} attacks!"),
    "elemental_hit": ("（{element}属性）", "({element})"),
    "crit": ("会心一击！", "A critical hit!"),
    "weak_hit": ("击中弱点！伤害提升 50%！", "Weak spot! +50% damage!"),
    "resist_hit": ("效果不太好……", "It's not very effective..."),
    "dmg_to_enemy": ("对 {monster} 造成 {dmg} 点伤害。", "{monster} takes {dmg} damage."),
    "cast": ("{name} 施放了「{spell}」！", "{name} casts {spell}!"),
    "sword_art": ("{name} 使出剑技「{spell}」！", "{name} uses {spell}!"),
    "buff_up": ("{stat}大幅提升了！", "{stat} rose sharply!"),
    "buff_end": ("强化效果消失了。", "The buff wore off."),
    "defend": ("{name} 举起盾牌防御。", "{name} raises their shield."),
    "flee_ok": ("{name} 成功逃走了！", "{name} got away!"),
    "flee_fail": ("逃跑失败！被怪物挡住了去路。", "Couldn't escape!"),
    "smoke": ("烟雾弥漫，成功逃走了！", "In a cloud of smoke, you escape!"),
    "battle_item": ("{name} 使用了「{item}」！", "{name} uses {item}!"),
    "enchant": ("剑刃附上了{element}属性的力量！", "Your blade is imbued with {element}!"),
    "cured": ("异常状态痊愈了。", "Your ailments are cured."),
    "nothing_to_cure": ("没有需要治愈的异常。", "Nothing to cure."),
    "enemy_skill": ("{monster} 使出了「{skill}」！", "{monster} uses {skill}!"),
    "enemy_heal": ("{monster} 恢复了 {n} 点 HP。", "{monster} recovers {n} HP."),
    "enemy_buff": ("{monster} 的攻击力提升了！", "{monster}'s attack rose!"),
    "hero_hurt": ("{name} 受到 {dmg} 点伤害！", "{name} takes {dmg} damage!"),
    "drain": ("{monster} 吸取了生命力。", "{monster} drains your life."),
    "enemy_attack": ("{monster} 发动攻击！{name} 受到 {dmg} 点伤害。", "{monster} attacks! {name} takes {dmg} damage."),
    "dodge": ("{monster} 发动攻击！{name} 灵巧地躲开了！", "{monster} attacks! {name} dodges nimbly!"),
    "victory": ("打倒了 {monster}！获得 {exp} 经验值和 {gold} G。", "{monster} is defeated! Gained {exp} EXP and {gold} G."),
    "drop": ("{monster} 掉落了「{item}」！", "{monster} dropped {item}!"),
    "levelup": ("★ {name} 升到了 {level} 级！", "★ {name} reached level {level}!"),
    "learned": ("✦ 学会了「{spell}」！", "✦ Learned {spell}!"),
    "boss_cleared": ("通往下一个区域的道路打开了！", "The way to the next region is open!"),
    "defeat": ("{name} 倒下了……", "{name} has fallen..."),
    "lost_gold": ("失去了 {gold} G。在村庄的教堂中醒来。", "Lost {gold} G. You awaken in the village chapel."),
    "status_enemy": ("{monster} 陷入了「{status}」状态！", "{monster} is afflicted with {status}!"),
    "status_hero": ("{name} 陷入了「{status}」状态！", "{name} is afflicted with {status}!"),
    "status_miss": ("但是没有效果。", "But it had no effect."),
    "skip_enemy": ("{monster} 处于「{status}」，无法行动！", "{monster} is {status} and can't move!"),
    "skip_hero": ("{name} 处于「{status}」，无法行动！", "{name} is {status} and can't move!"),
    "dot_enemy": ("{monster} 因「{status}」受到 {dmg} 点伤害。", "{monster} takes {dmg} damage from {status}."),
    "dot_hero": ("{name} 因「{status}」受到 {dmg} 点伤害。", "{name} takes {dmg} damage from {status}."),
    "status_end_enemy": ("{monster} 的「{status}」解除了。", "{monster} is no longer {status}."),
    "status_end_hero": ("{name} 的「{status}」解除了。", "{name} is no longer {status}."),
    "wake_enemy": ("{monster} 被打醒了！", "{monster} wakes up!"),
    "wake_hero": ("{name} 被打醒了！", "{name} wakes up!"),
    "confused_enemy": ("{monster} 神志不清，攻击了自己！受到 {dmg} 点伤害。", "{monster} is confused and hits itself for {dmg}!"),
    "confused_hero": ("{name} 神志不清，攻击了自己！受到 {dmg} 点伤害。", "{name} is confused and hits themself for {dmg}!"),
    "spare": ("你收起了剑。", "You sheathe your sword."),

    # errors
    "err_battle_move": ("战斗中无法移动！", "You can't move during battle!"),
    "err_dialog": ("请先做出选择。", "Make a choice first."),
    "err_dir": ("无效的方向。", "Invalid direction."),
    "err_no_shop": ("这里没有商店。", "There's no shop here."),
    "err_not_sold": ("这家店不卖这个。", "This shop doesn't sell that."),
    "err_gold": ("金币不足！", "Not enough gold!"),
    "err_no_inn": ("这里没有旅馆。", "There's no inn here."),
    "err_inn_gold": ("金币不足，老板摇了摇头。", "Not enough gold. The innkeeper shakes his head."),
    "err_equip_battle": ("战斗中不能更换装备。", "You can't change equipment in battle."),
    "err_cannot_equip": ("这个无法装备。", "That can't be equipped."),
    "err_no_slot": ("该部位没有装备。", "Nothing equipped there."),
    "err_use_battle": ("请在战斗菜单中使用。", "Use that from the battle menu."),
    "err_cannot_use": ("这个现在不能使用。", "You can't use that now."),
    "err_cannot_sell": ("这个不能出售。", "That can't be sold."),
    "err_spell_unknown": ("还没有学会这个技能。", "You haven't learned that."),
    "err_mp": ("MP 不足！", "Not enough MP!"),
    "err_no_item": ("道具数量不足。", "You don't have enough."),
    "err_no_battle": ("现在没有在战斗。", "You're not in a battle."),
    "err_flee_boss": ("无法从强敌面前逃走！", "You can't flee from this foe!"),
    "err_item_battle": ("这个道具不能在战斗中使用。", "That item can't be used in battle."),
    "err_unknown_action": ("未知的行动。", "Unknown action."),
    "err_battle_not_over": ("战斗还没有结束。", "The battle isn't over."),
    "err_no_dialog": ("现在没有对话。", "No one is talking to you."),
    "err_bad_option": ("无效的选项。", "Invalid choice."),
    "err_save_battle": ("战斗或对话中无法存档！", "You can't save during battle or dialogue!"),
    "err_bad_request": ("无效的请求。", "Invalid request."),
    "err_no_game": ("没有进行中的冒险。", "No adventure in progress."),
    "err_slot": ("无效的存档位。", "Invalid save slot."),
    "err_empty_slot": ("该存档位是空的。", "That slot is empty."),
    "err_login": ("请先登录。", "Please log in."),
}

# --------------------------------------------------------------------------
# Villagers. Each village has one NPC; lines rotate each time you talk.
# --------------------------------------------------------------------------

NPCS = {
    1: {"name": ("村长奥尔德里克", "Elder Aldric"), "lines": [
        ("骑士啊，魔龙在世界尽头苏醒了。去吧，晨曦村会为你祈祷。", "Knight, the Dragon has woken at the world's end. Go, and Dawnhold will pray for you."),
        ("记住：怪物都有弱点。用对应属性的剑技、魔法或道具攻击，伤害会提升五成。", "Remember: every monster has weaknesses. Strike them with the right element and you deal half again as much damage."),
        ("在魔龙城里，女神会把圣剑赐给真正的骑士。用它给魔龙最后一击吧。", "In the citadel the goddess grants the holy sword to a true knight. Use it to strike the final blow."),
    ]},
    2: {"name": ("樵夫汉斯", "Hans the Woodcutter"), "lines": [
        ("森林里的东西都怕火。火焰油抹在剑上，砍起来特别痛快。", "Everything in this forest fears fire. Rub flame oil on your blade and they'll burn."),
        ("前几代骑士好像都在路上留下了什么……有人在宝箱里捡到过旧日记。", "The knights before you left things along the road... someone found an old diary page in a chest."),
    ]},
    3: {"name": ("矿工长布洛克", "Foreman Brok"), "lines": [
        ("骷髅骑士怕圣属性和火。别用毒，骨头可不会中毒。", "Skeleton knights hate Holy and Fire. Don't bother with venom; bones don't get poisoned."),
        ("那些骷髅身上的纹章……我好像在哪见过。", "The crest on those skeletons... I've seen it somewhere before."),
    ]},
    4: {"name": ("商人萨米尔", "Samir the Merchant"), "lines": [
        ("沙漠的怪物怕冰。冰晶石在这里可是抢手货！", "Desert beasts fear ice. Ice crystals sell like water here!"),
        ("奇怪，魔龙城就在北边，可我们集市从来没被魔龙袭击过。", "Strange. The citadel is just north, yet the Dragon has never raided our bazaar."),
    ]},
    5: {"name": ("猎人艾琳", "Eileen the Huntress"), "lines": [
        ("被冰冻、眩晕或睡着的敌人什么都做不了——趁机多砍几下！", "A frozen, stunned or sleeping foe can't do a thing. Strike while you can!"),
        ("一百年前也有个骑士经过这里。他说他的剑在夜里会说话。", "A knight passed through a hundred years ago. He said his sword talked at night."),
    ]},
    6: {"name": ("守灯人玛莎", "Martha the Lampkeeper"), "lines": [
        ("圣属性的攻击会让亡灵目眩混乱，有时它们会攻击自己。", "Holy light dazzles the dead. Sometimes they strike themselves in confusion."),
        ("死灵法师说过：骑士和魔龙，是同一个故事的两面。", "The necromancer once said: the knight and the dragon are two sides of one tale."),
    ]},
    7: {"name": ("老兵格雷", "Grey the Veteran"), "lines": [
        ("中毒和灼烧会一点点耗尽体力。带上解毒草和清心圣铃。", "Poison and burns wear you down. Carry antidotes and panacea bells."),
        ("我年轻时跟随过上一代骑士。他斩杀魔龙后……再也没有回来。", "I served the last knight when I was young. After he slew the Dragon... he never came back."),
    ]},
    8: {"name": ("游吟诗人", "The Bard"), "lines": [
        ("我为每一代骑士写过歌。奇怪的是，每首歌的结尾都一样。", "I've written a song for every knight. Strangely, every song ends the same way."),
        ("听说魔龙在战斗前会和骑士说话。也许值得听听。", "They say the Dragon speaks to the knight before the battle. Perhaps it's worth listening."),
    ]},
}

ELDER_SUSPICIOUS = ("……你手里拿的是什么？那些旧纸片还是烧了吧，孩子。它们只会扰乱你的心。",
                    "...What is that in your hand? Burn those old scraps, child. They will only trouble your heart.")
ELDER_AFTER = ("魔龙已死，轮回……我是说，和平，又回来了。", "The Dragon is dead, and the cycle... I mean, peace, has returned.")

# --------------------------------------------------------------------------
# Story dialogues with choices (driven by engine.DIALOGS)
# --------------------------------------------------------------------------

DIALOG_TEXT = {
    "dragon_offer": {
        "speaker": ("魔龙·维尔德雷克", "Vyldrake the Demon Dragon"),
        "pages": [
            ("……又一个骑士。又一把从晨曦村来的剑。", "...Another knight. Another sword from Dawnhold."),
            ("我可以给你力量、财富，让你与我一同统治这个世界。放下剑，成为我的黑暗骑士吧。",
             "I can give you power and riches. Rule this world at my side. Lay down that sword and become my Dark Knight."),
        ],
        "options": {
            "fight": ("拔剑！为了王国而战！", "Draw your sword! For the kingdom!"),
            "accept": ("接受魔龙的提议", "Accept the Dragon's offer"),
            "listen": ("「我读过前代骑士的日记。告诉我真相。」", "\"I've read the old knight's diary. Tell me the truth.\""),
        },
    },
    "dragon_defeated": {
        "speaker": ("魔龙·维尔德雷克", "Vyldrake the Demon Dragon"),
        "pages": [
            ("……咳……做得好，骑士。", "...Well done... knight."),
            ("给我最后一击吧……或者，你也可以选择离开。", "Strike the final blow... or you may choose to walk away."),
        ],
        "options": {
            "strike": ("挥下最后一剑", "Strike the final blow"),
            "spare": ("收剑，饶它一命", "Sheathe your sword and spare it"),
        },
    },
    "dragon_truth": {
        "speaker": ("魔龙·维尔德雷克", "Vyldrake the Demon Dragon"),
        "pages": [
            ("……那是我的日记。我曾是第七代骑士。", "...That was my diary. I was the seventh knight."),
            ("我斩杀了上一头魔龙，圣剑随即吞噬了我，我变成了你眼前的样子。我拼尽全力保住了理智，一百年来，一直把怪物挡在城墙之内。",
             "I slew the Dragon before me, and the sword devoured me. I became what you see. I clung to my mind, and for a hundred years I have held the monsters inside these walls."),
            ("晨曦村的村长奥尔德里克才是这一切的源头。他铸造圣剑，派出骑士，再靠骑士化龙的轮回汲取生命，活了上千年。",
             "Elder Aldric of Dawnhold is the source of it all. He forges the sword, sends out the knights, and feeds on each knight's fall into a dragon. He has lived a thousand years."),
            ("带上我的心脏回去吧。斩断这个轮回，让我——让我们所有人——安息。", "Take my heart and go back. Break the cycle, and let me, let all of us, rest."),
        ],
        "options": {"go": ("「我会结束这一切。」", "\"I will end this.\"")},
    },
    "elder_reveal": {
        "speaker": ("村长奥尔德里克", "Elder Aldric"),
        "pages": [
            ("……你身上有魔龙的气味。那个失败品，居然把一切都告诉你了。", "...You reek of the Dragon. So my failed experiment told you everything."),
            ("没错。骑士与魔龙，是我养在这片大地上的庄稼。一百年收获一次，我便能再活一百年。",
             "Yes. Knights and dragons are crops I sow across this land. One harvest each century, and I live another hundred years."),
            ("可惜了。你本该成为一头很好的魔龙。", "A pity. You would have made such a fine dragon."),
        ],
        "options": {"fight": ("「你的轮回到此为止！」", "\"Your cycle ends here!\"")},
    },
}

# --------------------------------------------------------------------------
# Five endings
# --------------------------------------------------------------------------

ENDINGS = {
    "triumph": {
        "no": 1, "hidden": False,
        "title": ("凯旋之歌", "Song of Triumph"),
        "text": ("魔龙倒下了。骑士凯旋，晨曦村为你举办了盛大的庆典，王国的吟游诗人传唱着你的名字。"
                 "只是在欢呼声中，村长望着你的眼神，像是在看一棵还没成熟的庄稼……",
                 "The Dragon has fallen. You return in triumph; Dawnhold holds a great feast and bards across the kingdom sing your name. "
                 "Yet amid the cheering, the Elder watches you the way a farmer watches a crop that isn't ripe yet..."),
    },
    "truce": {
        "no": 2, "hidden": False,
        "title": ("不安的和平", "An Uneasy Peace"),
        "text": ("你收起了剑。魔龙沉默良久，独自飞回了城堡深处。从那天起，怪物再也没有走出魔龙城。"
                 "人们说你是心软的骑士，也有人说你是最聪明的骑士。真相，仍然埋在晨曦村的某个地方。",
                 "You sheathe your sword. After a long silence, the Dragon flies back into the depths of its citadel, and from that day no monster leaves its walls. "
                 "Some call you a soft-hearted knight; others call you the wisest of them all. The truth still lies buried somewhere in Dawnhold."),
    },
    "cycle": {
        "no": 3, "hidden": False,
        "title": ("新的魔龙", "The New Dragon"),
        "text": ("天穹圣剑刺穿魔龙之心的瞬间，剑身发出了笑声。黑色的鳞片从你的手臂上蔓延开来……"
                 "一百年后，晨曦村的村长把一把崭新的圣剑，交到了下一位年轻骑士的手中。",
                 "As the Skyborn Holy Sword pierces the Dragon's heart, the blade begins to laugh. Black scales spread up your arm... "
                 "A hundred years later, the Elder of Dawnhold places a shining new holy sword in the hands of the next young knight."),
    },
    "dark": {
        "no": 4, "hidden": False,
        "title": ("黑暗骑士", "The Dark Knight"),
        "text": ("你单膝跪下，接受了魔龙的力量。黑色的铠甲覆盖了你的身体，王国从此多了一位令人闻风丧胆的黑暗骑士。"
                 "而在晨曦村，村长叹了口气，又开始锻造下一把剑。",
                 "You kneel and accept the Dragon's power. Black armor closes over you, and the kingdom gains a Dark Knight whose name is spoken only in fear. "
                 "Back in Dawnhold, the Elder sighs and begins forging the next sword."),
    },
    "true": {
        "no": 5, "hidden": True,
        "title": ("轮回终结", "The Cycle Broken"),
        "text": ("奥尔德里克化为尘土，千年的诅咒随之崩解。魔龙城中，维尔德雷克的身影渐渐变回了一位年老的骑士，他向你行了最后一个骑士礼，安详地闭上了眼睛。"
                 "从此，晨曦村不再锻造圣剑，吟游诗人的歌也终于有了一个不同的结尾。——骑士 vs 魔龙，完。",
                 "Aldric crumbles to dust and his thousand-year curse unravels. In the citadel, Vyldrake's form fades back into that of an old knight; "
                 "he gives you one last knightly salute and closes his eyes in peace. Dawnhold forges no more holy swords, and at last the bards' song has a different ending. "
                 "Knight vs Dragon: the end."),
    },
}
ENDING_ORDER = ("triumph", "truce", "cycle", "dark", "true")

# --------------------------------------------------------------------------
# UI strings (templates + game.js)
# --------------------------------------------------------------------------

UI = {
    "game_title": ("骑士vs魔龙", "Knight vs Dragon"),
    "tagline": ("中世纪魔法时代。从晨曦村出发，穿越八大区域，面对魔龙——以及隐藏在轮回背后的真相。",
                "An age of sword and sorcery. Set out from Dawnhold, cross eight regions, face the Dragon, and the truth hidden behind the cycle."),
    "feat_1": ("8 个关卡：平原、森林、洞窟、沙漠、雪原、沼泽、火山、魔龙城", "8 regions: plains, forest, cave, desert, tundra, swamp, volcano and the Dragon's Citadel"),
    "feat_2": ("五大属性：火 · 冰 · 雷 · 毒 · 圣。攻击弱点伤害 +50%，并可能造成灼烧、冰冻、眩晕、中毒、混乱",
               "Five elements: Fire, Ice, Thunder, Venom, Holy. Weak-spot hits deal +50% and may Burn, Freeze, Stun, Poison or Confuse"),
    "feat_3": ("剑技、魔法、属性道具与附魔油，打造你的属性战斗风格", "Sword arts, spells, elemental items and blade oils"),
    "feat_4": ("5 个结局，其中 1 个是隐藏结局", "5 endings, one of them hidden"),
    "feat_5": ("等级上限 100，HP / MP 上限 9999，3 个存档位", "Level cap 100, HP/MP cap 9999, 3 save slots"),
    "register": ("创建账号", "Create account"),
    "login": ("登录", "Log in"),
    "logout": ("退出登录", "Log out"),
    "adventurer": ("冒险者", "Adventurer"),
    "username": ("用户名", "Username"),
    "password": ("密码", "Password"),
    "password_hint": ("密码（至少 8 位）", "Password (8+ characters)"),
    "confirm_password": ("确认密码", "Confirm password"),
    "enter_game": ("进入游戏", "Enter"),
    "no_account": ("还没有账号？", "No account yet?"),
    "make_one": ("创建一个", "Create one"),
    "have_account": ("已有账号？", "Already have an account?"),
    "go_login": ("去登录", "Log in"),
    "continue": ("继续冒险", "Continue"),
    "continue_btn": ("继续", "Continue"),
    "no_current": ("还没有进行中的冒险。", "No adventure in progress."),
    "new_adventure": ("新的冒险", "New adventure"),
    "knight_name": ("骑士的名字", "Your knight's name"),
    "default_name": ("骑士", "Knight"),
    "set_out": ("出发！", "Set out!"),
    "confirm_new": ("开始新冒险会覆盖当前进度（存档位不受影响）。确定吗？", "Starting over replaces your current progress (save slots are kept). Continue?"),
    "records": ("冒险记录（读档）", "Adventure log (load)"),
    "slot": ("存档", "Slot"),
    "empty": ("— 空 —", "— empty —"),
    "load": ("读取", "Load"),
    "delete": ("删除", "Delete"),
    "save": ("保存", "Save"),
    "confirm_load": ("读取存档会覆盖当前进度。确定吗？", "Loading replaces your current progress. Continue?"),
    "confirm_delete": ("确定删除这个存档吗？", "Delete this save?"),
    "endings": ("结局图鉴", "Endings"),
    "ending_n": ("结局 {n}", "Ending {n}"),
    "hidden_ending": ("隐藏结局", "Hidden ending"),
    "locked": ("？？？", "???"),
    "endings_found": ("已达成 {n} / 5", "{n} / 5 found"),
    "error": ("糟糕！", "Oops!"),
    "back_title": ("回到标题画面", "Back to title"),
    "deleted": ("已删除存档 {slot}。", "Deleted slot {slot}."),
    "flash_username": ("用户名需为 3-20 个字母、数字、下划线或汉字。", "Usernames are 3-20 letters, digits, underscores or Chinese characters."),
    "flash_pw_short": ("密码至少需要 8 个字符。", "Passwords need at least 8 characters."),
    "flash_pw_match": ("两次输入的密码不一致。", "The passwords don't match."),
    "flash_taken": ("该用户名已被注册。", "That username is taken."),
    "flash_welcome": ("注册成功！欢迎来到艾尔德兰王国。", "Welcome to the Kingdom of Eldran!"),
    "flash_bad_login": ("用户名或密码错误。", "Wrong username or password."),
    "lang_switch": ("English", "中文"),

    # in game
    "items": ("道具", "Items"), "equip": ("装备", "Equip"), "magic": ("技能", "Skills"),
    "load_menu": ("读档", "Load"), "help": ("说明", "Help"), "gold": ("金币", "Gold"),
    "place": ("地点", "Place"), "stage_n": ("第 {n} 关", "Stage {n}"),
    "attack": ("攻击", "Attack"), "defend": ("防御", "Defend"), "flee": ("逃跑", "Flee"),
    "back": ("返回", "Back"), "no_usable": ("（没有可用的道具）", "(nothing usable)"),
    "weak": ("弱点", "Weak"), "resist": ("抗性", "Resists"),
    "win_continue": ("🏆 胜利！继续", "🏆 Victory! Continue"),
    "lose_continue": ("💀 回到村庄", "💀 Return to village"),
    "fled_continue": ("💨 继续冒险", "💨 Continue"),
    "use": ("使用", "Use"), "read": ("阅读", "Read"), "unequip": ("卸下", "Remove"),
    "same_as_current": ("与当前相同", "Same as current"),
    "bag_empty": ("背包是空的。", "Your bag is empty."),
    "spare_gear": ("背包中的装备", "Spare equipment"),
    "no_spare": ("没有备用装备。", "No spare equipment."),
    "seed_bonus": ("种子永久加成", "Permanent seed bonus"),
    "learn_hint": ("升级后会自动学会新技能（终极魔法在 Lv85 习得）。", "New skills are learned automatically as you level up (the ultimate spell at Lv 85)."),
    "buy": ("购买", "Buy"), "sell": ("出售", "Sell"), "sell_for": ("卖 {p} G", "Sell {p} G"),
    "nothing_to_sell": ("没有可以出售的东西。", "Nothing to sell."),
    "shop_title": ("{v} · 道具屋", "{v} · Shop"), "inn_title": ("{v} · 旅馆", "{v} · Inn"),
    "inn_text": ("住一晚 {p} G，完全恢复 HP 与 MP。", "A night costs {p} G and fully restores HP and MP."),
    "stay": ("住宿", "Stay"), "leave": ("离开", "Leave"), "qty": ("数量", "Qty"),
    "save_title": ("存档", "Save"), "load_title": ("读档", "Load"),
    "help_title": ("游戏说明", "How to play"),
    "element_chart": ("属性与状态", "Elements & ailments"),
    "ending_unlocked": ("达成结局", "Ending reached"),
    "keep_playing": ("继续冒险", "Keep playing"),
    "to_title": ("返回标题", "Title screen"),
    "connection_lost": ("与服务器的连接中断了，请刷新页面。", "Lost connection to the server. Please reload."),
    "enchanted": ("附魔", "Enchant"),
    "status": ("状态", "Status"),
    "attack_element": ("普攻属性", "Attack element"),
    "more": ("▼", "▼"),
}

HELP_HTML = (
    """<ul>
<li><b>移动：</b>方向键 / WASD（手机可用屏幕方向键）。走进「店」「宿」使用设施，撞向村民（N）可以对话。</li>
<li><b>快捷键：</b>I 道具，E 装备，M 技能，H 说明，Esc 关闭。战斗中 A 攻击、D 防御、F 逃跑，选择对话可按 1/2/3。</li>
<li><b>五大属性：</b>火、冰、雷、毒、圣。战斗中会显示怪物的弱点（可能不止一个）。用弱点属性攻击伤害 +50%，并可能造成异常状态；打中抗性只有一半伤害。</li>
<li><b>属性攻击的方式：</b>①剑技（以攻击力计算）与魔法（以灵力计算）；②火焰炸弹、冰晶石、雷珠、毒镖、圣水等道具；③属性武器（如炎之剑）或战斗中涂抹附魔油，让普通攻击带属性。</li>
<li><b>异常状态：</b>火→灼烧（每回合掉血），冰→冰冻（无法行动），雷→眩晕（停一回合），毒→中毒（长时间掉血），圣→混乱（可能攻击自己）。催眠术/安眠粉可使敌人睡眠。强敌的异常持续时间更短。你也会中招——用解毒草、清心圣铃或净化术治疗。</li>
<li><b>宝箱：</b>每关藏有宝箱。有些宝箱里是前代骑士的日记，或许值得一读……</li>
<li><b>结局：</b>本作共有 5 个结局，其中 1 个是隐藏结局。你的选择很重要。</li>
<li><b>失败：</b>失去一半金币并在村庄复活。记得常存档！</li>
</ul>""",
    """<ul>
<li><b>Move:</b> arrow keys / WASD (on-screen pad on phones). Walk into the shop or inn to use them; bump into villagers (N) to talk.</li>
<li><b>Shortcuts:</b> I items, E equipment, M skills, H help, Esc close. In battle: A attack, D defend, F flee; 1/2/3 pick a dialogue choice.</li>
<li><b>Five elements:</b> Fire, Ice, Thunder, Venom, Holy. Battles show a monster's weaknesses (often more than one). Hitting a weakness deals +50% damage and may inflict an ailment; hitting a resistance deals half.</li>
<li><b>Ways to deal elemental damage:</b> (1) sword arts (based on ATK) and spells (based on SPI); (2) items such as Fire Bombs, Ice Crystals, Thunder Orbs, Poison Darts and Holy Water; (3) elemental weapons like the Flame Blade, or blade oils applied in battle, which make your normal attack elemental.</li>
<li><b>Ailments:</b> Fire → Burn (damage each turn), Ice → Frozen (can't act), Thunder → Stun (lose a turn), Venom → Poison (long damage over time), Holy → Confused (may hit itself). Lullaby / Sleep Powder put foes to sleep. Bosses recover faster. You can be afflicted too: use Antidotes, Panacea Bells or Purify.</li>
<li><b>Chests:</b> every region hides chests. Some hold pages from an old knight's diary... they may be worth reading.</li>
<li><b>Endings:</b> there are 5 endings, one of them hidden. Your choices matter.</li>
<li><b>Defeat:</b> you lose half your gold and wake in the village. Save often!</li>
</ul>""",
)

# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def pick(pair, lang):
    return pair[1] if lang == "en" else pair[0]


def ui(key, lang, **params):
    text = pick(UI[key], lang)
    return text.format(**params) if params else text


def stage_name(stage_id, lang):
    s = STAGES[stage_id]
    return s["name_en"] if lang == "en" else s["name"]


def village_name(stage_id, lang):
    s = STAGES[stage_id]
    return s["village_en"] if lang == "en" else s["village"]


def _resolve(key, value, lang):
    """Turn ids inside message params into names in the right language."""
    if key == "item":
        return name_of(ITEMS[value], lang)
    if key == "spell":
        return name_of(SPELLS[value], lang)
    if key == "monster":
        return name_of(MONSTERS[value], lang)
    if key == "skill":
        return name_of(ENEMY_SKILLS[value], lang)
    if key == "stage":
        return stage_name(value, lang)
    if key == "village":
        return village_name(value, lang)
    if key == "story":
        s = STAGES[value]
        return s["story_en"] if lang == "en" else s["story"]
    if key == "element":
        return pick(ELEMENT_NAMES[value], lang)
    if key == "status":
        return pick(STATUS_NAMES[value], lang)
    if key == "stat":
        return pick(STAT_NAMES[value], lang)
    if key == "slot":
        return pick(SLOT_NAMES[value], lang)
    if key == "text_item":
        return desc_of(ITEMS[value], lang)
    if key == "npc":
        return pick(NPCS[value]["name"], lang)
    if key == "line":
        return pick(value, lang) if isinstance(value, (list, tuple)) else value
    return value


def render(entry, lang):
    """entry = [key, params] -> text."""
    key, params = entry[0], (entry[1] if len(entry) > 1 else {})
    resolved = {k: _resolve(k, v, lang) for k, v in params.items()}
    if "text_item" in resolved:
        resolved["text"] = resolved.pop("text_item")
    return pick(MESSAGES[key], lang).format(**resolved)


def render_all(entries, lang, sep=" "):
    return sep.join(render(e, lang) for e in entries or [])


def js_strings(lang):
    """Everything game.js needs, already in the right language."""
    return {
        "ui": {k: pick(v, lang) for k, v in UI.items()},
        "elements": {k: pick(v, lang) for k, v in ELEMENT_NAMES.items()},
        "statuses": {k: pick(v, lang) for k, v in STATUS_NAMES.items()},
        "stats": {k: pick(v, lang) for k, v in STAT_NAMES.items()},
        "slots": {k: pick(v, lang) for k, v in SLOT_NAMES.items()},
        "types": {k: pick(v, lang) for k, v in TYPE_NAMES.items()},
        "kinds": {k: pick(v, lang) for k, v in KIND_NAMES.items()},
        "help": pick(HELP_HTML, lang),
    }
