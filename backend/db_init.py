


import sqlite3, os
BASE = os.path.dirname(__file__)
DB = os.path.join(BASE, "app.db")

def init_db():
    if os.path.exists(DB):
        print("DB already exists:", DB)
        return

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password_hash TEXT,
        display_name TEXT,
        email TEXT
    );
    """)

    c.execute("""
    CREATE TABLE history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        payload TEXT,
        result_json TEXT
    );
    """)

    conn.commit()
    conn.close()
    print("DB initialized at", DB)

if __name__ == "__main__":
    init_db()
