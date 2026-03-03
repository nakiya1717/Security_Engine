import sqlite3
import psycopg2
import os

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:1234@127.0.0.1:5432/security")

def migrate_data():
    sqlite_db = os.path.join(BASE_DIR, "security_engine.db")
    if not os.path.exists(sqlite_db):
        print(f"SQLite DB not found: {sqlite_db}")
        return

    lite_conn = sqlite3.connect(sqlite_db)
    lite_conn.row_factory = sqlite3.Row
    lite_cur = lite_conn.cursor()

    pg_conn = psycopg2.connect(DATABASE_URL)
    pg_cur = pg_conn.cursor()

    try:
        # Migrate Alerts
        print("Migrating Alerts...")
        lite_cur.execute("SELECT * FROM alerts")
        alerts = lite_cur.fetchall()
        
        pg_cur.executemany(
            """INSERT INTO alerts 
               (alert_id, rule_name, severity, "user", source_ip, first_seen, last_seen, event_count, incident_id)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (alert_id) DO NOTHING""",
            [(a["alert_id"], a["rule_name"], a["severity"], a["user"], a["source_ip"], 
              a["first_seen"], a["last_seen"], a["event_count"], a["incident_id"]) for a in alerts]
        )
        print(f"Migrated {len(alerts)} alerts.")

        # Migrate Incidents
        print("Migrating Incidents...")
        lite_cur.execute("SELECT * FROM incidents")
        incidents = lite_cur.fetchall()
        
        pg_cur.executemany(
            """INSERT INTO incidents 
               (incident_id, status, risk_score, created_at, updated_at)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (incident_id) DO NOTHING""",
            [(i["incident_id"], i["status"], i["risk_score"], i["created_at"], i["updated_at"]) for i in incidents]
        )
        print(f"Migrated {len(incidents)} incidents.")
        
        pg_conn.commit()
        print("Migration complete!")

    except Exception as e:
        print(f"Error: {e}")
        pg_conn.rollback()
    finally:
        lite_conn.close()
        pg_conn.close()

if __name__ == "__main__":
    migrate_data()
