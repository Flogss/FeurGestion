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
    message_count INTEGER NOT NULL DEFAULT 0,
    points        INTEGER NOT NULL DEFAULT 0,
    title         TEXT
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
    until      INTEGER,
    proof      TEXT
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
    at      INTEGER NOT NULL,
    message_id INTEGER,
    reply_to   INTEGER,
    reactions  INTEGER NOT NULL DEFAULT 0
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

-- Tout ce qui se compte par personne et par jour : feur placés, points, duels gagnés, réactions reçues… (jamais de texte)
CREATE TABLE IF NOT EXISTS compteurs (
    user_id INTEGER NOT NULL,
    name    TEXT NOT NULL,
    day     TEXT NOT NULL,
    count   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, name, day)
);
CREATE INDEX IF NOT EXISTS idx_compteurs_name ON compteurs(name, day);

-- Usage du bot, sans dire par qui : combien de fois chaque commande sert dans une journée
CREATE TABLE IF NOT EXISTS usage (
    day   TEXT NOT NULL,
    name  TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, name)
);

-- Personnages attrapés par chacun
CREATE TABLE IF NOT EXISTS collection (
    user_id  INTEGER NOT NULL,
    name     TEXT NOT NULL,
    count    INTEGER NOT NULL DEFAULT 0,
    first_at INTEGER NOT NULL,
    PRIMARY KEY (user_id, name)
);

-- Succès débloqués
CREATE TABLE IF NOT EXISTS succes (
    user_id INTEGER NOT NULL,
    name    TEXT NOT NULL,
    at      INTEGER NOT NULL,
    PRIMARY KEY (user_id, name)
);

-- Tirages de /flocko depuis la V3 (moyenne, valeurs rares)
CREATE TABLE IF NOT EXISTS tirages (
    user_id INTEGER NOT NULL,
    value   INTEGER NOT NULL,
    at      INTEGER NOT NULL
);

-- Le code du jour : les essais de chacun
CREATE TABLE IF NOT EXISTS codes (
    user_id INTEGER NOT NULL,
    day     TEXT NOT NULL,
    tries   TEXT NOT NULL,
    solved  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);

