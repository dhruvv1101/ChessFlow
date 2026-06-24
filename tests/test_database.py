import sqlite3

import database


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
    assert user[1] == "alice"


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
