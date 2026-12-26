import sqlite3
from pathlib import Path

from password_security import migrate_plaintext_passwords


def initialize_database(connection=None):
    if connection is None:
        database_path = Path(__file__).with_name("counseling.db")
        connection = sqlite3.connect(database_path)

    cursor = connection.cursor()
    cursor.execute(
        '''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            id_number TEXT,
            email TEXT UNIQUE,
            password TEXT,
            account_type TEXT DEFAULT "Student"
        )'''
    )
    cursor.execute(
        '''CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT,
            age INTEGER,
            gender TEXT,
            course TEXT,
            year_level TEXT,
            section TEXT,
            date TEXT,
            time TEXT,
            place TEXT,
            reason TEXT,
            status TEXT DEFAULT "Pending",
            FOREIGN KEY (user_id) REFERENCES users(id)
        )'''
    )

    # Rename the original demo BSIT login while preserving its user ID and bookings.
    cursor.execute(
        "UPDATE users SET email=?, course='BSIT' WHERE email=? AND NOT EXISTS (SELECT 1 FROM users WHERE email=?)",
        ("it.student@aclcbukidnon.com", "student@aclcbukidnon.com", "it.student@aclcbukidnon.com"),
    )
    cursor.execute(
        "UPDATE bookings SET course='BSIT' WHERE user_id=(SELECT id FROM users WHERE email=?)",
        ("it.student@aclcbukidnon.com",),
    )

    cursor.execute("PRAGMA table_info(bookings)")
    booking_columns = {column[1] for column in cursor.fetchall()}
    if "age" not in booking_columns:
        cursor.execute("ALTER TABLE bookings ADD COLUMN age INTEGER DEFAULT 0")
    if "gender" not in booking_columns:
        cursor.execute("ALTER TABLE bookings ADD COLUMN gender TEXT DEFAULT 'N/A'")

    cursor.execute("PRAGMA table_info(users)")
    user_columns = {column[1] for column in cursor.fetchall()}
    for column, definition in (("age", "INTEGER"), ("birthday", "TEXT"), ("course", "TEXT"), ("section", "TEXT")):
        if column not in user_columns:
            cursor.execute(f"ALTER TABLE users ADD COLUMN {column} {definition}")

    migrate_plaintext_passwords(connection)
    connection.commit()
    return connection
