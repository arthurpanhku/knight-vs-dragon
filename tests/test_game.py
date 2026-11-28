"""
End-to-end tests through the real Flask app (python -m unittest discover tests).
They register a user, play through the API and reach all five endings by
setting up the state directly in SQLite where grinding would take hours.
Written with AI assistance (Claude).
"""

import json
import os
import random
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import app as appmod  # noqa: E402
import engine  # noqa: E402
from gamedata import LORE_PAGES, MONSTERS  # noqa: E402


class GameTest(unittest.TestCase):
    def setUp(self):
        self.db = tempfile.NamedTemporaryFile(suffix=".db", delete=False).name
        appmod.app.config.update(TESTING=True, DATABASE=self.db)
        appmod.init_db(appmod.app)
        self.c = appmod.app.test_client()
        self.c.get("/lang/en")
        self.c.get("/register")
        self.c.post("/register", data=dict(username="arthur", password="password123",
                                           confirmation="password123", csrf_token=self.token()))
        self.c.get("/")
        self.c.post("/new", data=dict(name="Arthur", csrf_token=self.token()))

    def tearDown(self):
        os.unlink(self.db)

    def token(self):
        with self.c.session_transaction() as s:
            return s.get("csrf")

    def post(self, path, body=None):
        return self.c.post(path, json=body or {}, headers={"X-CSRF-Token": self.token()}).get_json()

    def patch(self, fn):
        con = sqlite3.connect(self.db)
        st = json.loads(con.execute("SELECT state FROM games").fetchone()[0])
        fn(st)
        con.execute("UPDATE games SET state = ?", (json.dumps(st),))
        con.commit()
        con.close()

    def win_battle(self):
        """Let a strong knight finish the current battle."""
        for _ in range(200):
            r = self.post("/api/battle", {"action": "attack"})
            if r["state"]["battle"]["over"]:
                break
        self.assertEqual(r["state"]["battle"]["over"], "win")
        return self.post("/api/battle/end")

    def at_dragon(self, st, weapon="dragonbane", pages=False, level=99):
        st.update(stage=8, max_stage=8, x=25, y=11, level=level)
        st["equipment"]["weapon"] = weapon
        st["bonus"] = {"atk": 3000, "def": 3000, "spd": 3000}
        if pages:
            for p in LORE_PAGES:
                st["inventory"][p] = 1
        s = engine.derived_stats(st)
        st["hp"], st["mp"] = s["maxhp"], s["maxmp"]

    # ------------------------------------------------------------------

    def test_language_and_csrf(self):
        r = self.c.get("/api/state").get_json()
        self.assertEqual(r["state"]["stage"]["name"], "Dawn Plains")
        self.assertEqual(self.c.post("/api/move", json={"dir": "up"}).status_code, 400)  # no CSRF token
        self.c.get("/lang/zh")
        r = self.c.get("/api/state").get_json()
        self.assertEqual(r["state"]["stage"]["name"], "晨曦平原")

    def test_weakness_bonus_and_status(self):
        st = engine.new_game("T")
        st["level"] = 30
        engine.start_battle(st, "green_jelly")             # weak to fire & thunder
        b = st["battle"]
        log = []
        hp = b["hp"] = 10 ** 6
        engine._damage_enemy(st, b, 100, "fire", log, random.Random(1), physical=False)
        self.assertEqual(hp - b["hp"], 150)                # +50 %
        self.assertIn(["weak_hit", {}], log)
        engine._damage_enemy(st, b, 100, "ice", log, random.Random(1), physical=False)
        self.assertEqual(hp - 150 - b["hp"], 100)          # neutral
        rng = random.Random(0)
        for _ in range(30):
            engine._damage_enemy(st, b, 1, "thunder", log, rng, physical=False)
        self.assertTrue(any(e[0] == "status_enemy" for e in log))   # stun was inflicted at least once

    def test_enchant_makes_attack_elemental(self):
        st = engine.new_game("T")
        st["inventory"]["flame_oil"] = 1
        engine.start_battle(st, "green_jelly")
        engine.battle_action(st, "item", "flame_oil", random.Random(3))
        self.assertEqual(engine.attack_element(st, st["battle"]), "fire")

    def test_ending_triumph(self):
        self.patch(lambda st: self.at_dragon(st))
        r = self.post("/api/move", {"dir": "right"})
        self.assertEqual(r["event"], "dialog")
        self.assertEqual([o["id"] for o in r["state"]["dialog"]["options"]], ["fight", "accept"])
        self.post("/api/choose", {"option": "fight"})
        r = self.win_battle()
        self.assertEqual(r["state"]["dialog"]["id"], "dragon_defeated")
        r = self.post("/api/choose", {"option": "strike"})
        self.assertEqual(r["ending"]["id"], "triumph")

    def test_ending_cycle_with_holy_sword(self):
        self.patch(lambda st: self.at_dragon(st, weapon="hero_sword"))
        self.post("/api/move", {"dir": "right"})
        self.post("/api/choose", {"option": "fight"})
        self.win_battle()
        r = self.post("/api/choose", {"option": "strike"})
        self.assertEqual(r["ending"]["id"], "cycle")

    def test_ending_truce(self):
        self.patch(lambda st: self.at_dragon(st))
        self.post("/api/move", {"dir": "right"})
        self.post("/api/choose", {"option": "fight"})
        self.win_battle()
        r = self.post("/api/choose", {"option": "spare"})
        self.assertEqual(r["ending"]["id"], "truce")

    def test_ending_dark_knight(self):
        self.patch(lambda st: self.at_dragon(st))
        self.post("/api/move", {"dir": "right"})
        r = self.post("/api/choose", {"option": "accept"})
        self.assertEqual(r["ending"]["id"], "dark")

    def test_listen_needs_all_pages(self):
        self.patch(lambda st: self.at_dragon(st))
        self.post("/api/move", {"dir": "right"})
        r = self.post("/api/choose", {"option": "listen"})
        self.assertIn("error", r)

    def test_hidden_true_ending(self):
        self.patch(lambda st: self.at_dragon(st, pages=True))
        r = self.post("/api/move", {"dir": "right"})
        self.assertIn("listen", [o["id"] for o in r["state"]["dialog"]["options"]])
        r = self.post("/api/choose", {"option": "listen"})
        self.assertEqual(r["state"]["dialog"]["id"], "dragon_truth")
        r = self.post("/api/choose", {"option": "go"})
        self.assertTrue(any(i["id"] == "dragon_heart" for i in r["state"]["inventory"]))
        # back to Dawnhold, next to the Elder at (6, 6)
        self.patch(lambda st: st.update(stage=1, x=6, y=7))
        r = self.post("/api/move", {"dir": "up"})
        self.assertEqual(r["state"]["dialog"]["id"], "elder_reveal")
        r = self.post("/api/choose", {"option": "fight"})
        self.assertEqual(r["state"]["battle"]["monster"], "elder_true")
        r = self.win_battle()
        self.assertEqual(r["ending"]["id"], "true")
        page = self.c.get("/").get_data(as_text=True)
        self.assertIn("The Cycle Broken", page)

    def test_save_and_load(self):
        r = self.post("/api/save", {"slot": 2})
        self.assertEqual(r["saves"][1]["slot"], 2)
        self.assertFalse(r["saves"][1].get("empty"))
        self.assertIn("error", self.post("/api/save", {"slot": 9}))
        r = self.post("/api/load", {"slot": 2})
        self.assertEqual(r["state"]["name"], "Arthur")

    def test_every_monster_has_valid_data(self):
        for mid, m in MONSTERS.items():
            for e in m.get("weak", []) + m.get("resist", []):
                self.assertIn(e, engine.ELEMENTS, mid)
            self.assertTrue(m.get("name_en"), mid)


if __name__ == "__main__":
    unittest.main()
