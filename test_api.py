import requests
import time

BASE_URL = "http://127.0.0.1:5000"

def test_alerts_endpoint():
    print("\n--- Testing GET /alerts ---")
    
    # 1. Get all alerts
    res = requests.get(f"{BASE_URL}/alerts")
    print(f"All Alerts: {len(res.json()['data'])} found")
    
    # 2. Filter by severity
    res = requests.get(f"{BASE_URL}/alerts?severity=Critical")
    alerts = res.json()["data"]
    print(f"Critical Alerts: {len(alerts)} found. Example rule: {alerts[0]['rule_name'] if alerts else 'None'}")
    
    # 3. Pagination
    res = requests.get(f"{BASE_URL}/alerts?page=1&limit=2")
    data = res.json()
    print(f"Pagination (limit=2): Got {len(data['data'])} items on page {data['page']}")

def test_incidents_endpoint():
    print("\n--- Testing GET /incidents ---")
    
    # 1. Get all incidents
    res = requests.get(f"{BASE_URL}/incidents")
    print(f"All Incidents: {len(res.json()['data'])} found")
    
    # 2. Filter by status
    res = requests.get(f"{BASE_URL}/incidents?status=open")
    data = res.json()
    print(f"Open Incidents: {len(data['data'])} found")
    
    if data['data']:
        inc = data['data'][0]
        print(f"Incident {inc['incident_id']} has {len(inc['alerts'])} attached alerts and risk score {inc['risk_score']}")
        
    # 3. Filter by risk_score_threshold
    res = requests.get(f"{BASE_URL}/incidents?risk_score_threshold=100")
    print(f"Incidents with score >= 100: {len(res.json()['data'])} found")

def test_metrics_endpoint():
    print("\n--- Testing GET /dashboard/metrics ---")
    res = requests.get(f"{BASE_URL}/dashboard/metrics")
    data = res.json()
    print("Metrics:")
    print(f"  Total Events: {data['total_events']}")
    print(f"  Total Alerts: {data['total_alerts']}")
    print(f"  Alerts by Rule: {data['alerts_by_rule']}")
    print(f"  Top Users:")
    for u in data['top_5_users_by_alert_count']:
        print(f"    - {u['user']}: {u['alert_count']} alerts")

if __name__ == "__main__":
    # Wait for server to start
    time.sleep(2)
    try:
        test_alerts_endpoint()
        test_incidents_endpoint()
        test_metrics_endpoint()
    except Exception as e:
        print(f"Error testing API: {e}")
