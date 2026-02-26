import json
import csv
import uuid
import os
from datetime import datetime, timedelta

def generate_data():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    users = [
        {"username": "alice", "department": "engineering", "risk_score": 10},
        {"username": "bob", "department": "sales", "risk_score": 20},
        {"username": "charlie", "department": "finance", "risk_score": 85},
        {"username": "dave", "department": "hr", "risk_score": 90},
        {"username": "eve", "department": "it", "risk_score": 5},
        {"username": "frank", "department": "engineering", "risk_score": 82},
        {"username": "grace", "department": "sales", "risk_score": 95},
        {"username": "heidi", "department": "finance", "risk_score": 15},
        {"username": "ivan", "department": "it", "risk_score": 30},
        {"username": "judy", "department": "hr", "risk_score": 25},
        {"username": "mallory", "department": "engineering", "risk_score": 88},
        {"username": "trent", "department": "sales", "risk_score": 50},
    ]

    users_path = os.path.join(base_dir, "users.csv")
    with open(users_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["username", "department", "risk_score"])
        writer.writeheader()
        writer.writerows(users)

    events = []
    base_time = datetime(2025, 2, 20, 10, 0, 0)

    def add_event(user, src_ip, dest_ip, event_type, status, geo, host, time_offset_sec):
        events.append({
            "event_id": str(uuid.uuid4()),
            "timestamp": (base_time + timedelta(seconds=time_offset_sec)).strftime("%Y-%m-%d %H:%M:%S"),
            "user": user,
            "source_ip": src_ip,
            "destination_ip": dest_ip,
            "event_type": event_type,
            "status": status,
            "geo": geo,
            "host": host
        })

    # 1. Normal activity
    add_event("alice", "192.168.1.10", "10.0.0.5", "login_success", "success", "IN", "server-1", 0)
    add_event("alice", "192.168.1.10", "10.0.0.5", "api_call", "success", "IN", "server-1", 10)
    add_event("judy", "192.168.1.16", "10.0.0.7", "api_call", "success", "UK", "server-3", 30)
    
    # 2. Rule 1: Brute Force Login (>5 failed logins from same IP in 5 mins)
    for i in range(6): add_event("bob", "203.0.113.5", "10.0.0.5", "login_failed", "failure", "US", "server-1", i * 30)
    for i in range(6): add_event("heidi", "203.0.113.8", "10.0.0.5", "login_failed", "failure", "DE", "server-1", 200 + i * 30)
    for i in range(6): add_event("ivan", "203.0.113.9", "10.0.0.5", "login_failed", "failure", "RU", "server-1", 400 + i * 30)
    for i in range(6): add_event("alice", "203.0.113.10", "10.0.0.5", "login_failed", "failure", "IN", "server-1", 600 + i * 30)
    for i in range(6): add_event("trent", "203.0.113.11", "10.0.0.5", "login_failed", "failure", "ZA", "server-1", 800 + i * 30)
    
    # 3. Rule 2: Impossible Travel (Same user, 2 geos in 30 mins)
    add_event("eve", "198.51.100.2", "10.0.0.2", "login_success", "success", "UK", "server-2", 100)
    add_event("eve", "203.0.113.10", "10.0.0.5", "login_success", "success", "JP", "server-1", 600)  
    
    add_event("judy", "198.51.100.4", "10.0.0.2", "login_success", "success", "CA", "server-2", 200)
    add_event("judy", "203.0.113.12", "10.0.0.5", "login_success", "success", "BR", "server-1", 650)  
    
    # 4. Rule 3: High-Risk User Activity (>80 risk score AND Multiple failed logins) -> charlie, frank, mallory
    for i in range(3): add_event("charlie", "192.168.1.20", "10.0.0.10", "login_failed", "failure", "CA", "server-3", 1000 + i * 15)
    for i in range(3): add_event("frank", "192.168.1.21", "10.0.0.10", "login_failed", "failure", "FR", "server-4", 1100 + i * 15)
    for i in range(3): add_event("mallory", "192.168.1.22", "10.0.0.10", "login_failed", "failure", "US", "server-5", 1200 + i * 15)
        
    # 5. Rule 3: High-Risk User Activity (>80 risk score AND access >3 unique hosts in 10 mins) -> dave, grace
    for i in range(4): add_event("dave", "192.168.1.50", f"10.0.0.{100+i}", "api_access", "success", "AU", f"server-{100+i}", 2000 + i * 60)
    for i in range(4): add_event("grace", "192.168.1.51", f"10.0.0.{110+i}", "api_access", "success", "US", f"server-{110+i}", 2100 + i * 60)

    # Sort events chronologically to simulate real log stream
    events.sort(key=lambda x: x["timestamp"])

    events_path = os.path.join(base_dir, "events.json")
    with open(events_path, "w") as f:
        json.dump(events, f, indent=2)

    print(f"Generated {len(events)} events in {events_path}")
    print(f"Generated {len(users)} users in {users_path}")

if __name__ == "__main__":
    generate_data()
