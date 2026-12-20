"""
database.py — MediBot Database Layer
Run once to initialise:  python database.py
"""

import sqlite3
import os
from datetime import date

DB_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "medibot.db")


def create_database():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # TABLE 1 — sensor_readings
    c.execute("""
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            spo2       REAL    NOT NULL,
            heart_rate REAL    NOT NULL,
            timestamp  DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Add bp_sys and bp_dia columns if they don't exist yet
    # (safe to run even if they already exist)
    for col in ["bp_sys REAL DEFAULT NULL", "bp_dia REAL DEFAULT NULL"]:
        try:
            c.execute(f"ALTER TABLE sensor_readings ADD COLUMN {col}")
        except Exception:
            pass  # column already exists — that's fine

    # TABLE 2 — medicines
    c.execute("""
        CREATE TABLE IF NOT EXISTS medicines (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT NOT NULL,
            dose     TEXT NOT NULL,
            time     TEXT NOT NULL,
            taken    INTEGER DEFAULT 0,
            added_on DATE    DEFAULT CURRENT_DATE
        )
    """)

    # TABLE 3 — chat_history
    c.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            role      TEXT NOT NULL,
            message   TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Seed sample sensor data only if table is empty
    c.execute("SELECT COUNT(*) FROM sensor_readings")
    if c.fetchone()[0] == 0:
        c.executemany(
            "INSERT INTO sensor_readings (spo2, heart_rate, bp_sys, bp_dia) VALUES (?,?,?,?)",
            [(98.0,72,118,76),(97.5,75,120,78),(97.0,78,122,80),
             (96.5,80,119,77),(94.5,92,128,84)]
        )
        print("  ✅ Sample sensor readings inserted.")

    # Seed sample medicines only if table is empty
    c.execute("SELECT COUNT(*) FROM medicines")
    if c.fetchone()[0] == 0:
        c.executemany(
            "INSERT INTO medicines (name, dose, time, taken) VALUES (?,?,?,?)",
            [("Paracetamol","500 mg","08:00",1),
             ("Vitamin C",  "250 mg","13:00",1),
             ("Metformin",  "500 mg","20:00",0),
             ("Vitamin D",  "1000 IU","22:00",0)]
        )
        print("  ✅ Sample medicines inserted.")

    conn.commit()
    conn.close()
    print(f"  ✅ Database ready → {DB_NAME}")


# ── SENSOR FUNCTIONS ──────────────────────────────────────────

def get_latest_vitals():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # bp_sys / bp_dia may not exist in old DB — use safe SELECT
    try:
        c.execute("""
            SELECT spo2, heart_rate, bp_sys, bp_dia, timestamp
            FROM sensor_readings ORDER BY timestamp DESC LIMIT 1
        """)
        row = c.fetchone()
        conn.close()
        if row:
            return {"spo2": row[0], "heart_rate": row[1],
                    "bp_sys": row[2], "bp_dia": row[3], "timestamp": row[4]}
    except Exception:
        # Fallback for old schema without bp columns
        c.execute("""
            SELECT spo2, heart_rate, timestamp
            FROM sensor_readings ORDER BY timestamp DESC LIMIT 1
        """)
        row = c.fetchone()
        conn.close()
        if row:
            return {"spo2": row[0], "heart_rate": row[1],
                    "bp_sys": None, "bp_dia": None, "timestamp": row[2]}

    return {"spo2": None, "heart_rate": None,
            "bp_sys": None, "bp_dia": None, "timestamp": "—"}


def get_vitals_history(limit=20):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("""
            SELECT spo2, heart_rate, bp_sys, bp_dia, timestamp
            FROM sensor_readings ORDER BY timestamp DESC LIMIT ?
        """, (limit,))
        rows = c.fetchall()
        conn.close()
        return [{"spo2": r[0], "heart_rate": r[1],
                 "bp_sys": r[2], "bp_dia": r[3], "timestamp": r[4]}
                for r in reversed(rows)]
    except Exception:
        c.execute("""
            SELECT spo2, heart_rate, timestamp
            FROM sensor_readings ORDER BY timestamp DESC LIMIT ?
        """, (limit,))
        rows = c.fetchall()
        conn.close()
        return [{"spo2": r[0], "heart_rate": r[1],
                 "bp_sys": None, "bp_dia": None, "timestamp": r[2]}
                for r in reversed(rows)]


def add_sensor_reading(spo2, heart_rate, bp_sys=None, bp_dia=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO sensor_readings (spo2, heart_rate, bp_sys, bp_dia) VALUES (?,?,?,?)",
            (spo2, heart_rate, bp_sys, bp_dia)
        )
    except Exception:
        c.execute(
            "INSERT INTO sensor_readings (spo2, heart_rate) VALUES (?,?)",
            (spo2, heart_rate)
        )
    conn.commit()
    conn.close()


# ── MEDICINE FUNCTIONS ────────────────────────────────────────

def get_medicines():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Try today's medicines first; fall back to all medicines
    c.execute("""
        SELECT id, name, dose, time, taken FROM medicines
        WHERE added_on = ? ORDER BY time ASC
    """, (date.today().isoformat(),))
    rows = c.fetchall()
    if not rows:
        c.execute("SELECT id, name, dose, time, taken FROM medicines ORDER BY time ASC")
        rows = c.fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "dose": r[2],
             "time": r[3], "taken": bool(r[4])} for r in rows]


def add_medicine(name, dose, time_str):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO medicines (name, dose, time) VALUES (?,?,?)",
              (name, dose, time_str))
    conn.commit()
    conn.close()


def mark_medicine_taken(med_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE medicines SET taken=1 WHERE id=?", (med_id,))
    conn.commit()
    conn.close()


def delete_medicine(med_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM medicines WHERE id=?", (med_id,))
    conn.commit()
    conn.close()


# ── CHAT FUNCTIONS ────────────────────────────────────────────

def save_chat_message(role, message):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO chat_history (role, message) VALUES (?,?)", (role, message))
    conn.commit()
    conn.close()


def get_chat_history(limit=50):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        SELECT role, message, timestamp FROM chat_history
        ORDER BY timestamp DESC LIMIT ?
    """, (limit,))
    rows = c.fetchall()
    conn.close()
    return [{"role": r[0], "message": r[1], "time": r[2]}
            for r in reversed(rows)]


def clear_chat_history():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM chat_history")
    conn.commit()
    conn.close()


if __name__ == "__main__":
    print("\n🔧  Setting up MediBot database...")
    create_database()
