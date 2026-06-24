import sqlite3
from werkzeug.security import check_password_hash, generate_password_hash

PASSWORD_HASH_METHOD = "pbkdf2:sha256"

def init_db(db_path="data/users.db"):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    # Create users table if not exists
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            profile TEXT DEFAULT 'standard'
        )
    """)
    conn.commit()
    conn.close()


def add_user(username, password, profile="standard", db_path="data/users.db"):
    try:
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        password_hash = generate_password_hash(password, method=PASSWORD_HASH_METHOD)
        c.execute("INSERT INTO users (username, password, profile) VALUES (?, ?, ?)",
                  (username, password_hash, profile))
        conn.commit()
        conn.close()
        return "User added successfully ✅"
    except sqlite3.IntegrityError:
        return "Username already exists ❌"


def login_user(username, password, db_path="data/users.db"):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=?", (username,))
    user = c.fetchone()

    if not user:
        conn.close()
        return None

    stored_password = user[2]
    if stored_password == password:
        updated_hash = generate_password_hash(password, method=PASSWORD_HASH_METHOD)
        c.execute("UPDATE users SET password=? WHERE id=?", (updated_hash, user[0]))
        conn.commit()
        c.execute("SELECT * FROM users WHERE id=?", (user[0],))
        user = c.fetchone()
        conn.close()
        return user

    if check_password_hash(stored_password, password):
        conn.close()
        return user

    conn.close()
    return None
