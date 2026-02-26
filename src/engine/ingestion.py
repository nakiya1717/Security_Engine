import os
import csv
import json
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)

from src.db.database import get_db_connection, init_db

def load_users():
    users_path = os.path.join(BASE_DIR, "users.csv")
    if not os.path.exists(users_path):
        print(f"users.csv not found at {users_path}")
        return
    
    with get_db_connection() as conn:
        with open(users_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            users = [(row["username"], row["department"], int(row["risk_score"])) for row in reader]
            
            conn.executemany(
                "INSERT OR REPLACE INTO users (username, department, risk_score) VALUES (?, ?, ?)",
                users
            )
        conn.commit()
        print(f"Ingested {len(users)} users.")

def load_events():
    events_path = os.path.join(BASE_DIR, "events.json")
    if not os.path.exists(events_path):
        print(f"events.json not found at {events_path}")
        return

    with open(events_path, "r", encoding="utf-8") as f:
        events_data = json.load(f)

    with get_db_connection() as conn:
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
            
        conn.executemany(
            """INSERT OR IGNORE INTO events 
               (event_id, timestamp, user, source_ip, destination_ip, event_type, status, geo, host) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            events
        )
        conn.commit()
        print(f"Ingested {len(events)} events.")

def run_ingestion():
    print("Initializing Database...")
    init_db()
    
    print("Loading Users...")
    load_users()
    
    print("Loading Events...")
    load_events()

if __name__ == "__main__":
    run_ingestion()
