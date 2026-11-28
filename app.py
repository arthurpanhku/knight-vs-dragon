"""
骑士vs魔龙 (Knight vs Dragon) – a browser RPG built with Flask + SQLite for CS50x.

Routes are split in two:
  * HTML pages: register / login / logout / language / title screen / game page
  * JSON API (/api/...): every in-game action. Each call loads the game state
    from SQLite, lets engine.py apply the action, writes the state back and
    returns what the browser should draw, in the player's language.

Written with AI assistance (Claude); reviewed, tested and extended by the author.
"""

import json
import os
import re
import secrets
import sqlite3

from flask import Flask, Response, abort, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import engine
import i18n
import sprites
from gamedata import MONSTERS, STAGES
from helpers import check_csrf, close_db, csrf_token, get_db, init_db, login_required

app = Flask(__name__)


def _secret_key():
    """Keep sessions valid across restarts without committing a secret to git."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = os.path.join(app.root_path, ".secret_key")
    if not os.path.exists(path):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # readable by the owner only
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()


app.config.update(
    SECRET_KEY=_secret_key(),
    DATABASE=os.path.join(app.root_path, "knight.db"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    TEMPLATES_AUTO_RELOAD=True,
)
app.teardown_appcontext(close_db)
init_db(app)

USERNAME_RE = re.compile(r"^[\w一-鿿]{3,20}$")


# --------------------------------------------------------------------------
# Language
# --------------------------------------------------------------------------

def get_lang():
    lang = session.get("lang")
    if lang in i18n.LANGS:
        return lang
    return request.accept_languages.best_match(["zh", "en"], default=i18n.DEFAULT_LANG) or i18n.DEFAULT_LANG


@app.context_processor
def inject_globals():
    lang = get_lang()
    return {
        "lang": lang,
        "t": lambda key, **kw: i18n.ui(key, lang, **kw),
        "csrf_token": csrf_token,
        "stage_label": lambda sid: i18n.stage_name(int(sid), lang),
    }


@app.route("/lang/<code>")
def set_lang(code):
    if code in i18n.LANGS:
        session["lang"] = code
    nxt = request.args.get("next", "/")
    if not nxt.startswith("/") or nxt.startswith("//"):   # no open redirects
        nxt = "/"
    return redirect(nxt)


@app.before_request
def protect_posts():
    check_csrf()


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


# --------------------------------------------------------------------------
# Game-state persistence
# --------------------------------------------------------------------------

def load_state(user_id):
    row = get_db().execute("SELECT state FROM games WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        return None
    state = json.loads(row["state"])
    return state if state.get("version") == 2 else None


def store_state(user_id, state):
    db = get_db()
    db.execute(
        "INSERT INTO games (user_id, state, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
        "ON CONFLICT(user_id) DO UPDATE SET state = excluded.state, updated_at = CURRENT_TIMESTAMP",
        (user_id, json.dumps(state, ensure_ascii=False)),
    )
    db.commit()


def list_saves(user_id):
    rows = get_db().execute(
        "SELECT slot, hero_name, level, stage, saved_at FROM saves WHERE user_id = ? ORDER BY slot",
        (user_id,),
    ).fetchall()
    lang = get_lang()
    by_slot = {}
    for r in rows:
        d = dict(r)
        d["stage_name"] = i18n.stage_name(d["stage"], lang)
        by_slot[r["slot"]] = d
    return [by_slot.get(slot, {"slot": slot, "empty": True}) for slot in (1, 2, 3)]


def list_endings(user_id):
    rows = get_db().execute("SELECT ending, hero_name, level, achieved_at FROM endings WHERE user_id = ?",
                            (user_id,)).fetchall()
    got = {r["ending"]: dict(r) for r in rows}
    lang = get_lang()
    out = []
    for eid in i18n.ENDING_ORDER:
        view = engine.ending_view(eid, lang)
        view["unlocked"] = eid in got
        view.update(got.get(eid, {}))
        out.append(view)
    return out


def record_ending(user_id, state, ending):
    db = get_db()
    db.execute("INSERT OR IGNORE INTO endings (user_id, ending, hero_name, level) VALUES (?, ?, ?, ?)",
               (user_id, ending, state["name"], state["level"]))
    db.commit()


def parse_slot(value):
    try:
        slot = int(value)
    except (TypeError, ValueError):
        abort(400, i18n.render(["err_slot"], get_lang()))
    if slot not in (1, 2, 3):
        abort(400, i18n.render(["err_slot"], get_lang()))
    return slot


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------

@app.route("/")
def index():
    if session.get("user_id") is None:
        return render_template("index.html")
    uid = session["user_id"]
    state = load_state(uid)
    current = engine.save_summary(state) if state else None
    endings = list_endings(uid)
    return render_template("title.html", current=current, saves=list_saves(uid), endings=endings,
                           found=sum(e["unlocked"] for e in endings))


@app.route("/register", methods=["GET", "POST"])
def register():
    lang = get_lang()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirmation", "")
        if not USERNAME_RE.match(username):
            flash(i18n.ui("flash_username", lang))
        elif len(password) < 8:
            flash(i18n.ui("flash_pw_short", lang))
        elif password != confirm:
            flash(i18n.ui("flash_pw_match", lang))
        else:
            db = get_db()
            try:
                cur = db.execute("INSERT INTO users (username, hash) VALUES (?, ?)",
                                 (username, generate_password_hash(password)))
                db.commit()
            except sqlite3.IntegrityError:
                flash(i18n.ui("flash_taken", lang))
                return render_template("register.html"), 400
            session.clear()
            session["user_id"] = cur.lastrowid
            session["username"] = username
            session["lang"] = lang
            flash(i18n.ui("flash_welcome", lang))
            return redirect(url_for("index"))
        return render_template("register.html"), 400
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        lang = get_lang()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        row = get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if row is None or not check_password_hash(row["hash"], password):
            flash(i18n.ui("flash_bad_login", lang))
            return render_template("login.html"), 403
        session.clear()                      # new session -> prevents session fixation
        session["user_id"] = row["id"]
        session["username"] = row["username"]
        session["lang"] = lang
        return redirect(url_for("index"))
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    lang = get_lang()
    session.clear()
    session["lang"] = lang
    return redirect(url_for("index"))


@app.route("/new", methods=["POST"])
@login_required
def new():
    name = request.form.get("name", "").strip()[:12] or i18n.ui("default_name", get_lang())
    store_state(session["user_id"], engine.new_game(name))
    return redirect(url_for("game"))


@app.route("/continue", methods=["POST"])
@login_required
def resume():
    if not load_state(session["user_id"]):
        flash(i18n.render(["err_no_game"], get_lang()))
        return redirect(url_for("index"))
    return redirect(url_for("game"))


@app.route("/load", methods=["POST"])
@login_required
def load_slot_page():
    slot = parse_slot(request.form.get("slot"))
    row = get_db().execute("SELECT state FROM saves WHERE user_id = ? AND slot = ?",
                           (session["user_id"], slot)).fetchone()
    if not row:
        flash(i18n.render(["err_empty_slot"], get_lang()))
        return redirect(url_for("index"))
    store_state(session["user_id"], json.loads(row["state"]))
    return redirect(url_for("game"))


@app.route("/delete", methods=["POST"])
@login_required
def delete_slot():
    slot = parse_slot(request.form.get("slot"))
    db = get_db()
    db.execute("DELETE FROM saves WHERE user_id = ? AND slot = ?", (session["user_id"], slot))
    db.commit()
    flash(i18n.ui("deleted", get_lang(), slot=slot))
    return redirect(url_for("index"))


@app.route("/game")
@login_required
def game():
    if not load_state(session["user_id"]):
        return redirect(url_for("index"))
    return render_template("game.html", strings=i18n.js_strings(get_lang()))


@app.route("/sprite/<sprite_id>.svg")
def sprite(sprite_id):
    if sprite_id == "hero":
        svg = sprites.hero_svg()
    elif sprite_id in MONSTERS:
        svg = sprites.monster_svg(MONSTERS[sprite_id])
    elif sprite_id.startswith("npc_") and sprite_id[4:].isdigit() and int(sprite_id[4:]) in STAGES:
        svg = sprites.npc_svg(int(sprite_id[4:]))
    else:
        abort(404)
    resp = Response(svg, mimetype="image/svg+xml")
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


@app.errorhandler(400)
@app.errorhandler(404)
def http_error(err):
    if request.path.startswith("/api/"):
        return jsonify(error=str(err.description)), err.code
    return render_template("error.html", code=err.code, message=err.description), err.code


# --------------------------------------------------------------------------
# JSON API
# --------------------------------------------------------------------------

def game_action(fn):
    """Load state -> run fn(state, data) -> save -> return the player's view."""
    lang = get_lang()
    uid = session["user_id"]
    state = load_state(uid)
    if state is None:
        return jsonify(error=i18n.render(["err_no_game"], lang)), 404
    data = request.get_json(silent=True) or {}
    try:
        extra = fn(state, data) or {}
    except engine.GameError as e:
        # the state is NOT saved, so a rejected action changes nothing
        return jsonify(error=i18n.render([e.key, e.params], lang), state=engine.public_state(state, lang)), 400
    except (KeyError, TypeError, ValueError):
        return jsonify(error=i18n.render(["err_bad_request"], lang)), 400
    ending = state.get("pending_ending")
    if ending:
        record_ending(uid, state, ending)
        state["pending_ending"] = None
        extra["ending"] = engine.ending_view(ending, lang)
    store_state(uid, state)
    return jsonify(state=engine.public_state(state, lang), **extra)


