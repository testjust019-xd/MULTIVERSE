"""Progression locale MULTIVERSE : XP et statistiques de jeu."""
import sqlite3
from pathlib import Path


def _connect(db_path):
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("""
        CREATE TABLE IF NOT EXISTS game_progress (
            game_id TEXT PRIMARY KEY,
            game_name TEXT NOT NULL,
            console TEXT NOT NULL,
            total_seconds INTEGER NOT NULL DEFAULT 0,
            sessions INTEGER NOT NULL DEFAULT 0,
            xp INTEGER NOT NULL DEFAULT 0,
            last_played TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    return connection


def record_session(db_path, game_id, game_name, console, duration_seconds):
    """Enregistre une session démarrée. 5 XP par session + 1 XP par minute jouée."""
    seconds = max(0, int(duration_seconds))
    earned = 5 + (seconds // 60)
    with _connect(db_path) as connection:
        connection.execute("""
            INSERT INTO game_progress
                (game_id, game_name, console, total_seconds, sessions, xp, last_played)
            VALUES (?, ?, ?, ?, 1, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(game_id) DO UPDATE SET
                game_name = excluded.game_name,
                console = excluded.console,
                total_seconds = game_progress.total_seconds + excluded.total_seconds,
                sessions = game_progress.sessions + 1,
                xp = game_progress.xp + excluded.xp,
                last_played = CURRENT_TIMESTAMP
        """, (game_id, game_name, console, seconds, earned))
    return earned


def get_profile(db_path):
    with _connect(db_path) as connection:
        row = connection.execute("""
            SELECT COALESCE(SUM(xp), 0) AS xp,
                   COALESCE(SUM(total_seconds), 0) AS total_seconds,
                   COALESCE(SUM(sessions), 0) AS sessions,
                   COUNT(*) AS games_played
            FROM game_progress
        """).fetchone()
    xp = int(row["xp"])
    level = xp // 500 + 1
    return {
        "xp": xp,
        "level": level,
        "level_xp": xp % 500,
        "next_level_xp": 500,
        "total_seconds": int(row["total_seconds"]),
        "sessions": int(row["sessions"]),
        "games_played": int(row["games_played"]),
    }


def get_game_progress(db_path):
    with _connect(db_path) as connection:
        rows = connection.execute("""
            SELECT game_id, game_name, console, total_seconds, sessions, xp, last_played
            FROM game_progress ORDER BY last_played DESC, game_name COLLATE NOCASE
        """).fetchall()
    return [dict(row) for row in rows]
