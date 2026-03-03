# Mini Detection & Alert Aggregation Engine

This is a Python backend service for a security analytics platform that processes raw security events, implements detection rules, generates alerts, aggregates them into incidents, and exposes REST APIs.

## Architecture & Tech Stack
- **Database**: `PostgreSQL` (Migrated from SQLite for better concurrency, using `psycopg2`).
- **API Framework**: `Flask`
- **Caching**: `cachetools` (for dashboard metrics)
- **Data Engineering**: Raw events are injected directly into a structured SQL database schema optimized with indexes for query efficiency.

## Project Structure
```text
security_engine/
  ├── requirements.txt
  ├── .env                 
  ├── users.csv            
  ├── events.json          
  ├── scripts/
  │   └── generate_data.py 
  └── src/
      ├── db/
      │   └── database.py  
      ├── engine/
      │   ├── ingestion.py 
      │   ├── detection.py 
      │   └── aggregation.py 
      └── api/
          └── app.py       
```

## Running the Project

### 1. Requirements
Ensure you have PostgreSQL running locally with a database configured. Set your credentials in the `.env` file (e.g., `DATABASE_URL=postgresql://postgres:password@127.0.0.1:5432/security`).

Install dependencies using `pip`:
```bash
pip install -r requirements.txt
```

### 2. Generate Data
Run the following to generate sample malicious and benign traffic events. This generates `events.json` and `users.csv`.
```bash
python scripts/generate_data.py
```

### 3. Data Ingestion (Part 1)
Load the CSV and JSON data into the SQLite datastore.
```bash
python src/engine/ingestion.py
```

### 4. Detection Engine (Part 2 & 3)
Run the detection rules (Brute Force, Impossible Travel, High-Risk Activity). This executes efficient SQL windowing and grouping queries to produce Alerts.
```bash
python src/engine/detection.py
```

### 5. Incident Aggregation (Part 4)
Combine overlapping alerts for the same User or Source IP within a 1-hour window into Incidents.
```bash
python src/engine/aggregation.py
```

### 6. Start API Server (Part 5)
```bash
python src/api/app.py
```

## Dashboard Features
A full dashboard is available when running the Flask API server, accessible at `http://127.0.0.1:5000/`.
- **Metrics & Visualizations**: Displays total alerts, top rules, and high-risk users.
- **Data Injection (`Add Data` view)**: Interactively add Events, Alerts, Incidents, and Users directly into the database via the UI.
- **Smart Auto-Fill & Context**: Includes "Randomize Data" buttons to generate dummy forms on the fly, and "Select Event Context" dropdowns to instantly link and auto-fill new alerts/incidents from recent security events.

## API Endpoints (Bonus Features Included)

#### Data Injection (POST)
- `POST /events`, `POST /alerts`, `POST /incidents`, `POST /users`: Allows real-time injection of data. Automatically clears metrics cache.
- `GET /events/recent`: Fetches the 50 most recent events for UI context linking.

#### `GET /alerts`
Fetches all alerts generated.
**Params:**
- `time_range` (e.g. `24h`)
- `severity` (e.g. `Critical`, `High`)
- `user` (e.g. `alice`)
- `page` (default `1`)
- `limit` (default `10`)

#### `GET /incidents`
Fetches all incidents with their combined risk_score and attached alerts.
**Params:**
- `status` (e.g. `open`)
- `risk_score_threshold` (e.g. `80`)
- `page` (default `1`)
- `limit` (default `10`)

#### `GET /dashboard/metrics`
Fetches aggregated metrics. Uses `cachetools` `TTLCache` (bonus) for 60 seconds to prevent hammering the DB.
Returns:
- Total events
- Total alerts
- Alerts by rule name
- Top 5 users by alert count

## Design Choices
1. **Query efficiency**: Rules 1, 2, and 3 use `JOIN` operations bounded by standard `datetime` additions (e.g. `+5 minutes`), and execute purely on the SQL Engine utilizing index properties. No naive loops occur in memory.
2. **PostgreSQL Migration**: Originally built on SQLite, the system has been migrated to PostgreSQL to simulate a true production environment with better concurrent write handling and strict data typing.