@app.route("/api/state")
@login_required
def api_state():
    return game_action(lambda s, d: None)


@app.route("/api/move", methods=["POST"])
@login_required
def api_move():
    return game_action(lambda s, d: engine.move(s, d.get("dir")))


@app.route("/api/battle", methods=["POST"])
@login_required
def api_battle():
    def act(s, d):
        engine.battle_action(s, d.get("action"), d.get("target"))
        return {"log": engine.public_state(s, get_lang())["battle"]["log"]}
    return game_action(act)


@app.route("/api/battle/end", methods=["POST"])
@login_required
def api_battle_end():
    return game_action(lambda s, d: engine.end_battle(s))


@app.route("/api/choose", methods=["POST"])
@login_required
def api_choose():
    return game_action(lambda s, d: engine.choose(s, d.get("option")))


@app.route("/api/buy", methods=["POST"])
@login_required
def api_buy():
    return game_action(lambda s, d: engine.buy(s, d["item"], d.get("qty", 1)))


@app.route("/api/sell", methods=["POST"])
@login_required
def api_sell():
    return game_action(lambda s, d: engine.sell(s, d["item"], d.get("qty", 1)))


@app.route("/api/inn", methods=["POST"])
@login_required
def api_inn():
    return game_action(lambda s, d: engine.rest_at_inn(s))


