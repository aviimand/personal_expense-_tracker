import sqlite3
import os
from pathlib import Path

# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATABASE_DIR = BASE_DIR / "database"

DATABASE_DIR.mkdir(exist_ok=True)

DATABASE_PATH = DATABASE_DIR / "expenses.db"


# ==========================================
# DATABASE CONNECTION
# ==========================================

def connect_db():

    conn = sqlite3.connect(DATABASE_PATH)

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# ==========================================
# CREATE TABLES
# ==========================================

def create_table():

    conn = connect_db()
    cursor = conn.cursor()

    # USERS TABLE

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            username TEXT UNIQUE NOT NULL,

            password_hash TEXT NOT NULL,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP

        )
    """)

    # TRANSACTIONS TABLE

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            title TEXT NOT NULL,

            amount REAL NOT NULL,

            category TEXT NOT NULL,

            transaction_type TEXT NOT NULL,

            date TEXT NOT NULL

        )
    """)

    # MIGRATION: ADD USER ID TO EXISTING TRANSACTIONS

    cursor.execute("PRAGMA table_info(transactions)")

    columns = [
        column[1]
        for column in cursor.fetchall()
    ]

    if "user_id" not in columns:

        cursor.execute("""
            ALTER TABLE transactions
            ADD COLUMN user_id INTEGER REFERENCES users(id)
        """)

    # BUDGET TABLE

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budgets (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            month TEXT NOT NULL,

            amount REAL NOT NULL,

            UNIQUE(user_id, month),

            FOREIGN KEY(user_id)
            REFERENCES users(id)
            ON DELETE CASCADE

        )
    """)

    conn.commit()
    conn.close()

    print("Database upgraded successfully!")


# ==========================================
# RUN DATABASE
# ==========================================

if __name__ == "__main__":

    create_table()
    
