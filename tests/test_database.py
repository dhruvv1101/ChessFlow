import sqlite3

import database


def test_init_db_creates_game_history_table(tmp_path):
    db_path = tmp_path / "users.db"
    database.init_db(str(db_path))

    conn = sqlite3.connect(db_path)
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'game_history'"
    ).fetchone()
    conn.close()

    assert row is not None


def test_add_user_hashes_password(tmp_path):
    db_path = tmp_path / "users.db"
    database.init_db(str(db_path))

    result = database.add_user("alice", "secret123", db_path=str(db_path))

    assert "successfully" in result

    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT password FROM users WHERE username = ?", ("alice",)).fetchone()
    conn.close()

    assert row is not None
    assert row[0] != "secret123"


def test_login_accepts_hashed_password(tmp_path):
    db_path = tmp_path / "users.db"
    database.init_db(str(db_path))
    database.add_user("alice", "secret123", db_path=str(db_path))

    user = database.login_user("alice", "secret123", db_path=str(db_path))

    assert user is not None
    assert user["username"] == "alice"


def test_login_migrates_plaintext_password(tmp_path):
    db_path = tmp_path / "users.db"
    database.init_db(str(db_path))

    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO users (username, password, profile) VALUES (?, ?, ?)",
        ("legacy", "plainpass", "standard"),
    )
    conn.commit()
    conn.close()

    user = database.login_user("legacy", "plainpass", db_path=str(db_path))

    assert user is not None

    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT password FROM users WHERE username = ?", ("legacy",)).fetchone()
    conn.close()

    assert row is not None
    assert row[0] != "plainpass"


def test_create_and_list_history_for_user(tmp_path):
    db_path = tmp_path / "users.db"
    database.init_db(str(db_path))
    database.add_user("alice", "secret123", db_path=str(db_path))
    database.add_user("bob", "secret123", db_path=str(db_path))

    database.create_history_entry(
        username="alice",
        created_at="2026-06-25T10:00:00+00:00",
        screenshot_path="/tmp/alice-1.png",
        current_fen="fen-a",
        flipped_fen="fen-b",
        current_best_moves=[{"move": "e2e4", "score": "Eval: 0.50"}],
        current_future_moves=["e2e4", "e7e5"],
        flipped_best_moves=[{"move": "e7e5", "score": "Eval: -0.50"}],
        flipped_future_moves=["e7e5", "e2e4"],
        summary="Best move e2e4 (Eval: 0.50)",
        db_path=str(db_path),
    )
    database.create_history_entry(
        username="bob",
        created_at="2026-06-25T10:01:00+00:00",
        screenshot_path="/tmp/bob-1.png",
        current_fen="fen-c",
        flipped_fen="fen-d",
        current_best_moves=[{"move": "d2d4", "score": "Eval: 0.20"}],
        current_future_moves=["d2d4"],
        flipped_best_moves=[{"move": "d7d5", "score": "Eval: -0.20"}],
        flipped_future_moves=["d7d5"],
        summary="Best move d2d4 (Eval: 0.20)",
        db_path=str(db_path),
    )

    history = database.list_history_for_user("alice", db_path=str(db_path))

    assert len(history) == 1
    assert history[0]["summary"] == "Best move e2e4 (Eval: 0.50)"
    assert history[0]["current_best_moves"][0]["move"] == "e2e4"


def test_delete_history_entry_returns_screenshot_path(tmp_path):
    db_path = tmp_path / "users.db"
    database.init_db(str(db_path))
    database.add_user("alice", "secret123", db_path=str(db_path))

    entry_id = database.create_history_entry(
        username="alice",
        created_at="2026-06-25T10:00:00+00:00",
        screenshot_path="/tmp/alice-1.png",
        current_fen="fen-a",
        flipped_fen="fen-b",
        current_best_moves=[{"move": "e2e4", "score": "Eval: 0.50"}],
        current_future_moves=["e2e4", "e7e5"],
        flipped_best_moves=[{"move": "e7e5", "score": "Eval: -0.50"}],
        flipped_future_moves=["e7e5", "e2e4"],
        summary="Best move e2e4 (Eval: 0.50)",
        db_path=str(db_path),
    )

    screenshot_path = database.delete_history_entry(entry_id, "alice", db_path=str(db_path))
    history = database.list_history_for_user("alice", db_path=str(db_path))

    assert screenshot_path == "/tmp/alice-1.png"
    assert history == []


def test_delete_all_history_for_user_is_scoped(tmp_path):
    db_path = tmp_path / "users.db"
    database.init_db(str(db_path))
    database.add_user("alice", "secret123", db_path=str(db_path))
    database.add_user("bob", "secret123", db_path=str(db_path))

    database.create_history_entry(
        username="alice",
        created_at="2026-06-25T10:00:00+00:00",
        screenshot_path="/tmp/alice-1.png",
        current_fen="fen-a",
        flipped_fen="fen-b",
        current_best_moves=[{"move": "e2e4", "score": "Eval: 0.50"}],
        current_future_moves=["e2e4"],
        flipped_best_moves=[{"move": "e7e5", "score": "Eval: -0.50"}],
        flipped_future_moves=["e7e5"],
        summary="Best move e2e4 (Eval: 0.50)",
        db_path=str(db_path),
    )
    database.create_history_entry(
        username="bob",
        created_at="2026-06-25T10:01:00+00:00",
        screenshot_path="/tmp/bob-1.png",
        current_fen="fen-c",
        flipped_fen="fen-d",
        current_best_moves=[{"move": "d2d4", "score": "Eval: 0.20"}],
        current_future_moves=["d2d4"],
        flipped_best_moves=[{"move": "d7d5", "score": "Eval: -0.20"}],
        flipped_future_moves=["d7d5"],
        summary="Best move d2d4 (Eval: 0.20)",
        db_path=str(db_path),
    )

    removed_paths = database.delete_all_history_for_user("alice", db_path=str(db_path))

    assert removed_paths == ["/tmp/alice-1.png"]
    assert database.list_history_for_user("alice", db_path=str(db_path)) == []
    assert len(database.list_history_for_user("bob", db_path=str(db_path))) == 1
