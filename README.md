# Currentussy

Current is a Python CLI that uses physical oceanography — thermohaline circulation, haloclines, thermoclines, Ekman drift, gyres, upwelling, downwelling, and residence time — to make travel energy patterns legible.

Instead of optimizing flights or hotels, it asks: **when will this trip flow, when will it fight you, and how long will the travel mood persist after you come home?**

## Install

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
```

## Usage

Classify your travel water mass:

```bash
current profile --introversion 0.7 --climate 58 --complexity 0.8 --recovery 0.35
```

Forecast a trip directly from flags:

```bash
current forecast --destination Bali --duration 9 --dest-tz 8 --dest-temp 85 \
  --dest-complexity 0.8 --dest-social 0.75 --social-nights 6 --rest-days 1
```

Generate a full JSON example and analyze it:

```bash
current sample > trip.json
current forecast --input trip.json
current forecast --input trip.json --json
```

Track history for gyre detection:

```bash
current add-trip Cancun beach --duration 6 --energy 5 --returned-tired
current add-trip Phuket beach --duration 8 --energy 5.5 --returned-tired
current add-trip Miami beach --duration 5 --energy 4.8
current gyres
```

By default Current stores lightweight SQLite history at `~/.current/current.db`; use `--db path/to/file.db` to keep data elsewhere.

## What it computes

- **Water mass classification**: your slow deep travel temperament — social density, climate preference, complexity tolerance, recovery speed, and pace.
- **Halocline strength**: boundary discomfort between home identity and destination identity.
- **Thermocline crossing**: timezone and climate disruption for sleep/energy adaptation.
- **Ekman drift**: how too much social activity, too little rest, or pace mismatch pushes the trip off-course.
- **Daily current forecast**: energy, upwelling probability, downwelling risk, and recommended signature-experience days.
- **Gyre warnings**: repetitive low-return trip types from past history.
- **Residence time**: how long the travel mood may persist before mixing back into ordinary life.

## Tests

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e . pytest
pytest tests/ -q
```

## Design notes

Current is offline-first and uses only Python's standard library at runtime. The model is intentionally heuristic, not medical or psychological advice: its purpose is to help travelers reflect on energy, adaptation, and re-entry through a vivid oceanographic lens.
