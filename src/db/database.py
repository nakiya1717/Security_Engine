import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(BASE_DIR, "security_engine.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db_connection() as conn:
        # Create users table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                department TEXT,
                risk_score INTEGER
            )
        """)
        
        # Create events table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                timestamp DATETIME,
                user TEXT,
                source_ip TEXT,
                destination_ip TEXT,
                event_type TEXT,
                status TEXT,
                geo TEXT,
                host TEXT
            )
        """)
        
        # Alerts table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                alert_id TEXT PRIMARY KEY,
                rule_name TEXT,
                severity TEXT,
                user TEXT,
                source_ip TEXT,
                first_seen DATETIME,
                last_seen DATETIME,
                event_count INTEGER,
                incident_id TEXT
            )
        """)
        
        # Incidents table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                status TEXT,
                risk_score INTEGER,
                created_at DATETIME,
                updated_at DATETIME
            )
        """)

        # Indexes for optimization
        conn.execute("CREATE INDEX IF NOT EXISTS idx_events_user_time ON events(user, timestamp)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_events_src_ip_time ON events(source_ip, timestamp)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_events_type_status ON events(event_type, status)")
        
        conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_user ON alerts(user)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_src_ip ON alerts(source_ip)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_incident ON alerts(incident_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status)")

        conn.commit()
