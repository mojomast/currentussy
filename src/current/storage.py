from __future__ import annotations
import json, sqlite3
from pathlib import Path
from .models import PersonalBaseline, DestinationProfile, TripPlan, PastTrip

SCHEMA = """
CREATE TABLE IF NOT EXISTS baselines (id INTEGER PRIMARY KEY CHECK (id=1), data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS past_trips (id INTEGER PRIMARY KEY AUTOINCREMENT, destination TEXT, trip_type TEXT, duration_days INTEGER, energy_rating REAL, jet_lag_severity REAL, returned_tired INTEGER);
CREATE TABLE IF NOT EXISTS analyses (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, destination TEXT, data TEXT NOT NULL);
"""

def connect(path: str | Path) -> sqlite3.Connection:
    p=Path(path).expanduser(); p.parent.mkdir(parents=True, exist_ok=True)
    con=sqlite3.connect(p); con.executescript(SCHEMA); con.commit(); return con

def save_baseline(con: sqlite3.Connection, baseline: PersonalBaseline) -> None:
    con.execute("INSERT OR REPLACE INTO baselines(id,data) VALUES(1,?)", (json.dumps(baseline.__dict__),)); con.commit()

def load_baseline(con: sqlite3.Connection) -> PersonalBaseline | None:
    row=con.execute("SELECT data FROM baselines WHERE id=1").fetchone()
    return PersonalBaseline.from_dict(json.loads(row[0])) if row else None

def add_past_trip(con: sqlite3.Connection, trip: PastTrip) -> None:
    con.execute("INSERT INTO past_trips(destination,trip_type,duration_days,energy_rating,jet_lag_severity,returned_tired) VALUES(?,?,?,?,?,?)", (trip.destination, trip.trip_type, trip.duration_days, trip.energy_rating, trip.jet_lag_severity, int(trip.returned_tired))); con.commit()

def list_past_trips(con: sqlite3.Connection) -> list[PastTrip]:
    rows=con.execute("SELECT destination, trip_type, duration_days, energy_rating, jet_lag_severity, returned_tired FROM past_trips ORDER BY id").fetchall()
    return [PastTrip(r[0], r[1], int(r[2]), float(r[3]), float(r[4]), bool(r[5])) for r in rows]

def save_analysis(con: sqlite3.Connection, destination: str, data: dict) -> None:
    con.execute("INSERT INTO analyses(destination,data) VALUES(?,?)", (destination, json.dumps(data))); con.commit()
