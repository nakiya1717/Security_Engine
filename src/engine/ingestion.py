import os
import csv
import json
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)

from src.db.database import get_db_connection, get_cursor, init_db


def load_users():
    users_path = os.path.join(BASE_DIR, "users.csv")
    if not os.path.exists(users_path):
        print(f"users.csv not found at {users_path}")
        return

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        with open(users_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            users = [(row["username"], row["department"], int(row["risk_score"])) for row in reader]

        cur.executemany(
            """INSERT INTO users (username, department, risk_score) VALUES (%s, %s, %s)
               ON CONFLICT (username) DO UPDATE
               SET department = EXCLUDED.department,
                   risk_score = EXCLUDED.risk_score""",
            users
        )
        conn.commit()
        print(f"Ingested {len(users)} users.")
    finally:
        conn.close()


def load_events():
    events_path = os.path.join(BASE_DIR, "events.json")
    if not os.path.exists(events_path):
        print(f"events.json not found at {events_path}")
        return

    with open(events_path, "r", encoding="utf-8") as f:
        events_data = json.load(f)

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        events = []
        for e in events_data:
            events.append((
                e["event_id"],
                e["timestamp"],
                e["user"],
                e["source_ip"],
                e["destination_ip"],
                e["event_type"],
                e["status"],
                e["geo"],
                e["host"]
            ))

        cur.executemany(
            """INSERT INTO events
               (event_id, timestamp, "user", source_ip, destination_ip, event_type, status, geo, host)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (event_id) DO NOTHING""",
            events
        )
        conn.commit()
        print(f"Ingested {len(events)} events.")
    finally:
        conn.close()


def run_ingestion():
    print("Initializing Database...")
    init_db()

    print("Loading Users...")
    load_users()

    print("Loading Events...")
    load_events()


if __name__ == "__main__":
    run_ingestion()
