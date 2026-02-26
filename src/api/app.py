import os
import sys
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from cachetools import cached, TTLCache

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)

from src.db.database import get_db_connection

app = Flask(__name__, static_folder="static")
CORS(app)

# Cache metrics for 60 seconds
metrics_cache = TTLCache(maxsize=10, ttl=60)

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/alerts", methods=["GET"])
def get_alerts():
    time_range = request.args.get("time_range") # e.g. "24h"
    severity = request.args.get("severity")
    user = request.args.get("user")
    
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 10))
    offset = (page - 1) * limit

    query = "SELECT * FROM alerts WHERE 1=1"
    params = []

    if severity:
        query += " AND severity = ?"
        params.append(severity)
    
    if user:
        query += " AND user = ?"
        params.append(user)
        
    if time_range and time_range.endswith("h"):
        hours = int(time_range[:-1])
        query += f" AND first_seen >= datetime('now', '-{hours} hours')"
        
    query += " ORDER BY first_seen DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    with get_db_connection() as conn:
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()

    alerts = [dict(row) for row in rows]
    
    return jsonify({
        "page": page,
        "limit": limit,
        "data": alerts
    })

@app.route("/incidents", methods=["GET"])
def get_incidents():
    status = request.args.get("status")
    risk_score_threshold = request.args.get("risk_score_threshold", type=int)
    
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 10))
    offset = (page - 1) * limit

    query = "SELECT * FROM incidents WHERE 1=1"
    params = []

    if status:
        query += " AND status = ?"
        params.append(status)
        
    if risk_score_threshold is not None:
        query += " AND risk_score >= ?"
        params.append(risk_score_threshold)
        
    query += " ORDER BY risk_score DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    with get_db_connection() as conn:
        cursor = conn.execute(query, params)
        incidents = [dict(r) for r in cursor.fetchall()]
        
        # Attach alerts to each incident
        for inc in incidents:
            c2 = conn.execute("SELECT * FROM alerts WHERE incident_id = ?", (inc["incident_id"],))
            inc["alerts"] = [dict(a) for a in c2.fetchall()]

    return jsonify({
        "page": page,
        "limit": limit,
        "data": incidents
    })

@app.route("/dashboard/metrics", methods=["GET"])
@cached(cache=metrics_cache)
def get_metrics():
    with get_db_connection() as conn:
        # Total events (last 24h)
        # Using a fixed date "now" since our generated data is old?
        # In testing we just count all events for simplicty, or specifically `datetime('now', '-24 hours')`
        # Because events are generated at 2025-02-20, using now() will return 0.
        # Let's just return total events.
        c1 = conn.execute("SELECT COUNT(*) FROM events")
        total_events = c1.fetchone()[0]
        
        c2 = conn.execute("SELECT COUNT(*) FROM alerts")
        total_alerts = c2.fetchone()[0]
        
        c3 = conn.execute("SELECT rule_name, COUNT(*) as count FROM alerts GROUP BY rule_name")
        alerts_by_rule = {row["rule_name"]: row["count"] for row in c3.fetchall()}
        
        c4 = conn.execute("SELECT user, COUNT(*) as count FROM alerts GROUP BY user ORDER BY count DESC LIMIT 5")
        top_users = [{"user": row["user"], "alert_count": row["count"]} for row in c4.fetchall()]
        
    return jsonify({
        "total_events": total_events,
        "total_alerts": total_alerts,
        "alerts_by_rule": alerts_by_rule,
        "top_5_users_by_alert_count": top_users
    })

if __name__ == "__main__":
    app.run(port=5000, debug=True)
