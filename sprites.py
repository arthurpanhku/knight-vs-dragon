"""
Original pixel-art sprites, generated as SVG.

Each body type is a 16x16 hand-drawn template. Monsters share templates but
get their own palette from monsters.json, so 40 monsters need only 10
drawings. Served by the /sprite/<id>.svg route and cached by the browser.

Template legend:
  .  transparent       o  outline           a  main colour
  b  shade / second    c  accent            e  eye white / glow
  p  pupil             w  metal / weapon    k  gold (crowns, trim)

Templates: blob, bat, beast, humanoid, plant, golem, dragon, spirit, insect,
demon, knight (the hero), mage and villager.

Pixel templates drawn with AI assistance (Claude); palettes chosen by the author.
"""

TEMPLATES = {
    "blob": [
        "................",
        "................",
        "................",
        "......oooo......",
        "....ooaaaaoo....",
        "...oaacaaaaao...",
        "..oacccaaaaaao..",
        "..oaccaaaaaaao..",
        ".oaaeepaaeepaao.",
        ".oaaeppaaeppaao.",
        ".oaaaaaaaaaaaao.",
        ".oaaaaaoooaaaao.",
        ".obaaaaaaaaaabo.",
        "..obbaaaaaabbo..",
        "...oobbbbbboo...",
        ".....oooooo.....",
    ],
    "bat": [
        "................",
        "................",
        ".o.....oo.....o.",
        ".oo...oaao...oo.",
        ".oao..oaao..oao.",
        ".oaao.oaao.oaao.",
        ".oaaaoaaaaoaaao.",
        ".oaaaaaaaaaaaao.",
        ".obaaaeaaeaaabo.",
        "..obaapaapaabo..",
        "..obbaaaaaabbo..",
        "...oo.awwa.oo...",
        "......occo......",
        ".......oo.......",
        "................",
        "................",
    ],
    "beast": [
        "................",
        "................",
        "..oo.oo.........",
        ".oaaoaao........",
        ".oaaaaaaoooooo..",
        "oaepaaaaaaaaaao.",
        "oaaaaaaaaaaaaaao",
        "occwaaaaaaaaaaao",
        ".obbaaaaaaaaaaao",
        "..oooaaaaaaaaaao",
        "....oaaaaaaaaao.",
        "....oaboooobao..",
        "....oabo..oabo..",
        "....oabo..oabo..",
        "....oooo..oooo..",
        "................",
    ],
    "humanoid": [
        ".....oooooo.....",
        "....oaaaaaao....",
        "....oaepaepo....",
        "....oaaaaaao....",
        ".....oabbao.....",
        "....occccccoo.w.",
        "...occcccccco.w.",
        "..oaocccccco.ow.",
        "..oa.occcco.oao.",
        "..oo.okkkko..o..",
        ".....obbbbo.....",
        ".....ob..bo.....",
        ".....ob..bo.....",
        ".....ob..bo.....",
        "....oob..boo....",
        "....ooo..ooo....",
    ],
    "plant": [
        "................",
        ".....oooooo.....",
        "...ooaacaaaoo...",
        "..oaacaaaacaao..",
        ".oaaaaaacaaaaao.",
        ".oacaaaaaaaacao.",
        ".oooooooooooooo.",
        "....obbbbbbo....",
        "....obepbepo....",
        "....obbbbbbo....",
        "....obboobbo....",
        "....obbbbbbo....",
        "...oobbbbbboo...",
        "..obo.obbo.obo..",
        "..oo..oooo..oo..",
        "................",
    ],
    "golem": [
        "................",
        "....oooooooo....",
        "...obbbbbbbbo...",
        "...obeebbeebo...",
        "...obeebbeebo...",
        "...obbbbbbbbo...",
        ".oooobboobboooo.",
        "oaaaoobbbbooaaao",
        "oaaaaaaccaaaaaao",
        "oaaoaaaccaaaoaao",
        "oaaooaaaaaaooaao",
        "oaao.aaaaaa.oaao",
        ".oo.oaaooaao.oo.",
        "....oaao.oaao...",
        "...oaaao.oaaao..",
        "...ooooo.ooooo..",
    ],
    "dragon": [
        ".oo.............",
        ".oao..oo........",
        "..oaooaao.....o.",
        "..oaaaaaao...oco",
        ".oaepaaaaao.occo",
        "oaaaaaaaaaooccco",
        "owwaaoaaaaocccco",
        ".oooooaaaaaoccco",
        ".....oaaaaaaaoo.",
        "...ooaabbbaaaao.",
        "..oaaobbbbbaaao.",
        "..oaaobbbbbaao..",
        "...oooaabaaaao..",
        ".....oaaooaaoo..",
        "....oaao.oaao...",
        "....oooo.oooo...",
    ],
    "spirit": [
        "................",
        ".....oooooo.....",
        "....oaaaaaao....",
        "...oaaccaaaao...",
        "...oaeeaaeeao...",
        "...oaepaaepao...",
        "...oaaaaaaaao...",
        "...oaaaoooaao...",
        "..oaaaaaaaaaao..",
        "..obaaaaaaaabo..",
        ".obaaaaaaaaaabo.",
        ".obbaaaaaaaabbo.",
        ".obbbaaaaaabbbo.",
        ".obobboaobbobbo.",
        ".oo.oo.oo.oo.oo.",
        "................",
    ],
    "insect": [
        "................",
        "................",
        "..o..........o..",
        "...o..oooo..o...",
        "....ooaaaaoo....",
        ".oooaacaacaaooo.",
        "o..oaepaaepao..o",
        "..ooaaaaaaaaoo..",
        ".o.oaaaaaaaao.o.",
        "o..oaabbbbaao..o",
        "..o.oaccccao.o..",
        ".o...oaaaao...o.",
        "......obbo......",
        ".......oo.......",
        "................",
        "................",
    ],
    "demon": [
        ".o............o.",
        ".oo..oooooo..oo.",
        "..ooaaaaaaaaoo..",
        "....oaeaaeao....",
        "....oapaapao....",
        "....oaaccaao....",
        "..oooobbbboooo..",
        ".obbocccccccobbo",
        "obbbocckkkccobbo",
        "obbboccccccoobbo",
        "obbo.occccco.obo",
        "obbo.okkkkko.obo",
        "obbo.occccco.obo",
        ".oo..occ.cco..o.",
        ".....obb.bbo....",
        ".....ooo.ooo....",
    ],
    "knight": [
        "......oo........",
        ".....obbo.......",
        "....oowwoo......",
        "...owwwwwwo.....",
        "..owwwwwwwwo..o.",
        "..owoooooowo.owo",
        "..owaepaepwo.owo",
        "...owaaaawo..owo",
        "..oobwwwwboo.owo",
        ".obbccckcccbo.ko",
        ".obbcckkkccbokko",
        ".obocccccccoo.o.",
        "..o.okkkkko.....",
        "....owwowwo.....",
        "...owwo.owwo....",
        "...oooo.oooo....",
    ],
    "mage": [
        "......oooo....o.",
        ".....occcco..oko",
        "....occcccco.oko",
        "...occcccccco.w.",
        "...ocoaaaaoco.w.",
        "...ocaepaepco.w.",
        "...ocaaaaaaco.w.",
        "...ocoeeeeoco.w.",
        "..occoeeeeocc.w.",
        ".occcboeeobccoa.",
        ".occbbbbbbbbcoa.",
        ".ooobbbkkbbbooo.",
        "...obbbkkbbbo...",
        "...obbbbbbbbo...",
        "..obbbbbbbbbbo..",
        "..oooooooooooo..",
    ],
    "villager": [
        "................",
        ".....oooooo.....",
        "....obbbbbbo....",
        "....obaaaabo....",
        "....oaepepao....",
        "....oaaaaaao....",
        ".....oaaaao.....",
        "....occcccco....",
        "...occcccccco...",
        "...oaocccccoao..",
        "...oaocccccoao..",
        "...oo.okkkko.oo.",
        ".....occcco.....",
        ".....ob..bo.....",
        ".....ob..bo.....",
        "....ooo..ooo....",
    ],
}

