import os
import sys
import uuid
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)

from src.db.database import get_db_connection

def generate_alerts(conn, rule_name, severity, rows):
    alerts_to_insert = []
    for row in rows:
        alert_id = str(uuid.uuid4())
        alerts_to_insert.append((
            alert_id,
            rule_name,
            severity,
            row["user"],
            row["source_ip"],
            row["first_seen"],
            row["last_seen"],
            row.get("event_count", 0),
            None # incident_id initialised as None
        ))
    
    if alerts_to_insert:
        conn.executemany(
            """INSERT INTO alerts (alert_id, rule_name, severity, user, source_ip, first_seen, last_seen, event_count, incident_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            alerts_to_insert
        )
        print(f"Generated {len(alerts_to_insert)} alerts for {rule_name}.")

def run_rule_1(conn):
    query = """
        SELECT 
            e1.source_ip, 
            e1.user, 
            COUNT(e2.event_id) as event_count,
            MIN(e2.timestamp) as first_seen,
            MAX(e2.timestamp) as last_seen
        FROM events e1
        JOIN events e2 ON e1.source_ip = e2.source_ip AND e1.user = e2.user
            AND e2.timestamp >= e1.timestamp 
            AND e2.timestamp <= datetime(e1.timestamp, '+5 minutes')
        WHERE e1.event_type = 'login_failed' AND e2.event_type = 'login_failed'
        GROUP BY e1.event_id
        HAVING event_count > 5
    """
    cursor = conn.execute(query)
    rows = cursor.fetchall()
        
    deduped = {}
    for r in rows:
        key = (r["source_ip"], r["user"])
        if key not in deduped:
            deduped[key] = dict(r)
            
    generate_alerts(conn, "Brute Force Login", "High", list(deduped.values()))

def run_rule_2(conn):
    query = """
        SELECT 
            e1.user, 
            e1.source_ip, 
            e1.timestamp as first_seen,
            e2.timestamp as last_seen,
            2 as event_count
        FROM events e1
        JOIN events e2 ON e1.user = e2.user
            AND e2.timestamp > e1.timestamp
            AND e2.timestamp <= datetime(e1.timestamp, '+30 minutes')
        WHERE e1.event_type IN ('login_success', 'api_access') 
          AND e2.event_type IN ('login_success', 'api_access')
          AND e1.geo != e2.geo
    """
    cursor = conn.execute(query)
    rows = cursor.fetchall()
        
    deduped = {}
    for r in rows:
        key = r["user"]
        if key not in deduped:
            deduped[key] = dict(r)
            
    generate_alerts(conn, "Impossible Travel", "Critical", list(deduped.values()))

def run_rule_3(conn):
    query_a = """
        SELECT 
            e.user,
            e.source_ip,
            COUNT(e.event_id) as event_count,
            MIN(e.timestamp) as first_seen,
            MAX(e.timestamp) as last_seen
        FROM events e
        JOIN users u ON e.user = u.username
        WHERE u.risk_score > 80 AND e.event_type = 'login_failed'
        GROUP BY e.user, e.source_ip
        HAVING COUNT(e.event_id) > 2
    """
    
    query_b = """
        SELECT
            e1.user,
            e1.source_ip,
            COUNT(DISTINCT e2.host) as unique_hosts,
            MIN(e2.timestamp) as first_seen,
            MAX(e2.timestamp) as last_seen
        FROM events e1
        JOIN events e2 ON e1.user = e2.user 
            AND e2.timestamp >= e1.timestamp 
            AND e2.timestamp <= datetime(e1.timestamp, '+10 minutes')
        JOIN users u ON e1.user = u.username
        WHERE u.risk_score > 80
        GROUP BY e1.event_id
        HAVING unique_hosts > 3
    """
    
    cursor_a = conn.execute(query_a)
    rows_a = cursor_a.fetchall()
        
    cursor_b = conn.execute(query_b)
    rows_b = cursor_b.fetchall()
        
    alerts_to_make = []
    
    deduped_a = {}
    for r in rows_a:
        deduped_a[r["user"]] = dict(r)
    alerts_to_make.extend(deduped_a.values())

    deduped_b = {}
    for r in rows_b:
        d = dict(r)
        d["event_count"] = d.pop("unique_hosts")
        if d["user"] not in deduped_b:
            deduped_b[d["user"]] = d
        
    alerts_to_make.extend(deduped_b.values())
    
    generate_alerts(conn, "High-Risk User Activity", "Medium", alerts_to_make)

def run_all_rules():
    print("Running detection rules engine...")
    with get_db_connection() as conn:
        conn.execute("DELETE FROM alerts")
        
        run_rule_1(conn)
        run_rule_2(conn)
        run_rule_3(conn)
        
        conn.commit()

if __name__ == "__main__":
    run_all_rules()
