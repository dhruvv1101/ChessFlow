import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Iterable, Optional

from werkzeug.security import check_password_hash, generate_password_hash

PASSWORD_HASH_METHOD = "scrypt"
DEFAULT_DB_PATH = "data/users.db"


def connect_db(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    with closing(connect_db(db_path)) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                profile TEXT DEFAULT 'standard'
            );

            CREATE TABLE IF NOT EXISTS game_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                screenshot_path TEXT NOT NULL,
                current_fen TEXT NOT NULL,
                flipped_fen TEXT NOT NULL,
                current_best_moves TEXT NOT NULL,
                current_future_moves TEXT NOT NULL,
                flipped_best_moves TEXT NOT NULL,
                flipped_future_moves TEXT NOT NULL,
                summary TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )
        conn.commit()


def add_user(
    username: str,
    password: str,
    profile: str = "standard",
    db_path: str = DEFAULT_DB_PATH,
) -> str:
    try:
        with closing(connect_db(db_path)) as conn:
            password_hash = generate_password_hash(password, method=PASSWORD_HASH_METHOD)
            conn.execute(
                "INSERT INTO users (username, password, profile) VALUES (?, ?, ?)",
                (username, password_hash, profile),
            )
            conn.commit()
        return "User added successfully ✅"
    except sqlite3.IntegrityError:
        return "Username already exists ❌"


def get_user_by_username(username: str, db_path: str = DEFAULT_DB_PATH) -> Optional[sqlite3.Row]:
    with closing(connect_db(db_path)) as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return row


def _rehash_legacy_password_if_needed(
    user_row: sqlite3.Row,
    password: str,
    db_path: str,
) -> sqlite3.Row:
    stored_password = user_row["password"]
    user_id = user_row["id"]

    if stored_password == password:
        with closing(connect_db(db_path)) as conn:
            updated_hash = generate_password_hash(password, method=PASSWORD_HASH_METHOD)
            conn.execute("UPDATE users SET password = ? WHERE id = ?", (updated_hash, user_id))
            conn.commit()
            refreshed = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return refreshed

    return user_row


def login_user(username: str, password: str, db_path: str = DEFAULT_DB_PATH) -> Optional[sqlite3.Row]:
    user = get_user_by_username(username, db_path=db_path)
    if not user:
        return None

    stored_password = user["password"]
    if stored_password == password:
        return _rehash_legacy_password_if_needed(user, password, db_path)

    if check_password_hash(stored_password, password):
        return user

    return None


def _json_dumps(value: Iterable) -> str:
    return json.dumps(list(value))


def create_history_entry(
    *,
    username: str,
    created_at: str,
    screenshot_path: str,
    current_fen: str,
    flipped_fen: str,
    current_best_moves: list,
    current_future_moves: list,
    flipped_best_moves: list,
    flipped_future_moves: list,
    summary: str,
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    user = get_user_by_username(username, db_path=db_path)
    if not user:
        raise ValueError(f"Unknown user: {username}")

    with closing(connect_db(db_path)) as conn:
        cursor = conn.execute(
            """
            INSERT INTO game_history (
                user_id,
                created_at,
                screenshot_path,
                current_fen,
                flipped_fen,
                current_best_moves,
                current_future_moves,
                flipped_best_moves,
                flipped_future_moves,
                summary
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                created_at,
                screenshot_path,
                current_fen,
                flipped_fen,
                _json_dumps(current_best_moves),
                _json_dumps(current_future_moves),
                _json_dumps(flipped_best_moves),
                _json_dumps(flipped_future_moves),
                summary,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def _deserialize_history_row(row: sqlite3.Row) -> dict:
    payload = dict(row)
    payload["current_best_moves"] = json.loads(payload["current_best_moves"])
    payload["current_future_moves"] = json.loads(payload["current_future_moves"])
    payload["flipped_best_moves"] = json.loads(payload["flipped_best_moves"])
    payload["flipped_future_moves"] = json.loads(payload["flipped_future_moves"])
    return payload


def list_history_for_user(username: str, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    with closing(connect_db(db_path)) as conn:
        rows = conn.execute(
            """
            SELECT gh.*
            FROM game_history gh
            JOIN users u ON u.id = gh.user_id
            WHERE u.username = ?
            ORDER BY gh.created_at DESC, gh.id DESC
            """,
            (username,),
        ).fetchall()
    return [_deserialize_history_row(row) for row in rows]


def delete_history_entry(entry_id: int, username: str, db_path: str = DEFAULT_DB_PATH) -> Optional[str]:
    with closing(connect_db(db_path)) as conn:
        row = conn.execute(
            """
            SELECT gh.screenshot_path
            FROM game_history gh
            JOIN users u ON u.id = gh.user_id
            WHERE gh.id = ? AND u.username = ?
            """,
            (entry_id, username),
        ).fetchone()
        if not row:
            return None

        screenshot_path = row["screenshot_path"]
        conn.execute(
            """
            DELETE FROM game_history
            WHERE id = ?
              AND user_id = (SELECT id FROM users WHERE username = ?)
            """,
            (entry_id, username),
        )
        conn.commit()
    return screenshot_path


def delete_all_history_for_user(username: str, db_path: str = DEFAULT_DB_PATH) -> list[str]:
    with closing(connect_db(db_path)) as conn:
        rows = conn.execute(
            """
            SELECT gh.screenshot_path
            FROM game_history gh
            JOIN users u ON u.id = gh.user_id
            WHERE u.username = ?
            """,
            (username,),
        ).fetchall()
        screenshot_paths = [row["screenshot_path"] for row in rows]
        conn.execute(
            """
            DELETE FROM game_history
            WHERE user_id = (SELECT id FROM users WHERE username = ?)
            """,
            (username,),
        )
        conn.commit()
    return screenshot_paths


def safe_remove_file(path: str) -> None:
    if not path:
        return
    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        return