FIXED = {"o": "#1b1530", "e": "#ffffff", "p": "#111111", "w": "#c9d1dc", "k": "#f4c430"}
HERO_PALETTE = ["#f2c9a0", "#c0392b", "#2f6fd6"]   # skin, plume, tabard

# One villager per village (stage 1 is the Elder, drawn with the mage template)
NPC_LOOKS = {
    1: ("mage", ["#f2c9a0", "#6b4a2b", "#e8e0c8"]),
    2: ("villager", ["#f2c9a0", "#6b3e1f", "#4f8a2a"]),
    3: ("villager", ["#e0b088", "#2b2b2b", "#7a6a5a"]),
    4: ("villager", ["#c98b5c", "#f4f4f4", "#d4a017"]),
    5: ("villager", ["#f2c9a0", "#d9a75f", "#3a7bbf"]),
    6: ("villager", ["#e8d0b0", "#9a9a90", "#5a2a6e"]),
    7: ("villager", ["#d8a07a", "#4a4a4a", "#8f2c14"]),
    8: ("villager", ["#f2c9a0", "#c0392b", "#2e8b57"]),
}


def render_svg(template, palette, boss=False):
    colours = dict(FIXED)
    colours.update({"a": palette[0], "b": palette[1], "c": palette[2]})
    if boss:
        colours["e"] = "#ffeb3b"           # bosses get glowing eyes
    rows = TEMPLATES[template]
    rects = []
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch == ".":
                x += 1
                continue
            run = 1                          # merge horizontal runs -> smaller SVG
            while x + run < len(row) and row[x + run] == ch:
                run += 1
            rects.append(f'<rect x="{x}" y="{y}" width="{run}" height="1" fill="{colours[ch]}"/>')
            x += run
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" '
            'shape-rendering="crispEdges">' + "".join(rects) + "</svg>")


def monster_svg(monster):
    return render_svg(monster["template"], monster["palette"], monster.get("boss", False))


def hero_svg():
    return render_svg("knight", HERO_PALETTE)


def npc_svg(stage_id):
    template, palette = NPC_LOOKS[stage_id]
    return render_svg(template, palette)


if __name__ == "__main__":
    for name, rows in TEMPLATES.items():
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), name
    print("all templates are 16x16")
