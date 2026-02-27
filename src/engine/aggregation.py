import os
import sys
import uuid
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)

from src.db.database import get_db_connection

def calculate_incident_score(alerts):
    score = 0
    weights = {"Critical": 100, "High": 80, "Medium": 50, "Low": 20}
    for a in alerts:
        score += weights.get(a["severity"], 10)
    return score

def run_aggregation():
    print("Running incident aggregation...")
    with get_db_connection() as conn:
        cursor = conn.execute("SELECT * FROM alerts WHERE incident_id IS NULL ORDER BY first_seen ASC")
        unassigned_alerts = [dict(row) for row in cursor.fetchall()]
        
        incidents_created = 0
        incidents_updated = 0
        
        for alert in unassigned_alerts:
            query = """
                SELECT i.incident_id, MAX(a.last_seen) as max_last_seen 
                FROM incidents i
                JOIN alerts a ON i.incident_id = a.incident_id
                WHERE i.status = 'open' AND (a.user = ? OR a.source_ip = ?)
                GROUP BY i.incident_id
            """
            
            cursor = conn.execute(query, (alert["user"], alert["source_ip"]))
            candidate_incidents = cursor.fetchall()
            
            fmt = "%Y-%m-%d %H:%M:%S"
            alert_time = datetime.strptime(alert["first_seen"], fmt)
            
            target_incident_id = None
            for ci in candidate_incidents:
                if ci["max_last_seen"]:
                    inc_time = datetime.strptime(ci["max_last_seen"], fmt)
                    if abs((alert_time - inc_time).total_seconds()) <= 3600:
                        target_incident_id = ci["incident_id"]
                        break
            
            if target_incident_id:
                conn.execute("UPDATE alerts SET incident_id = ? WHERE alert_id = ?", (target_incident_id, alert["alert_id"]))
                
                cursor = conn.execute("SELECT severity FROM alerts WHERE incident_id = ?", (target_incident_id,))
                alerts_for_incident = cursor.fetchall()
                new_score = calculate_incident_score(alerts_for_incident)
                
                conn.execute(
                    "UPDATE incidents SET updated_at = ?, risk_score = ? WHERE incident_id = ?", 
                    (alert["last_seen"], new_score, target_incident_id)
                )
                incidents_updated += 1
            else:
                target_incident_id = str(uuid.uuid4())
                initial_score = calculate_incident_score([alert])
                conn.execute(
                    "INSERT INTO incidents (incident_id, status, risk_score, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (target_incident_id, "open", initial_score, alert["first_seen"], alert["last_seen"])
                )
                conn.execute("UPDATE alerts SET incident_id = ? WHERE alert_id = ?", (target_incident_id, alert["alert_id"]))
                incidents_created += 1

        conn.commit()
        print(f"Created {incidents_created} new incidents.")
        print(f"Updated {incidents_updated} existing incidents.")

if __name__ == "__main__":
    run_aggregation()
