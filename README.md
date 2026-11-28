# 骑士vs魔龙 · Knight vs Dragon
#### Video Demo: https://www.youtube.com/watch?v=z01Tixz7abM
#### Description:

Knight vs Dragon (骑士vs魔龙) is a bilingual (Chinese / English) browser RPG written with Python, Flask, SQLite, HTML, CSS and vanilla JavaScript. It is set in the Kingdom of Eldran in an age of sword and sorcery. Every hundred years the Demon Dragon wakes at the edge of the world, and a young knight sets out from the village of Dawnhold to slay it. The player creates an account, names their knight and crosses eight regions (Dawn Plains, Verdant Forest, Gloom Cave, Scorching Desert, Frozen Tundra, Deadmire Swamp, Ashen Volcano and the Dragon's Citadel). Along the way they walk a tile map, talk to villagers, open treasure chests, shop, rest at inns, fight turn-based battles and bosses, level up and learn sword arts and spells. Progress can be saved and loaded in three slots, and the language can be switched at any moment from the top bar.

The knight has HP, MP, Attack, Defense, Spirit (灵力, powers magic and healing), Speed (turn order, dodging, fleeing) and Luck (critical hits, ailment chances, escaping). They start at level 1 with 100 HP and 100 MP. The level cap is 100, HP and MP are capped at 9999 (reached exactly at level 100), and every other stat is uncapped.

**Five elements.** Fire, Ice, Thunder, Venom and Holy. Every monster has its own weaknesses (often more than one) and resistances, and the battle screen shows them. Hitting a weakness deals +50% damage and may inflict the element's ailment: Fire → Burn (damage each turn), Ice → Frozen (loses turns), Thunder → Stun (loses a turn), Venom → Poison (long damage over time) and Holy → Confused (may attack itself). Lullaby and Sleep Powder add Sleep. Bosses suffer shorter ailments, and monsters can inflict ailments on the knight too, so Antidotes, Panacea Bells and the Purify spell matter. The knight has three ways to attack with an element: **skills** (ATK-based sword arts like Flame Slash, and SPI-based spells like Blizzard; the Pentagram Strike automatically uses the foe's weakness), **items** (Fire Bombs, Ice Crystals, Thunder Orbs, Poison Darts, Holy Water), and an **enhanced normal attack**, either by equipping an elemental weapon such as the Flame Blade or Storm Hammer or by coating the blade with a blade oil during a battle.

**Five endings, one hidden** (spoilers). When the knight reaches the Dragon it offers them power. Accepting gives *The Dark Knight*. Fighting and then sparing the Dragon gives *An Uneasy Peace*. Striking the final blow gives *Song of Triumph*, unless the knight is wielding the Skyborn Holy Sword, the "goddess's gift" that the village Elder talks up all game. In that case the sword devours the knight and they become *The New Dragon*. The hidden fifth ending needs the five pages of a previous knight's diary, which are hidden in chests across the regions. With all five, a third option appears: listen to the Dragon. It turns out to be the seventh knight, who kept his mind and has been holding the monsters back. The real villain is Elder Aldric of Dawnhold, who forges the swords and feeds on the endless knight-becomes-dragon cycle. The Dragon gives the knight its heart; back in Dawnhold the Elder drops his mask and becomes the hidden final boss. Defeating him gives *The Cycle Broken*. Endings are recorded per account in an endings gallery on the title screen.

#### How to run

```
pip install -r requirements.txt
flask run
python -m unittest discover tests     # optional: run the test suite
```

Open http://127.0.0.1:5000. The SQLite database (`knight.db`) and a random session secret (`.secret_key`) are created on first run.

#### Files