-- Mémoire du groupe : messages qui ont fait réagir et blagues récurrentes, effacés après la durée réglée
CREATE TABLE IF NOT EXISTS souvenirs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    kind       TEXT NOT NULL,
    message_id INTEGER UNIQUE,
    user_id    INTEGER,
    name       TEXT,
    text       TEXT NOT NULL,
    score      INTEGER NOT NULL DEFAULT 0,
    at         INTEGER NOT NULL
);
"""

# Colonnes arrivées après la création des tables : une base plus ancienne, ou une vieille sauvegarde restaurée, les reçoit au démarrage
NEW_COLUMNS = (
    ("users", "points", "INTEGER NOT NULL DEFAULT 0"),
    ("users", "title", "TEXT"),
    ("actions", "proof", "TEXT"),
    ("chat_log", "message_id", "INTEGER"),
    ("chat_log", "reply_to", "INTEGER"),
    ("chat_log", "reactions", "INTEGER NOT NULL DEFAULT 0"),
)
WRITING_CAP = 20  # points par jour en écrivant : au-delà, parler plus ne rapporte plus rien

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
        self._messages: dict[int, int] = {}  # messages écrits par personne (videur)
        self._points: dict[int, int] = {}  # points par personne (titres)
        self._newest = 0  # le plus grand identifiant croisé : Telegram les distribue dans l'ordre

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
        await self._upgrade()
        await self.conn.commit()
        async with self.conn.execute("SELECT user_id FROM mods") as cur:
            self._mods = {row["user_id"] for row in await cur.fetchall()}
        async with self.conn.execute("SELECT MAX(user_id) AS id FROM users") as cur:
            self._newest = (await cur.fetchone())["id"] or 0

    async def _upgrade(self) -> None:
        for table, column, kind in NEW_COLUMNS:
            async with self.conn.execute(f"PRAGMA table_info({table})") as cur:
                if any(row["name"] == column for row in await cur.fetchall()):
                    continue
            await self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")
            if column == "points":  # les anciens messages comptent tous : personne ne perd son titre
                await self.conn.execute("UPDATE users SET points = message_count")
                await self.conn.execute(
                    "INSERT OR IGNORE INTO compteurs(user_id, name, day, count) SELECT user_id, 'points', day, MIN(count, ?) FROM activity",
                    (WRITING_CAP,),
                )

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
        self._points.clear()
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
        self._newest = max(self._newest, user.id)
        self._messages[user.id] = (existing["message_count"] if existing else 0) + (1 if active else 0)
        self._points[user.id] = existing["points"] if existing else 0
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
        written = await self._add_one(
            """
            INSERT INTO activity(user_id, day, count) VALUES (?, ?, 1)
            ON CONFLICT(user_id, day) DO UPDATE SET count = count + 1 RETURNING count
            """,
            (user_id, self.today()),
        )
        if written <= WRITING_CAP:
            await self.add_points(user_id, 1)

    async def daily(self, user_id: int, days: int) -> list[int]:
        """Messages de cette personne jour par jour, aujourd'hui en dernier."""
        async with self.conn.execute("SELECT day, count FROM activity WHERE user_id = ? AND day >= ?", (user_id, self.today(1 - days))) as cur:
            counts = {row["day"]: row["count"] for row in await cur.fetchall()}
        return [counts.get(self.today(back), 0) for back in range(1 - days, 1)]

    async def day_activity(self) -> tuple[int, int]:
        """(messages, personnes) depuis minuit."""
        async with self.conn.execute("SELECT TOTAL(count) AS n, COUNT(*) AS people FROM activity WHERE day = ?", (self.today(),)) as cur:
            row = await cur.fetchone()
        return int(row["n"]), row["people"]

    async def best_day(self) -> int:
        """Le plus grand nombre de messages en un jour, aujourd'hui non compris."""
        async with self.conn.execute(
            "SELECT MAX(n) AS n FROM (SELECT SUM(count) AS n FROM activity WHERE day < ? GROUP BY day)", (self.today(),)
        ) as cur:
            return (await cur.fetchone())["n"] or 0

    async def regulars(self, days: int, limit: int) -> list[aiosqlite.Row]:
        """Ceux qui ont le plus écrit ces derniers jours (user_id, first_name)."""
        async with self.conn.execute(
            "SELECT a.user_id, u.first_name FROM activity a JOIN users u ON u.user_id = a.user_id "
            "WHERE a.day >= ? AND u.first_name != '' GROUP BY a.user_id ORDER BY SUM(a.count) DESC LIMIT ?", (self.today(1 - days), limit),
        ) as cur:
            return list(await cur.fetchall())

    async def add_points(self, user_id: int, points: int) -> None:
        """Les points font les titres et le classement de la semaine."""
        await self.conn.execute("UPDATE users SET points = points + ? WHERE user_id = ?", (points, user_id))
        await self.bump(user_id, "points", points)
        if user_id in self._points:
            self._points[user_id] += points

    def points_of(self, user_id: int) -> int | None:
        """Points gagnés depuis toujours ; None si la personne n'a pas encore été vue depuis le démarrage."""
        return self._points.get(user_id)

    async def reach_title(self, user_id: int, title: str) -> bool:
        """Retient le titre de cette personne. True s'il vient de changer ; la toute première fois, on ne fait que le noter."""
        async with self.conn.execute("SELECT title FROM users WHERE user_id = ?", (user_id,)) as cur:
            row = await cur.fetchone()
        before = row["title"] if row else None
        if before != title:
            await self.conn.execute("UPDATE users SET title = ? WHERE user_id = ?", (title, user_id))
            await self.conn.commit()
        return before not in (None, title)

    # --- Compteurs ---

    async def _add_one(self, query: str, params: tuple) -> int:
        """Écrit et relit le compteur d'un seul geste : une lecture laissée ouverte empêcherait un autre message de s'enregistrer."""
        return (await self.conn.execute_fetchall(query, params))[0]["count"]

    async def bump(self, user_id: int, name: str, by: int = 1) -> int:
        """Ajoute `by` au compteur `name` de cette personne et retourne son total du jour."""
        today = await self._add_one(
            """
            INSERT INTO compteurs(user_id, name, day, count) VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, name, day) DO UPDATE SET count = count + excluded.count RETURNING count
            """,
            (user_id, name, self.today(), by),
        )
        await self.conn.commit()
        return today

    async def bumped(self, user_id: int, name: str, days: int = 1) -> int:
        """Total de ce compteur sur les `days` derniers jours, aujourd'hui compris."""
        async with self.conn.execute(
            "SELECT TOTAL(count) AS n FROM compteurs WHERE user_id = ? AND name = ? AND day >= ?", (user_id, name, self.today(1 - days))
        ) as cur:
            return int((await cur.fetchone())["n"])

    async def leaders(self, name: str, days: int, limit: int = 1) -> list[aiosqlite.Row]:
        """Les premiers (user_id, value) d'un compteur sur les `days` derniers jours, avec leur nom."""
        async with self.conn.execute(
            """
            SELECT c.user_id, SUM(c.count) AS value, u.first_name, u.last_name, u.username
            FROM compteurs c LEFT JOIN users u ON u.user_id = c.user_id
            WHERE c.name = ? AND c.day >= ? GROUP BY c.user_id HAVING value > 0 ORDER BY value DESC, MIN(c.rowid) LIMIT ?
            """,
            (name, self.today(1 - days), limit),
        ) as cur:
            return list(await cur.fetchall())

    async def count_use(self, name: str) -> int:
        """Note qu'une commande ou un bouton a servi, sans dire à qui. Retourne le total du jour."""
        today = await self._add_one(
            """
            INSERT INTO usage(day, name, count) VALUES (?, ?, 1)
            ON CONFLICT(day, name) DO UPDATE SET count = count + 1 RETURNING count
            """,
            (self.today(), name),
        )
        await self.conn.commit()
        return today

    async def uses(self, days: int) -> dict[str, int]:
        """Combien de fois chaque chose a servi sur les `days` derniers jours, la plus utilisée d'abord."""
        async with self.conn.execute(
            "SELECT name, SUM(count) AS n FROM usage WHERE day >= ? GROUP BY name ORDER BY n DESC, name", (self.today(1 - days),)
        ) as cur:
            return {row["name"]: row["n"] for row in await cur.fetchall()}

    # --- Personnes ---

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
        proof: str | None = None,
    ) -> int:
        cur = await self.conn.execute(
            """
            INSERT INTO actions(created_at, action, user_id, admin_id, reason, duration, until, proof)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (int(time.time()), action, user_id, admin_id, reason, duration, until, proof),
        )
        await self.conn.commit()
        return cur.lastrowid

    async def set_duration(self, action_id: int, duration: int | None, until: int | None) -> None:
        """Mute ajusté après coup avec les boutons 1 h / 24 h / 7 j."""
        await self.conn.execute("UPDATE actions SET duration = ?, until = ? WHERE id = ?", (duration, until, action_id))
        await self.conn.commit()

    async def set_reason(self, action_id: int, reason: str) -> None:
        """Raison donnée après coup, d'un toucher."""
        await self.conn.execute("UPDATE actions SET reason = ? WHERE id = ?", (reason, action_id))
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

    async def deeds(self, admin_id: int, seconds: int) -> int:
        """Personnes que ce membre de l'équipe a sorties du groupe depuis `seconds` secondes."""
        async with self.conn.execute(
            "SELECT COUNT(DISTINCT user_id) AS n FROM actions WHERE admin_id = ? AND action IN ('ban', 'kick') AND created_at > ?",
            (admin_id, int(time.time()) - seconds),
        ) as cur:
            return (await cur.fetchone())["n"]

    async def bouncer_record(self, days: int = 30) -> tuple[int, int]:
        """(sanctions décidées par le videur seul, personnes que l'équipe a innocentées)."""
        async with self.conn.execute(
            "SELECT COALESCE(SUM(action = 'mute' AND reason LIKE 'videur%'), 0) AS done, COALESCE(SUM(action = 'trust'), 0) AS wrong"
            " FROM actions WHERE created_at > ?", (int(time.time()) - days * 86400,),
        ) as cur:
            return tuple(await cur.fetchone())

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
            self._settings.setdefault(key, row["value"] if row else None)  # écrit pendant la lecture : le plus récent gagne
        raw = self._settings[key]
        # On garde le JSON en cache : chaque appel reçoit sa propre copie, modifiable sans risque
        value = json.loads(raw) if raw is not None else None
        return default if value is None else value  # enregistrer None, c'est revenir à la valeur par défaut

    async def set_setting(self, key: str, value) -> None:
        # En mémoire avant toute attente : lire, modifier, écrire se fait d'un bloc, même à vingt en même temps
        self._settings[key] = raw = json.dumps(value, ensure_ascii=False)
        try:
            await self.conn.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, raw),
            )
            await self.conn.commit()
        except Exception:
            self._settings.pop(key, None)  # la base fait foi : relue au prochain besoin
            raise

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

    async def user_warns(self, user_id: int, days: int = 30) -> list[aiosqlite.Row]:
        """Ceux qui comptent encore : un warn s'oublie au bout d'un mois (l'historique, lui, le garde)."""
        async with self.conn.execute(
            "SELECT * FROM warns WHERE user_id = ? AND created_at > ? ORDER BY created_at, id", (user_id, int(time.time()) - days * 86400)
        ) as cur:
            return list(await cur.fetchall())

    async def remove_warn(self, warn_id: int) -> bool:
        cur = await self.conn.execute("DELETE FROM warns WHERE id = ?", (warn_id,))
        await self.conn.commit()
        return cur.rowcount > 0

    async def muted_now(self) -> list[aiosqlite.Row]:
        """Qui est muet en ce moment, la fin la plus proche d'abord. Les « une minute » des jeux ne comptent pas."""
        async with self.conn.execute(
            "SELECT a.* FROM actions a JOIN (SELECT MAX(id) AS id FROM actions WHERE action IN ('mute', 'unmute', 'ban', 'unban') GROUP BY user_id) "
            "USING (id) WHERE a.action = 'mute' AND (a.until IS NULL OR a.until > ?) ORDER BY a.until IS NULL, a.until", (int(time.time()),),
        ) as cur:
            return list(await cur.fetchall())

    async def moves(self, days: int) -> dict[str, int]:
        """Ce qui s'est passé en `days` jours : action -> combien de fois."""
        async with self.conn.execute(
            "SELECT action, COUNT(*) AS n FROM actions WHERE created_at >= ? GROUP BY action", (int(time.time()) - days * 86400,),
        ) as cur:
            return {row["action"]: row["n"] for row in await cur.fetchall()}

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

    def is_recent(self, user_id: int) -> bool:
        """Compte Telegram de moins de huit mois environ. Au 23/12/2026 : 48 % de sanctionnés parmi eux, 13 % chez les anciens."""
        return user_id > self._newest - 500_000_000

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

    # --- Collection ---

    async def catch(self, user_id: int, name: str) -> bool:
        """Donne un personnage. True si cette personne ne l'avait pas."""
        count = await self._add_one(
            """
            INSERT INTO collection(user_id, name, count, first_at) VALUES (?, ?, 1, ?)
            ON CONFLICT(user_id, name) DO UPDATE SET count = count + 1 RETURNING count
            """,
            (user_id, name, int(time.time())),
        )
        await self.conn.commit()
        return count == 1

    async def give(self, giver: int, receiver: int, name: str) -> bool:
        """Donne un double. False s'il n'en reste qu'un, ou aucun."""
        cur = await self.conn.execute(
            "UPDATE collection SET count = count - 1 WHERE user_id = ? AND name = ? AND count > 1", (giver, name)
        )
        if cur.rowcount:
            await self.catch(receiver, name)
        return cur.rowcount > 0

    async def owned(self, user_id: int) -> dict[str, int]:
        async with self.conn.execute("SELECT name, count FROM collection WHERE user_id = ?", (user_id,)) as cur:
            return {row["name"]: row["count"] for row in await cur.fetchall()}

    # --- Succès ---

    async def record(self, user_id: int) -> dict[str, int]:
        """Tout ce que cette personne a fait, en nombres : la matière des succès et du profil."""
        async with self.conn.execute("SELECT name, SUM(count) AS n FROM compteurs WHERE user_id = ? GROUP BY name", (user_id,)) as cur:
            stats = {row["name"]: row["n"] for row in await cur.fetchall()}
        async with self.conn.execute(
            """
            SELECT (SELECT count FROM feur_stats WHERE user_id = :id) AS quoi,
                   (SELECT COUNT(*) FROM activity WHERE user_id = :id) AS jours,
                   (SELECT COUNT(*) FROM collection WHERE user_id = :id AND name != 'mega') AS persos,
                   (SELECT COUNT(*) FROM codes WHERE user_id = :id AND solved > 0) AS codes,
                   (SELECT best FROM flocko WHERE user_id = :id) AS flocko
            """,
            {"id": user_id},
        ) as cur:
            row = await cur.fetchone()
        return stats | {key: row[key] or 0 for key in row.keys()}

    async def badges(self, user_id: int) -> list[str]:
        async with self.conn.execute("SELECT name FROM succes WHERE user_id = ? ORDER BY at, rowid", (user_id,)) as cur:
            return [row["name"] for row in await cur.fetchall()]

    async def add_badge(self, user_id: int, name: str) -> bool:
        cur = await self.conn.execute("INSERT OR IGNORE INTO succes(user_id, name, at) VALUES (?, ?, ?)", (user_id, name, int(time.time())))
        await self.conn.commit()
        return cur.rowcount > 0

    # --- Code du jour ---

    async def code_of(self, user_id: int, day: str) -> tuple[list[str], bool]:
        """(essais déjà faits, trouvé ou pas)."""
        async with self.conn.execute("SELECT tries, solved FROM codes WHERE user_id = ? AND day = ?", (user_id, day)) as cur:
            row = await cur.fetchone()
        return (json.loads(row["tries"]), bool(row["solved"])) if row else ([], False)

    async def save_code(self, user_id: int, day: str, tries: list[str], solved: bool) -> None:
        await self.conn.execute(
            "INSERT INTO codes(user_id, day, tries, solved) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id, day) DO UPDATE SET tries = excluded.tries, solved = excluded.solved",
            (user_id, day, json.dumps(tries), int(solved)),
        )
        await self.conn.commit()

    async def solvers(self, day: str) -> int:
        async with self.conn.execute("SELECT COUNT(*) AS n FROM codes WHERE day = ? AND solved > 0", (day,)) as cur:
            return (await cur.fetchone())["n"]

    async def code_streak(self, user_id: int) -> int:
        """Codes trouvés d'affilée, un par jour, jusqu'à aujourd'hui (ou hier si celui du jour reste à faire)."""
        async with self.conn.execute("SELECT day FROM codes WHERE user_id = ? AND solved > 0", (user_id,)) as cur:
            days = {row["day"] for row in await cur.fetchall()}
        streak = 0
        while self.today(-streak - (self.today() not in days)) in days:
            streak += 1
        return streak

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
        if cur.rowcount:
            await self.conn.execute("INSERT INTO tirages(user_id, value, at) VALUES (?, ?, ?)", (user_id, value, now))
        await self.conn.commit()
        return cur.rowcount > 0

    async def same_flocko(self, user_id: int, value: int) -> str | None:
        """Prénom de quelqu'un d'autre qui a tiré ce même nombre depuis hier à cette heure."""
        async with self.conn.execute(
            "SELECT u.first_name FROM tirages t JOIN users u ON u.user_id = t.user_id WHERE t.value = ? AND t.user_id != ? AND t.at > ? ORDER BY t.at DESC",
            (value, user_id, int(time.time()) - 86400),
        ) as cur:
            row = await cur.fetchone()
        return row["first_name"] if row else None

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

    async def add_chat_line(
        self, user_id: int, name: str, text: str, message_id: int | None = None, reply_to: int | None = None
    ) -> None:
        """`reply_to` : la personne à qui ce message répond."""
        await self.conn.execute(
            "INSERT INTO chat_log(user_id, name, text, at, message_id, reply_to) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, name, text, int(time.time()), message_id, reply_to),
        )
        await self.conn.commit()

    async def chat_lines(self, after_id: int = 0, limit: int = 2000) -> list[aiosqlite.Row]:
        """Derniers messages du groupe après `after_id`, du plus ancien au plus récent."""
        async with self.conn.execute(
            "SELECT * FROM (SELECT * FROM chat_log WHERE id > ? ORDER BY id DESC LIMIT ?) ORDER BY id", (after_id, limit)
        ) as cur:
            return list(await cur.fetchall())

    async def said_in(self, message_id: int) -> str | None:
        """Ce que disait ce message, s'il date de moins de 48 h."""
        async with self.conn.execute("SELECT text FROM chat_log WHERE message_id = ?", (message_id,)) as cur:
            row = await cur.fetchone()
        return row["text"] if row else None

    async def last_line_of(self, user_id: int) -> int:
        async with self.conn.execute("SELECT MAX(id) AS id FROM chat_log WHERE user_id = ?", (user_id,)) as cur:
            return (await cur.fetchone())["id"] or 0

    async def forget_old_lines(self, hours: int = 48) -> None:
        await self.conn.execute("DELETE FROM chat_log WHERE at < ?", (int(time.time()) - hours * 3600,))
        await self.conn.commit()

    async def react_to(self, message_id: int, by: int, change: int) -> aiosqlite.Row | None:
        """Une réaction de plus ou de moins sur un message récent (s'applaudir soi-même ne compte pas). None s'il n'est plus gardé."""
        await self.conn.execute(
            "UPDATE chat_log SET reactions = MAX(0, reactions + ?) WHERE message_id = ? AND user_id != ?", (change, message_id, by)
        )
        await self.conn.commit()
        async with self.conn.execute("SELECT * FROM chat_log WHERE message_id = ?", (message_id,)) as cur:
            return await cur.fetchone()

    # --- Mémoire du groupe ---

    async def remember(
        self, kind: str, text: str, score: int = 0, user_id: int | None = None, name: str | None = None,
        message_id: int | None = None, at: int | None = None,
    ) -> bool:
        """Garde un souvenir ; le même message, plus applaudi qu'avant, ne fait que monter. True s'il est nouveau."""
        cur = await self.conn.execute(
            "INSERT OR IGNORE INTO souvenirs(kind, message_id, user_id, name, text, score, at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (kind, message_id, user_id, name, text, score, at or int(time.time())),
        )
        if not cur.rowcount:
            await self.conn.execute("UPDATE souvenirs SET score = MAX(score, ?) WHERE message_id = ?", (score, message_id))
        await self.conn.commit()
        return cur.rowcount > 0

    async def souvenirs(self, kind: str | None = None, user_id: int | None = None) -> list[aiosqlite.Row]:
        """Du plus applaudi au moins applaudi."""
        async with self.conn.execute(
            "SELECT * FROM souvenirs WHERE (:kind IS NULL OR kind = :kind) AND (:who IS NULL OR user_id = :who) ORDER BY score DESC, at DESC",
            {"kind": kind, "who": user_id},
        ) as cur:
            return list(await cur.fetchall())

    async def forget_souvenir(self, souvenir_id: int) -> None:
        await self.conn.execute("DELETE FROM souvenirs WHERE id = ?", (souvenir_id,))
        await self.conn.commit()

    async def forget_souvenirs(self, days: int) -> None:
        await self.conn.execute("DELETE FROM souvenirs WHERE at < ?", (int(time.time()) - days * 86400,))
        await self.conn.commit()

    async def erase_memory(self, user_id: int | None = None) -> None:
        """Efface les souvenirs et les conversations gardées : d'une personne, ou de tout le monde."""
        for table in ("souvenirs", "chat_log"):
            await self.conn.execute(f"DELETE FROM {table} WHERE ? IS NULL OR user_id = ?", (user_id, user_id))
        await self.conn.commit()

    # --- Classements (/top, /profil) ---

    def _board(self, kind: str) -> tuple[str, tuple]:
        """Requête (user_id, value, at) d'un classement ; à égalité, le premier arrivé passe devant."""
        if kind == "flocko":
            return "SELECT user_id, best AS value, best_at AS at FROM flocko", ()
        if kind == "victimes":
            return "SELECT user_id, count AS value, user_id AS at FROM feur_stats", ()
        if kind == "collection":
            return "SELECT user_id, COUNT(*) AS value, MAX(first_at) AS at FROM collection WHERE name != 'mega' GROUP BY user_id", ()
        name, since = {"semaine": ("points", self.today(-6)), "chasseurs": ("feur", ""), "regne": ("regne", "")}[kind]
        return "SELECT user_id, SUM(count) AS value, MIN(rowid) AS at FROM compteurs WHERE name = ? AND day >= ? GROUP BY user_id", (name, since)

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
