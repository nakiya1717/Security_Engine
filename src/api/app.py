import os
import sys
import uuid
from datetime import datetime, timezone
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from cachetools import cached, TTLCache

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)

from src.db.database import get_db_connection, get_cursor

app = Flask(__name__, static_folder="static")
CORS(app)

metrics_cache = TTLCache(maxsize=10, ttl=60)

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/alerts", methods=["GET"])
def get_alerts():
    time_range = request.args.get("time_range")
    severity   = request.args.get("severity")
    user       = request.args.get("user")

    page   = int(request.args.get("page", 1))
    limit  = int(request.args.get("limit", 10))
    offset = (page - 1) * limit

    conditions = ["1=1"]
    params = []

    if severity:
        conditions.append("severity = %s")
        params.append(severity)

    if user:
        conditions.append('"user" = %s')
        params.append(user)

    if time_range and time_range.endswith("h"):
        hours = int(time_range[:-1])
        conditions.append(f"first_seen >= NOW() - INTERVAL '{hours} hours'")

    where = " AND ".join(conditions)
    query = f'SELECT * FROM alerts WHERE {where} ORDER BY first_seen DESC LIMIT %s OFFSET %s'
    params.extend([limit, offset])

    conn = get_db_connection()
    try:
        cur = get_cursor(conn)
        cur.execute(query, params)
        alerts = [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()

    return jsonify({"page": page, "limit": limit, "data": alerts})


@app.route("/incidents", methods=["GET"])
def get_incidents():
    status              = request.args.get("status")
    risk_score_threshold = request.args.get("risk_score_threshold", type=int)

    page   = int(request.args.get("page", 1))
    limit  = int(request.args.get("limit", 10))
    offset = (page - 1) * limit

    conditions = ["1=1"]
    params = []

    if status:
        conditions.append("status = %s")
        params.append(status)

    if risk_score_threshold is not None:
        conditions.append("risk_score >= %s")
        params.append(risk_score_threshold)

    where = " AND ".join(conditions)
    query = f"SELECT * FROM incidents WHERE {where} ORDER BY risk_score DESC LIMIT %s OFFSET %s"
    params.extend([limit, offset])

    conn = get_db_connection()
    try:
        cur = get_cursor(conn)
        cur.execute(query, params)
        incidents = [dict(r) for r in cur.fetchall()]

        for inc in incidents:
            cur.execute('SELECT * FROM alerts WHERE incident_id = %s', (inc["incident_id"],))
            inc["alerts"] = [dict(a) for a in cur.fetchall()]
    finally:
        conn.close()

    return jsonify({"page": page, "limit": limit, "data": incidents})


@app.route("/dashboard/metrics", methods=["GET"])
def get_metrics():
    cache_key = "metrics"
    if cache_key in metrics_cache:
        return jsonify(metrics_cache[cache_key])

    conn = get_db_connection()
    try:
        cur = get_cursor(conn)

        cur.execute("SELECT COUNT(*) AS cnt FROM events")
        total_events = cur.fetchone()["cnt"]

        cur.execute("SELECT COUNT(*) AS cnt FROM alerts")
        total_alerts = cur.fetchone()["cnt"]

        cur.execute('SELECT rule_name, COUNT(*) AS count FROM alerts GROUP BY rule_name')
        alerts_by_rule = {row["rule_name"]: row["count"] for row in cur.fetchall()}

        cur.execute(
            'SELECT "user", COUNT(*) AS count FROM alerts GROUP BY "user" ORDER BY count DESC LIMIT 5'
        )
        top_users = [{"user": row["user"], "alert_count": row["count"]} for row in cur.fetchall()]

        cur.execute("SELECT COUNT(*) AS cnt FROM incidents WHERE status = 'open'")
        open_incidents = cur.fetchone()["cnt"]
    finally:
        conn.close()

    result = {
        "total_events":              total_events,
        "total_alerts":              total_alerts,
        "open_incidents":            open_incidents,
        "alerts_by_rule":            alerts_by_rule,
        "top_5_users_by_alert_count": top_users,
    }
    metrics_cache[cache_key] = result
    return jsonify(result)


def _clear_metrics_cache():
    metrics_cache.clear()

@app.route("/events/recent", methods=["GET"])
def get_recent_events():
    """Return the 50 most recent events for the context dropdown."""
    conn = get_db_connection()
    try:
        cur = get_cursor(conn)
        cur.execute("SELECT * FROM events ORDER BY timestamp DESC LIMIT 50")
        events = [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()
    return jsonify({"data": events})


@app.route("/events", methods=["POST"])
def create_event():
    """Inject a new security event directly into PostgreSQL."""
    data = request.get_json(force=True)

    event_id       = data.get("event_id")       or str(uuid.uuid4())
    timestamp      = data.get("timestamp")       or datetime.now(timezone.utc).isoformat()
    user           = data.get("user",    "")
    source_ip      = data.get("source_ip",      "")
    destination_ip = data.get("destination_ip", "")
    event_type     = data.get("event_type",     "")
    status         = data.get("status",         "")
    geo            = data.get("geo",            "")
    host           = data.get("host",           "")

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO events
               (event_id, timestamp, "user", source_ip, destination_ip, event_type, status, geo, host)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (event_id) DO NOTHING""",
            (event_id, timestamp, user, source_ip, destination_ip, event_type, status, geo, host)
        )
        conn.commit()
    finally:
        conn.close()

    _clear_metrics_cache()
    return jsonify({"success": True, "event_id": event_id}), 201


@app.route("/alerts", methods=["POST"])
def create_alert():
    """Inject a new alert directly into PostgreSQL."""
    data = request.get_json(force=True)

    alert_id    = data.get("alert_id")    or str(uuid.uuid4())
    rule_name   = data.get("rule_name",   "")
    severity    = data.get("severity",    "Medium")
    user        = data.get("user",        "")
    source_ip   = data.get("source_ip",   "")
    first_seen  = data.get("first_seen")  or datetime.now(timezone.utc).isoformat()
    last_seen   = data.get("last_seen")   or first_seen
    event_count = int(data.get("event_count", 1))
    incident_id = data.get("incident_id", "")

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO alerts
               (alert_id, rule_name, severity, "user", source_ip,
                first_seen, last_seen, event_count, incident_id)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (alert_id) DO NOTHING""",
            (alert_id, rule_name, severity, user, source_ip,
             first_seen, last_seen, event_count, incident_id)
        )
        conn.commit()
    finally:
        conn.close()

    _clear_metrics_cache()
    return jsonify({"success": True, "alert_id": alert_id}), 201


@app.route("/incidents", methods=["POST"])
def create_incident():
    """Inject a new incident directly into PostgreSQL."""
    data = request.get_json(force=True)

    incident_id = data.get("incident_id") or str(uuid.uuid4())
    status      = data.get("status",      "open")
    risk_score  = int(data.get("risk_score", 0))
    now         = datetime.now(timezone.utc).isoformat()
    created_at  = data.get("created_at")  or now
    updated_at  = data.get("updated_at")  or now

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO incidents
               (incident_id, status, risk_score, created_at, updated_at)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (incident_id) DO NOTHING""",
            (incident_id, status, risk_score, created_at, updated_at)
        )
        conn.commit()
    finally:
        conn.close()

    _clear_metrics_cache()
    return jsonify({"success": True, "incident_id": incident_id}), 201


@app.route("/users", methods=["POST"])
def create_user():
    """Add or update a user directly in PostgreSQL."""
    data = request.get_json(force=True)

    username   = data.get("username", "").strip()
    department = data.get("department", "")
    risk_score = int(data.get("risk_score", 0))

    if not username:
        return jsonify({"success": False, "error": "username is required"}), 400

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO users (username, department, risk_score)
               VALUES (%s, %s, %s)
               ON CONFLICT (username) DO UPDATE
               SET department = EXCLUDED.department,
                   risk_score = EXCLUDED.risk_score""",
            (username, department, risk_score)
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify({"success": True, "username": username}), 201


@app.route("/users", methods=["GET"])
def get_users():
    """List all users."""
    conn = get_db_connection()
    try:
        cur = get_cursor(conn)
        cur.execute("SELECT * FROM users ORDER BY risk_score DESC")
        users = [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()
    return jsonify({"data": users})


if __name__ == "__main__":
    app.run(port=5000, debug=True)