@app.route("/api/equip", methods=["POST"])
@login_required
def api_equip():
    return game_action(lambda s, d: engine.equip(s, d["item"]))


@app.route("/api/unequip", methods=["POST"])
@login_required
def api_unequip():
    return game_action(lambda s, d: engine.unequip(s, d["slot"]))


@app.route("/api/use", methods=["POST"])
@login_required
def api_use():
    return game_action(lambda s, d: engine.use_item_field(s, d["item"]))


@app.route("/api/cast", methods=["POST"])
@login_required
def api_cast():
    return game_action(lambda s, d: engine.cast_field(s, d["spell"]))


@app.route("/api/saves")
@login_required
def api_saves():
    return jsonify(saves=list_saves(session["user_id"]))


@app.route("/api/save", methods=["POST"])
@login_required
def api_save():
    def do_save(state, data):
        if state["battle"] or state["dialog"]:
            raise engine.GameError("err_save_battle")
        slot = parse_slot(data.get("slot"))
        summary = engine.save_summary(state)
        state["message"] = [engine.msg("saved", n=slot)]
        db = get_db()
        db.execute(
            "INSERT INTO saves (user_id, slot, hero_name, level, stage, state, saved_at) "
            "VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP) "
            "ON CONFLICT(user_id, slot) DO UPDATE SET hero_name = excluded.hero_name, "
            "level = excluded.level, stage = excluded.stage, state = excluded.state, "
            "saved_at = CURRENT_TIMESTAMP",
            (session["user_id"], slot, summary["name"], summary["level"], summary["stage"],
             json.dumps(state, ensure_ascii=False)),
        )
        db.commit()
        return {"saves": list_saves(session["user_id"])}
    return game_action(do_save)


@app.route("/api/load", methods=["POST"])
@login_required
def api_load():
    lang = get_lang()
    data = request.get_json(silent=True) or {}
    slot = parse_slot(data.get("slot"))
    row = get_db().execute("SELECT state FROM saves WHERE user_id = ? AND slot = ?",
                           (session["user_id"], slot)).fetchone()
    if not row:
        return jsonify(error=i18n.render(["err_empty_slot"], lang)), 404
    state = json.loads(row["state"])
    state["message"] = [engine.msg("loaded", n=slot)]
    store_state(session["user_id"], state)
    return jsonify(state=engine.public_state(state, lang))


if __name__ == "__main__":
    app.run(debug=True)