**app.py** is the Flask application. The HTML routes handle registration, login, logout, the language switch (`/lang/en`, `/lang/zh`), the title screen (continue, new game, save slots, endings gallery) and the game page. The JSON API (`/api/move`, `/api/battle`, `/api/choose`, `/api/buy`, `/api/equip`, `/api/save`, …) is called by the JavaScript client. Every API route goes through `game_action`, which loads the state from SQLite, asks the engine to apply the action, records any ending that was reached, saves the state and returns a view of it in the player's language. If the engine rejects an action, the state is not saved, so a bad request changes nothing. Passwords are hashed, every query is parameterised, every POST needs a per-session CSRF token and the language redirect only accepts local paths.

**engine.py** holds all of the game rules and doesn't depend on Flask: stats, leveling, movement, NPCs, chests, shops, the inn, equipment, the elemental battle system with ailments, story dialogues and endings. It never builds sentences. It records messages as `[key, params]` pairs (for example `["victory", {"monster": "goblin", "exp": 13}]`), which keeps the saved state language-neutral.

**i18n.py** contains every piece of text in both languages: UI labels, battle messages, villager lines, the story dialogues and the five ending texts. `render()` turns a message key into a sentence, resolving ids such as `monster` or `item` into names. Because translation happens when the page asks for it, switching language re-translates even the battle log.

**gamedata.py** loads the JSON data once and defines the five elements, the element → ailment table and the ailment rules. **sprites.py** draws all of the art as SVG from 13 hand-made 16×16 templates (knight, mage, villager, blob, dragon, …). Each of the 41 monsters and 8 villagers picks a template and a palette. **helpers.py** has the database, `login_required` and CSRF helpers. **schema.sql** defines `users`, `games` (the adventure in progress), `saves` (three slots) and `endings` (the gallery).

**data/maps.json** is the single map file with all eight stages: tiles, theme, NPC, encounter rate, monsters, boss, shop and chest contents, with names and stories in both languages. **data/items.json** (81 items, including the diary pages), **data/spells.json** (25 sword arts and spells) and **data/monsters.json** (41 monsters and 19 enemy skills) store everything else bilingually.

**tools/generate_maps.py** builds `maps.json`: open regions come from smoothed random noise with a carved road, and the cave and citadel are mazes. A BFS checks that every chest, shop, inn and NPC is reachable and that the exit can only be reached through the boss. **tools/balance_sim.py** is a bot that plays the whole game with the real engine, choosing weakness attacks, and reports the level reached at each boss. It currently beats the Dragon around level 68 and the hidden Elder around level 80. **tests/test_game.py** drives the Flask API to check CSRF, language switching, the +50% weakness rule, blade oils, saving and loading, and all five endings.

**static/game.js** renders the map, battles (weakness, resistance and ailment chips; ★ marks attacks that hit a weakness), the story dialogue box, menus and the ending screen. **static/tiles.js** draws every tile procedurally with a palette per region, and **static/style.css** gives the retro JRPG look. **templates/** holds the Jinja pages.

#### Design decisions

The server is authoritative: the browser only sends intentions ("move left", "use Flame Oil") and Python decides what happens, so nobody can give themselves 9999 HP from the console. The state is one JSON document per user because it is always read and written whole, which also makes a save slot a simple row copy.

Storing message keys instead of finished sentences was the key decision for bilingual support. The alternative, translating text inside the engine, would have frozen old messages in whichever language was active when they were created.

Ailments that skip turns count down on the afflicted side's own turn, while damage-over-time ticks at the end of each round. Without this, a stun applied by a slower knight would wear off before the monster ever lost a turn. Monster stats are derived from level and five multipliers, and balance was tuned with the simulator rather than by hand. The hidden ending is gated on clues the player can find in chests, in villager dialogue and in the Elder's changing lines, so it can be discovered without a guide.

#### Use of AI tools

As permitted by the CS50 final-project rules, I used an AI assistant (Claude by Anthropic) while building this project, for help drafting code, data, story text, translations and pixel-art templates. Each file it helped with says so at the top. I reviewed, tested and adjusted the code, story and balance myself.
