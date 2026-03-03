import os
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(BASE_DIR, ".env"))

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/security_engine")


def get_db_connection():
    """Return a new psycopg2 connection with dict-like cursor factory."""
    conn = psycopg2.connect(DATABASE_URL)
    return conn


def get_cursor(conn):
    """Return a RealDictCursor so rows behave like dicts."""
    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)


def init_db():
    """Create all tables and indexes if they don't exist."""
    conn = get_db_connection()
    try:
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username    TEXT PRIMARY KEY,
                department  TEXT,
                risk_score  INTEGER
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id        TEXT PRIMARY KEY,
                timestamp       TIMESTAMPTZ,
                "user"          TEXT,
                source_ip       TEXT,
                destination_ip  TEXT,
                event_type      TEXT,
                status          TEXT,
                geo             TEXT,
                host            TEXT
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                alert_id    TEXT PRIMARY KEY,
                rule_name   TEXT,
                severity    TEXT,
                "user"      TEXT,
                source_ip   TEXT,
                first_seen  TIMESTAMPTZ,
                last_seen   TIMESTAMPTZ,
                event_count INTEGER,
                incident_id TEXT
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                status      TEXT,
                risk_score  INTEGER,
                created_at  TIMESTAMPTZ,
                updated_at  TIMESTAMPTZ
            )
        """)

        cur.execute('CREATE INDEX IF NOT EXISTS idx_events_user_time   ON events("user", timestamp)')
        cur.execute("CREATE INDEX IF NOT EXISTS idx_events_src_ip_time  ON events(source_ip, timestamp)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_events_type_status  ON events(event_type, status)")

        cur.execute('CREATE INDEX IF NOT EXISTS idx_alerts_user        ON alerts("user")')
        cur.execute("CREATE INDEX IF NOT EXISTS idx_alerts_src_ip      ON alerts(source_ip)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_alerts_incident    ON alerts(incident_id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_incidents_status   ON incidents(status)")

        conn.commit()
        print("Database initialized successfully")
    finally:
        conn.close()
