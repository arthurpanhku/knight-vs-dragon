-- Database schema for 骑士vs魔龙 (Knight vs Dragon). Created automatically on first run (see app.py).

CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    hash        TEXT    NOT NULL,
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- The adventure currently in progress (one per user). Updated on every action.
CREATE TABLE IF NOT EXISTS games (
    user_id     INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    state       TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Three manual save slots per user. Summary columns let the save list
-- render without parsing every JSON state.
CREATE TABLE IF NOT EXISTS saves (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    slot        INTEGER NOT NULL CHECK (slot BETWEEN 1 AND 3),
    hero_name   TEXT    NOT NULL,
    level       INTEGER NOT NULL,
    stage       INTEGER NOT NULL,
    state       TEXT    NOT NULL,
    saved_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, slot)
);

-- Endings are unlocked per account (not per save), like an achievement gallery.
CREATE TABLE IF NOT EXISTS endings (
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    ending      TEXT    NOT NULL,
    hero_name   TEXT    NOT NULL,
    level       INTEGER NOT NULL,
    achieved_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, ending)
);
