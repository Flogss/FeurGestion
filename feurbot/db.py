import asyncio
import json
import os
import sqlite3
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import aiosqlite
from aiogram.types import User

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY,
    username      TEXT,
    first_name    TEXT,
    last_name     TEXT,
    is_bot        INTEGER NOT NULL DEFAULT 0,
    first_seen    INTEGER NOT NULL,
    last_seen     INTEGER,
    message_count INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username COLLATE NOCASE);

-- Chaque pseudo / nom différent vu pour un utilisateur
CREATE TABLE IF NOT EXISTS name_history (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER NOT NULL,
    username  TEXT,
    full_name TEXT,
    seen_at   INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_names_user ON name_history(user_id, seen_at);

-- Journal : sanctions (ban, unban, mute, unmute, kick) et mouvements (join, leave)
CREATE TABLE IF NOT EXISTS actions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at INTEGER NOT NULL,
    action     TEXT NOT NULL,
    user_id    INTEGER NOT NULL,
    admin_id   INTEGER,
    reason     TEXT,
    duration   INTEGER,
    until      INTEGER
);
CREATE INDEX IF NOT EXISTS idx_actions_user ON actions(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_actions_time ON actions(created_at);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS warns (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    admin_id   INTEGER,
    reason     TEXT,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_warns_user ON warns(user_id);

-- Notes (#nom)
CREATE TABLE IF NOT EXISTS snippets (
    kind       TEXT NOT NULL,
    name       TEXT NOT NULL COLLATE NOCASE,
    text       TEXT,
    media_type TEXT,
    file_id    TEXT,
    created_by INTEGER,
    created_at INTEGER NOT NULL,
    PRIMARY KEY (kind, name)
);

-- Nombre de « quoi » dits par personne
CREATE TABLE IF NOT EXISTS feur_stats (
    user_id INTEGER PRIMARY KEY,
    count   INTEGER NOT NULL DEFAULT 0
);

-- Messages par personne et par jour (pour /top)
CREATE TABLE IF NOT EXISTS activity (
    user_id INTEGER NOT NULL,
    day     TEXT NOT NULL,
    count   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);

-- /flocko : dernier tirage et meilleur score de chacun (le classement ne se remet jamais à zéro)
CREATE TABLE IF NOT EXISTS flocko (
    user_id INTEGER PRIMARY KEY,
    last    INTEGER NOT NULL,
    last_at INTEGER NOT NULL,
    best    INTEGER NOT NULL,
    best_at INTEGER NOT NULL,
    rolls   INTEGER NOT NULL DEFAULT 0
);

-- Extraits Deezer déjà envoyés à Telegram avec leur pochette (réutilisables tout de suite)
CREATE TABLE IF NOT EXISTS deezer_audio (
    track_id INTEGER PRIMARY KEY,
    file_id  TEXT NOT NULL
);

-- Messages du groupe, gardés 48 h pour le résumé, /quoi et le contexte de l'IA
CREATE TABLE IF NOT EXISTS chat_log (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name    TEXT NOT NULL,
    text    TEXT NOT NULL,
    at      INTEGER NOT NULL
);

-- Modérateurs nommés avec .mod : ils peuvent sanctionner, pas configurer le bot
CREATE TABLE IF NOT EXISTS mods (
    user_id  INTEGER PRIMARY KEY,
    added_by INTEGER,
    added_at INTEGER NOT NULL
);

-- Stickers FEUR envoyés depuis la grille : les favoris de chacun
CREATE TABLE IF NOT EXISTS sticker_use (
    user_id INTEGER NOT NULL,
    name    TEXT NOT NULL,
    count   INTEGER NOT NULL DEFAULT 0,
    last_at INTEGER NOT NULL,
    PRIMARY KEY (user_id, name)
);
"""

SANCTIONS = ("ban", "unban", "mute", "unmute", "kick")


def full_name(first: str | None, last: str | None) -> str:
    return " ".join(part for part in (first, last) if part) or "Sans nom"


class Database:
    def __init__(self, path: str, tz: ZoneInfo | None = None) -> None:
        self.path = path
        self.tz = tz or ZoneInfo("UTC")
        self.conn: aiosqlite.Connection | None = None
        # Caches mémoire : la plupart des messages ne touchent plus du tout la base
        self._settings: dict[str, str | None] = {}
        self._seen: dict[int, tuple[str | None, str | None, str | None]] = {}
        self._mods: set[int] = set()
        self._messages: dict[int, int] = {}  # messages écrits par personne (titres, videur)

    def today(self, offset_days: int = 0) -> str:
        """Date du jour (fuseau du groupe) au format AAAA-MM-JJ."""
        return (datetime.now(self.tz) + timedelta(days=offset_days)).strftime("%Y-%m-%d")

    async def connect(self) -> None:
        directory = os.path.dirname(self.path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        self.conn = await aiosqlite.connect(self.path)
        self.conn.row_factory = aiosqlite.Row
        await self.conn.execute("PRAGMA journal_mode=WAL")
        await self.conn.execute("PRAGMA synchronous=NORMAL")  # sûr en WAL, et bien plus rapide
        await self.conn.execute("PRAGMA temp_store=MEMORY")
        await self.conn.executescript(SCHEMA)
        await self.conn.commit()
        async with self.conn.execute("SELECT user_id FROM mods") as cur:
            self._mods = {row["user_id"] for row in await cur.fetchall()}

    async def close(self) -> None:
        if self.conn:
            await self.conn.close()

    async def stats(self) -> dict[str, int]:
        """Combien de lignes dans les tables principales (pour vérifier que rien n'a disparu)."""
        counts = {}
        for table in ("users", "actions", "warns", "flocko", "snippets", "settings"):
            async with self.conn.execute(f"SELECT COUNT(*) AS n FROM {table}") as cur:
                counts[table] = (await cur.fetchone())["n"]
        return counts

    async def snapshot(self, target: str) -> None:
        """Copie cohérente et compacte, sur sa propre connexion : un message enregistré au même instant ne la fait pas échouer."""
        def copy() -> None:
            if os.path.exists(target):
                os.remove(target)
            source = sqlite3.connect(self.path)
            try:
                source.execute("VACUUM INTO ?", (target,))
            finally:
                source.close()

        await asyncio.to_thread(copy)

    async def replace_with(self, source: str) -> None:
        """Remplace toute la base par le fichier `source` (restauration d'une sauvegarde)."""
        await self.close()
        for suffix in ("-wal", "-shm"):
            if os.path.exists(self.path + suffix):
                os.remove(self.path + suffix)
        os.replace(source, self.path)
        self._settings.clear()
        self._seen.clear()
        self._messages.clear()
        await self.connect()

    # --- Utilisateurs ---

    async def track_user(self, user: User, active: bool) -> tuple[str | None, str] | None:
        """Enregistre un utilisateur vu. `active` = il vient d'envoyer un message.

        Retourne (ancien pseudo, ancien nom) si une personne déjà connue a changé de pseudo ou de nom.
        """
        now = int(time.time())
        username = user.username
        name = full_name(user.first_name, user.last_name)
        identity = (username, user.first_name, user.last_name)

        if self._seen.get(user.id) == identity:
            # Déjà connu et rien n'a changé : seulement les compteurs, et rien du tout s'il n'a pas écrit
            if active:
                self._messages[user.id] += 1
                await self.conn.execute(
                    "UPDATE users SET last_seen = ?, message_count = message_count + 1 WHERE user_id = ?",
                    (now, user.id),
                )
                await self._count_activity(user.id)
                await self.conn.commit()
            return None

        existing = await self.get_user(user.id)
        self._messages[user.id] = (existing["message_count"] if existing else 0) + (1 if active else 0)
        change = None
        if existing is not None:
            old_name = full_name(existing["first_name"], existing["last_name"])
            if existing["username"] != username or old_name != name:
                change = (existing["username"], old_name)
        if existing is None or change:
            await self.conn.execute(
                "INSERT INTO name_history(user_id, username, full_name, seen_at) VALUES (?, ?, ?, ?)",
                (user.id, username, name, now),
            )

        if username:
            # Un pseudo ne peut appartenir qu'à une personne : on libère l'ancien propriétaire
            await self.conn.execute(
                "UPDATE users SET username = NULL WHERE username = ? COLLATE NOCASE AND user_id != ?",
                (username, user.id),
            )

        await self.conn.execute(
            """
            INSERT INTO users(user_id, username, first_name, last_name, is_bot, first_seen, last_seen, message_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                last_name = excluded.last_name,
                last_seen = COALESCE(excluded.last_seen, users.last_seen),
                message_count = users.message_count + excluded.message_count
            """,
            (
                user.id,
                username,
                user.first_name,
                user.last_name,
                int(user.is_bot),
                now,
                now if active else None,
                1 if active else 0,
            ),
        )
        if active:
            await self._count_activity(user.id)
        await self.conn.commit()
        if len(self._seen) > 20000:
            self._seen.clear()
        self._seen[user.id] = identity
        return change

    async def _count_activity(self, user_id: int) -> None:
        await self.conn.execute(
            """
            INSERT INTO activity(user_id, day, count) VALUES (?, ?, 1)
            ON CONFLICT(user_id, day) DO UPDATE SET count = count + 1
            """,
            (user_id, self.today()),
        )

    async def get_user(self, user_id: int) -> aiosqlite.Row | None:
        async with self.conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cur:
            return await cur.fetchone()

    async def find_by_username(self, username: str) -> aiosqlite.Row | None:
        async with self.conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE ORDER BY last_seen DESC LIMIT 1",
            (username.lstrip("@"),),
        ) as cur:
            row = await cur.fetchone()
        if row:
            return row
        # Pseudo plus porté actuellement : on regarde l'historique
        async with self.conn.execute(
            """
            SELECT u.* FROM name_history h JOIN users u ON u.user_id = h.user_id
            WHERE h.username = ? COLLATE NOCASE ORDER BY h.seen_at DESC LIMIT 1
            """,
            (username.lstrip("@"),),
        ) as cur:
            return await cur.fetchone()

    async def name_history(self, user_id: int, limit: int = 50) -> list[aiosqlite.Row]:
        """Les `limit` derniers changements de nom / pseudo, du plus ancien au plus récent."""
        async with self.conn.execute(
            "SELECT * FROM name_history WHERE user_id = ? ORDER BY seen_at DESC, id DESC LIMIT ?",
            (user_id, limit),
        ) as cur:
            return list(reversed(await cur.fetchall()))

    # --- Journal ---

    async def add_action(
        self,
        action: str,
        user_id: int,
        admin_id: int | None = None,
        reason: str | None = None,
        duration: int | None = None,
        until: int | None = None,
    ) -> int:
        cur = await self.conn.execute(
            """
            INSERT INTO actions(created_at, action, user_id, admin_id, reason, duration, until)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (int(time.time()), action, user_id, admin_id, reason, duration, until),
        )
        await self.conn.commit()
        return cur.lastrowid

    async def set_duration(self, action_id: int, duration: int | None, until: int | None) -> None:
        """Mute ajusté après coup avec les boutons 1 h / 24 h / 7 j."""
        await self.conn.execute("UPDATE actions SET duration = ?, until = ? WHERE id = ?", (duration, until, action_id))
        await self.conn.commit()

    async def get_action(self, action_id: int) -> aiosqlite.Row | None:
        async with self.conn.execute("SELECT * FROM actions WHERE id = ?", (action_id,)) as cur:
            return await cur.fetchone()

    async def user_actions(self, user_id: int, limit: int = 10) -> list[aiosqlite.Row]:
        async with self.conn.execute(
            "SELECT * FROM actions WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT ?",
            (user_id, limit),
        ) as cur:
            return list(await cur.fetchall())

    async def action_counts(self, user_id: int) -> dict[str, int]:
        async with self.conn.execute(
            "SELECT action, COUNT(*) AS n FROM actions WHERE user_id = ? GROUP BY action",
            (user_id,),
        ) as cur:
            return {row["action"]: row["n"] for row in await cur.fetchall()}

    async def last_action(self, user_id: int, action: str) -> aiosqlite.Row | None:
        async with self.conn.execute(
            "SELECT * FROM actions WHERE user_id = ? AND action = ? ORDER BY created_at DESC, id DESC LIMIT 1",
            (user_id, action),
        ) as cur:
            return await cur.fetchone()

    async def recent_sanctions(self, limit: int) -> list[aiosqlite.Row]:
        placeholders = ",".join("?" * len(SANCTIONS))
        async with self.conn.execute(
            f"""
            SELECT a.*, u.username, u.first_name, u.last_name
            FROM actions a LEFT JOIN users u ON u.user_id = a.user_id
            WHERE a.action IN ({placeholders})
            ORDER BY a.created_at DESC, a.id DESC LIMIT ?
            """,
            (*SANCTIONS, limit),
        ) as cur:
            return list(await cur.fetchall())

    # --- Réglages ---

    async def get_setting(self, key: str, default=None):
        if key not in self._settings:
            async with self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)) as cur:
                row = await cur.fetchone()
            self._settings[key] = row["value"] if row else None
        raw = self._settings[key]
        # On garde le JSON en cache : chaque appel reçoit sa propre copie, modifiable sans risque
        return json.loads(raw) if raw is not None else default

    async def set_setting(self, key: str, value) -> None:
        raw = json.dumps(value, ensure_ascii=False)
        await self.conn.execute(
            "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, raw),
        )
        await self.conn.commit()
        self._settings[key] = raw

    # --- Warns ---

    async def add_warn(self, user_id: int, admin_id: int | None, reason: str | None) -> int:
        cur = await self.conn.execute(
            "INSERT INTO warns(user_id, admin_id, reason, created_at) VALUES (?, ?, ?, ?)",
            (user_id, admin_id, reason, int(time.time())),
        )
        await self.conn.commit()
        return cur.lastrowid

    async def get_warn(self, warn_id: int) -> aiosqlite.Row | None:
        async with self.conn.execute("SELECT * FROM warns WHERE id = ?", (warn_id,)) as cur:
            return await cur.fetchone()

    async def user_warns(self, user_id: int) -> list[aiosqlite.Row]:
        async with self.conn.execute(
            "SELECT * FROM warns WHERE user_id = ? ORDER BY created_at, id", (user_id,)
        ) as cur:
            return list(await cur.fetchall())

    async def remove_warn(self, warn_id: int) -> bool:
        cur = await self.conn.execute("DELETE FROM warns WHERE id = ?", (warn_id,))
        await self.conn.commit()
        return cur.rowcount > 0

    # --- Notes ---

    async def save_snippet(
        self, kind: str, name: str, text: str | None, media_type: str | None, file_id: str | None, author: int
    ) -> None:
        await self.conn.execute(
            """
            INSERT INTO snippets(kind, name, text, media_type, file_id, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(kind, name) DO UPDATE SET
                text = excluded.text, media_type = excluded.media_type, file_id = excluded.file_id,
                created_by = excluded.created_by, created_at = excluded.created_at
            """,
            (kind, name.lower(), text, media_type, file_id, author, int(time.time())),
        )
        await self.conn.commit()

    async def get_snippet(self, kind: str, name: str) -> aiosqlite.Row | None:
        async with self.conn.execute(
            "SELECT * FROM snippets WHERE kind = ? AND name = ?", (kind, name.lower())
        ) as cur:
            return await cur.fetchone()

    async def list_snippets(self, kind: str) -> list[aiosqlite.Row]:
        async with self.conn.execute("SELECT * FROM snippets WHERE kind = ? ORDER BY name", (kind,)) as cur:
            return list(await cur.fetchall())

    async def delete_snippet(self, kind: str, name: str) -> bool:
        cur = await self.conn.execute("DELETE FROM snippets WHERE kind = ? AND name = ?", (kind, name.lower()))
        await self.conn.commit()
        return cur.rowcount > 0

    # --- Modos ---

    async def add_mod(self, user_id: int, added_by: int) -> bool:
        cur = await self.conn.execute(
            "INSERT OR IGNORE INTO mods(user_id, added_by, added_at) VALUES (?, ?, ?)",
            (user_id, added_by, int(time.time())),
        )
        await self.conn.commit()
        self._mods.add(user_id)
        return cur.rowcount > 0

    async def remove_mod(self, user_id: int) -> bool:
        cur = await self.conn.execute("DELETE FROM mods WHERE user_id = ?", (user_id,))
        await self.conn.commit()
        self._mods.discard(user_id)
        return cur.rowcount > 0

    def messages_of(self, user_id: int) -> int | None:
        """Messages écrits depuis toujours ; None si la personne n'a pas encore été vue depuis le démarrage."""
        return self._messages.get(user_id)

    def mod_ids(self) -> set[int]:
        return set(self._mods)

    async def is_mod(self, user_id: int) -> bool:
        return user_id in self._mods

    async def list_mods(self) -> list[aiosqlite.Row]:
        async with self.conn.execute(
            """
            SELECT m.*, u.username, u.first_name, u.last_name
            FROM mods m LEFT JOIN users u ON u.user_id = m.user_id
            ORDER BY m.added_at
            """
        ) as cur:
            return list(await cur.fetchall())

    # --- Feurboard ---

    async def add_feur(self, user_id: int) -> int:
        await self.conn.execute(
            """
            INSERT INTO feur_stats(user_id, count) VALUES (?, 1)
            ON CONFLICT(user_id) DO UPDATE SET count = count + 1
            """,
            (user_id,),
        )
        await self.conn.commit()
        async with self.conn.execute("SELECT count FROM feur_stats WHERE user_id = ?", (user_id,)) as cur:
            return (await cur.fetchone())["count"]

    # --- Stickers FEUR ---

    async def add_sticker_use(self, user_id: int, name: str) -> None:
        await self.conn.execute(
            """
            INSERT INTO sticker_use(user_id, name, count, last_at) VALUES (?, ?, 1, ?)
            ON CONFLICT(user_id, name) DO UPDATE SET count = count + 1, last_at = excluded.last_at
            """,
            (user_id, name, int(time.time())),
        )
        await self.conn.commit()

    async def favorite_stickers(self, user_id: int | None) -> list[str]:
        """Les stickers les plus envoyés par cette personne (None : par tout le monde), du plus au moins aimé."""
        async with self.conn.execute(
            "SELECT name FROM sticker_use WHERE ? IS NULL OR user_id = ? GROUP BY name ORDER BY SUM(count) DESC, MAX(last_at) DESC",
            (user_id, user_id),
        ) as cur:
            return [row["name"] for row in await cur.fetchall()]

    # --- Flocko ---

    async def get_flocko(self, user_id: int) -> aiosqlite.Row | None:
        async with self.conn.execute("SELECT * FROM flocko WHERE user_id = ?", (user_id,)) as cur:
            return await cur.fetchone()

    async def save_flocko(self, user_id: int, value: int, every: int) -> bool:
        """Enregistre un tirage ; le record n'est remplacé que s'il est battu. False si le précédent date de moins de `every` secondes."""
        now = int(time.time())
        cur = await self.conn.execute(
            """
            INSERT INTO flocko(user_id, last, last_at, best, best_at, rolls) VALUES (?, ?, ?, ?, ?, 1)
            ON CONFLICT(user_id) DO UPDATE SET
                last = excluded.last,
                last_at = excluded.last_at,
                best_at = CASE WHEN excluded.best > flocko.best THEN excluded.best_at ELSE flocko.best_at END,
                best = MAX(flocko.best, excluded.best),
                rolls = flocko.rolls + 1
            WHERE excluded.last_at - flocko.last_at >= ?
            """,
            (user_id, value, now, value, now, every),
        )
        await self.conn.commit()
        return cur.rowcount > 0

    # --- Extraits Deezer ---

    async def get_deezer_audio(self, track_id: int) -> str | None:
        async with self.conn.execute("SELECT file_id FROM deezer_audio WHERE track_id = ?", (track_id,)) as cur:
            row = await cur.fetchone()
        return row["file_id"] if row else None

    async def set_deezer_audio(self, track_id: int, file_id: str) -> None:
        await self.conn.execute(
            "INSERT OR REPLACE INTO deezer_audio(track_id, file_id) VALUES (?, ?)", (track_id, file_id)
        )
        await self.conn.commit()

    # --- Journal du jour (pour le résumé) ---

    async def add_chat_line(self, user_id: int, name: str, text: str) -> None:
        await self.conn.execute(
            "INSERT INTO chat_log(user_id, name, text, at) VALUES (?, ?, ?, ?)",
            (user_id, name, text, int(time.time())),
        )
        await self.conn.commit()

    async def chat_lines(self, after_id: int = 0, limit: int = 2000) -> list[aiosqlite.Row]:
        """Derniers messages du groupe après `after_id`, du plus ancien au plus récent."""
        async with self.conn.execute(
            "SELECT * FROM (SELECT * FROM chat_log WHERE id > ? ORDER BY id DESC LIMIT ?) ORDER BY id", (after_id, limit)
        ) as cur:
            return list(await cur.fetchall())

    async def last_line_of(self, user_id: int) -> int:
        async with self.conn.execute("SELECT MAX(id) AS id FROM chat_log WHERE user_id = ?", (user_id,)) as cur:
            return (await cur.fetchone())["id"] or 0

    async def forget_old_lines(self, hours: int = 48) -> None:
        await self.conn.execute("DELETE FROM chat_log WHERE at < ?", (int(time.time()) - hours * 3600,))
        await self.conn.commit()

    # --- Classements (/top, /profil) ---

    def _board(self, kind: str) -> tuple[str, tuple]:
        """Requête (user_id, value, at) d'un classement ; à égalité, le premier arrivé passe devant."""
        if kind == "flocko":
            return "SELECT user_id, best AS value, best_at AS at FROM flocko", ()
        if kind == "feur":
            return "SELECT user_id, count AS value, user_id AS at FROM feur_stats", ()
        return "SELECT user_id, SUM(count) AS value, MIN(rowid) AS at FROM activity WHERE day >= ? GROUP BY user_id", (self.today(-6),)

    async def board(self, kind: str, offset: int, limit: int) -> list[aiosqlite.Row]:
        query, params = self._board(kind)
        async with self.conn.execute(
            f"SELECT b.*, u.first_name, u.last_name FROM ({query}) b LEFT JOIN users u ON u.user_id = b.user_id "
            "ORDER BY b.value DESC, b.at LIMIT ? OFFSET ?", (*params, limit, offset),
        ) as cur:
            return list(await cur.fetchall())

    async def board_size(self, kind: str) -> int:
        query, params = self._board(kind)
        async with self.conn.execute(f"SELECT COUNT(*) AS n FROM ({query})", params) as cur:
            return (await cur.fetchone())["n"]

    async def board_place(self, kind: str, user_id: int) -> tuple[int, int] | None:
        """(valeur, rang) d'une personne, ou None si elle n'est pas classée."""
        query, params = self._board(kind)
        async with self.conn.execute(
            f"WITH b AS ({query}) SELECT m.value, (SELECT COUNT(*) FROM b WHERE b.value > m.value "
            "OR (b.value = m.value AND b.at < m.at)) + 1 AS rank FROM b m WHERE m.user_id = ?", (*params, user_id),
        ) as cur:
            row = await cur.fetchone()
        return (row["value"], row["rank"]) if row else None
