# database.py
import sqlite3
from datetime import datetime

def init_db():
    conn = sqlite3.connect('khonabot.db', check_same_thread=False)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            language TEXT DEFAULT 'tj',
            role TEXT DEFAULT 'user',
            is_verified INTEGER DEFAULT 0,
            created_at TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER,
            city TEXT,
            district TEXT,
            type TEXT,
            price INTEGER,
            description TEXT,
            photo_ids TEXT,
            status TEXT DEFAULT 'pending',
            is_verified_owner INTEGER DEFAULT 0,
            secret_code TEXT,
            created_at TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reported_user_id INTEGER,
            reporter_id INTEGER,
            reason TEXT,
            handled INTEGER DEFAULT 0
        )
    ''')

    conn.commit()
    return conn