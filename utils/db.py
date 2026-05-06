import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "meditrack.db"


def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db(df: pd.DataFrame):
    con = get_connection()
    df.to_sql("appointments", con, if_exists="replace", index=False)
    con.execute("""
        CREATE INDEX IF NOT EXISTS idx_city   ON appointments(city);
    """)
    con.execute("""
        CREATE INDEX IF NOT EXISTS idx_dept   ON appointments(department);
    """)
    con.execute("""
        CREATE INDEX IF NOT EXISTS idx_date   ON appointments(appointment_date);
    """)
    con.commit()
    con.close()


def db_exists() -> bool:
    if not DB_PATH.exists():
        return False
    con = get_connection()
    cur = con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='appointments'")
    exists = cur.fetchone() is not None
    con.close()
    return exists


def query(sql: str, params=()) -> pd.DataFrame:
    con = get_connection()
    df = pd.read_sql_query(sql, con, params=params)
    con.close()
    return df


def load_all() -> pd.DataFrame:
    df = query("SELECT * FROM appointments")
    df["appointment_date"] = pd.to_datetime(df["appointment_date"])
    return df
