import sqlite3

import sqlite3

def init_db(db_path="data/users.db"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS users (
                        username TEXT PRIMARY KEY,
                        password TEXT,
                        profile TEXT)""")
    conn.commit()
    conn.close()


def add_user(username, password, profile):
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username, password, profile) VALUES (?, ?, ?)", 
                  (username, password, profile))
        conn.commit()
    except Exception as e:
        return str(e)
    finally:
        conn.close()
    return "User created successfully!"

def login_user(username, password):
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = c.fetchone()
    conn.close()
    return user
