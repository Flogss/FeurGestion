"""La base : montée de version sans rien perdre, écritures en même temps, sauvegarde et restauration."""

import asyncio
import os
import sqlite3
import tempfile
from collections import Counter

from aiogram.types import User

from feurbot.db import WRITING_CAP, Database

ALICE, BOB = (User(id=number, is_bot=False, first_name=name) for number, name in ((9_000_001, "Alice"), (9_000_002, "Bob")))


async def fresh(prepare=None):
    path = os.path.join(tempfile.mkdtemp(), "essai.db")
    if prepare:
        connection = sqlite3.connect(path)
        connection.executescript(prepare)
        connection.close()
    db = Database(path)
    await db.connect()
    return db


async def test_ecritures_simultanees(w):
    """Des centaines de messages au même instant : aucun ne fait échouer l'enregistrement d'un autre, et le compte est juste."""
    db = await fresh()
    try:
        await db.track_user(ALICE, active=False)
        jobs = []
        for i in range(150):
            jobs += [db.bump(ALICE.id, "feur"), db.count_use("/top"), db.catch(ALICE.id, "rire"), db.track_user(ALICE, active=True),
                     db.set_setting("essai", i), db.add_chat_line(ALICE.id, "Alice", "salut", i), db.react_to(i, 1, 1), db.add_feur(ALICE.id),
                     db.save_flocko(ALICE.id, 50, 3600), db.board("semaine", 0, 5), db.record(ALICE.id)]
        failures = Counter(repr(result) for result in await asyncio.gather(*jobs, return_exceptions=True) if isinstance(result, Exception))
        assert not failures, failures
        assert await db.bumped(ALICE.id, "feur") == 150 and (await db.uses(1))["/top"] == 150 and (await db.owned(ALICE.id))["rire"] == 150
        person = await db.get_user(ALICE.id)
        assert person["message_count"] == 150 and person["points"] == WRITING_CAP, "150 messages, 20 points : écrire pour rien ne paie pas"
        assert (await db.get_flocko(ALICE.id))["rolls"] == 1
    finally:
        await db.close()


# Les tables d'avant la V3, telles qu'elles existent en ligne
V2 = """
CREATE TABLE users (user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, last_name TEXT, is_bot INTEGER NOT NULL DEFAULT 0,
    first_seen INTEGER NOT NULL, last_seen INTEGER, message_count INTEGER NOT NULL DEFAULT 0);
CREATE TABLE actions (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at INTEGER NOT NULL, action TEXT NOT NULL, user_id INTEGER NOT NULL,
    admin_id INTEGER, reason TEXT, duration INTEGER, until INTEGER);
CREATE TABLE activity (user_id INTEGER NOT NULL, day TEXT NOT NULL, count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (user_id, day));
CREATE TABLE chat_log (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, name TEXT NOT NULL, text TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT INTO users VALUES (9000001, 'alice', 'Alice', NULL, 0, 1000, 2000, 1234), (9000002, NULL, 'Bob', NULL, 0, 1000, 2000, 3);
INSERT INTO actions VALUES (1, 1000, 'ban', 9000002, 1, 'spam', NULL, NULL);
INSERT INTO activity VALUES (9000001, '2026-12-01', 300), (9000001, '2026-12-02', 7);
INSERT INTO chat_log VALUES (1, 9000001, 'Alice', 'salut', 1000);
INSERT INTO settings VALUES ('feur', 'true'), ('antiflood', '"strict"');
"""


async def test_montee_de_version(w):
    """Une base de la V2 : tout est repris, et la relancer une seconde fois ne change plus rien."""
    db = await fresh(V2)
    try:
        for _ in range(2):
            alice = await db.get_user(ALICE.id)
            assert alice["points"] == alice["message_count"] == 1234, "les anciens messages valent des points : personne ne perd son titre"
            assert await db.bumped(ALICE.id, "points", 3650) == WRITING_CAP + 7
            assert (await db.last_action(BOB.id, "ban"))["reason"] == "spam" and (await db.last_action(BOB.id, "ban"))["proof"] is None
            assert (await db.chat_lines())[0]["text"] == "salut" and await db.get_setting("antiflood") == "strict"
            await db.close()
            db = Database(db.path)
            await db.connect()
        await db.track_user(ALICE, active=True)
        assert db.points_of(ALICE.id) == 1235
        assert not await db.reach_title(ALICE.id, "Légende"), "le titre d'avant la V3 est noté, pas annoncé"
    finally:
        await db.close()


async def test_restauration_ancienne(w):
    """Une sauvegarde de la V2 restaurée dans la V3 reçoit les colonnes manquantes."""
    old = await fresh()
    path = os.path.join(tempfile.mkdtemp(), "vieille.db")
    connection = sqlite3.connect(path)
    connection.executescript(V2)
    connection.close()
    try:
        await old.track_user(BOB, active=True)
        await old.replace_with(path)
        assert (await old.get_user(ALICE.id))["points"] == 1234 and old.points_of(BOB.id) is None
        await old.track_user(BOB, active=True)
        assert (await old.get_user(BOB.id))["message_count"] == 4
    finally:
        await old.close()


async def test_series_de_codes(w):
    db = await fresh()
    try:
        assert await db.code_streak(ALICE.id) == 0
        for back in (1, 2, 4):
            await db.save_code(ALICE.id, db.today(-back), ["x"], True)
        assert await db.code_streak(ALICE.id) == 2, "celui d'aujourd'hui reste à faire : la série tient"
        await db.save_code(ALICE.id, db.today(), ["x"], False)
        assert await db.code_streak(ALICE.id) == 2
        await db.save_code(ALICE.id, db.today(), ["x", "y"], True)
        assert await db.code_streak(ALICE.id) == 3 and await db.code_of(ALICE.id, db.today()) == (["x", "y"], True)
    finally:
        await db.close()


async def test_souvenirs_en_base(w):
    db = await fresh()
    try:
        await db.add_chat_line(ALICE.id, "Alice", "phrase culte", 77, None)
        assert (await db.react_to(77, 1, 1))["reactions"] == 1 and (await db.react_to(77, 1, -5))["reactions"] == 0
        assert await db.react_to(404, 1, 1) is None
        for score in (3, 6, 4):
            await db.remember("moment", "phrase culte", score, ALICE.id, "Alice", 77)
        assert [row["score"] for row in await db.souvenirs()] == [6], "le même message ne se garde qu'une fois, à son meilleur score"
        await db.remember("blague", "les pâtes de Bob")
        assert len(await db.souvenirs()) == 2 and len(await db.souvenirs("moment")) == 1 and len(await db.souvenirs(user_id=ALICE.id)) == 1
        await db.erase_memory(ALICE.id)
        assert [row["kind"] for row in await db.souvenirs()] == ["blague"] and not await db.chat_lines()
        await db.conn.execute("UPDATE souvenirs SET at = at - 91 * 86400")
        await db.forget_souvenirs(90)
        assert not await db.souvenirs()
    finally:
        await db.close()
