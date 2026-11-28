"""
Small helpers shared by app.py: database access, login_required and CSRF.
Written with AI assistance (Claude).
"""

import os
import secrets
import sqlite3
from functools import wraps

from flask import abort, current_app, g, redirect, request, session, url_for


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    with app.app_context():
        schema = os.path.join(app.root_path, "schema.sql")
        with open(schema, encoding="utf-8") as f:
            get_db().executescript(f.read())
        get_db().commit()


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("user_id") is None:
            if request.path.startswith("/api/"):
                return {"error": "Please log in. / 请先登录。"}, 401
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def csrf_token():
    """One random token per session, embedded in every form and fetch call."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def check_csrf():
    if request.method != "POST":
        return
    sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
    if not sent or not secrets.compare_digest(sent, session.get("csrf", "")):
        abort(400, "CSRF token missing or invalid")
