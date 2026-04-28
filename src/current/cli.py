from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .engine import analyze_trip, classify_water_mass, detect_gyres
from .models import PersonalBaseline, DestinationProfile, TripPlan, PastTrip
from .render import render_json, render_report
from .storage import connect, save_baseline, load_baseline, add_past_trip, list_past_trips, save_analysis

DEFAULT_DB = Path.home()/".current"/"current.db"

def _load_json(path: str | None) -> dict:
    if not path or path == "-":
        return json.load(sys.stdin)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def _baseline_from_args(args) -> PersonalBaseline:
    return PersonalBaseline(home_timezone=args.home_tz, sleep_midpoint=args.sleep_midpoint, introversion=args.introversion, climate_preference_f=args.climate, complexity_tolerance=args.complexity, novelty_seeking=args.novelty, recovery_speed=args.recovery, pace_preference=args.pace)

def build_parser() -> argparse.ArgumentParser:
    p=argparse.ArgumentParser(prog="current", description="Thermohaline circulation for travel flow and energy management")
    p.add_argument("--db", default=str(DEFAULT_DB), help="SQLite history path")
    sub=p.add_subparsers(dest="command")
    base=sub.add_parser("profile", help="classify your personal travel water mass")
    for sp in [base]:
        sp.add_argument("--home-tz", type=float, default=0)
        sp.add_argument("--sleep-midpoint", type=float, default=23)
        sp.add_argument("--introversion", type=float, default=0.5)
        sp.add_argument("--climate", type=float, default=68)
        sp.add_argument("--complexity", type=float, default=0.5)
        sp.add_argument("--novelty", type=float, default=0.5)
        sp.add_argument("--recovery", type=float, default=0.5)
        sp.add_argument("--pace", type=float, default=0.5)
        sp.add_argument("--save", action="store_true")
        sp.add_argument("--json", action="store_true")
    plan=sub.add_parser("forecast", help="forecast a destination current from JSON or flags")
    plan.add_argument("--input", "-i", help="JSON file with baseline, destination, trip, and optional past_trips; use - for stdin")
    plan.add_argument("--json", action="store_true")
    plan.add_argument("--save", action="store_true")
    plan.add_argument("--destination", default="Example City")
    plan.add_argument("--duration", type=int, default=7)
    plan.add_argument("--dest-tz", type=float, default=3)
    plan.add_argument("--dest-temp", type=float, default=82)
    plan.add_argument("--dest-complexity", type=float, default=0.7)
    plan.add_argument("--dest-social", type=float, default=0.6)
    plan.add_argument("--dest-novelty", type=float, default=0.7)
    plan.add_argument("--dest-pace", type=float, default=0.6)
    plan.add_argument("--purpose", default="leisure")
    plan.add_argument("--social-nights", type=int, default=4)
    plan.add_argument("--rest-days", type=int, default=1)
    plan.add_argument("--challenge", type=float, default=0.6)
    for name, default in [("home-tz",0),("sleep-midpoint",23),("introversion",0.5),("climate",68),("complexity",0.5),("novelty",0.5),("recovery",0.5),("pace",0.5)]:
        plan.add_argument(f"--{name}", type=float, default=default)
    hist=sub.add_parser("add-trip", help="add a past trip for gyre detection")
    hist.add_argument("destination"); hist.add_argument("trip_type"); hist.add_argument("--duration", type=int, default=7); hist.add_argument("--energy", type=float, required=True); hist.add_argument("--jet-lag", type=float, default=0); hist.add_argument("--returned-tired", action="store_true")
    gy=sub.add_parser("gyres", help="show repetitive low-return trip patterns")
    gy.add_argument("--json", action="store_true")
    sample=sub.add_parser("sample", help="print a sample JSON input")
    return p

def main(argv: list[str] | None = None) -> int:
    parser=build_parser(); args=parser.parse_args(argv)
    if args.command is None:
        parser.print_help(); return 0
    con=connect(args.db)
    if args.command == "profile":
        b=_baseline_from_args(args)
        if args.save: save_baseline(con, b)
        result=classify_water_mass(b)
        print(render_json(result) if args.json else f"Water mass: {result['type']} ({result['social']}); density={result['psychological_density']}")
        return 0
    if args.command == "sample":
        sample={"baseline": PersonalBaseline(home_timezone=-5, introversion=.7, climate_preference_f=58, complexity_tolerance=.8, novelty_seeking=.6, recovery_speed=.35, pace_preference=.45).__dict__, "destination": DestinationProfile("Bali", timezone=8, avg_temp_f=85, cultural_complexity=.8, social_intensity=.75, novelty=.85, pace=.65).__dict__, "trip": {"duration_days": 9, "purpose": "leisure", "planned_social_nights": 6, "planned_rest_days": 1, "challenge_level": .7}, "past_trips": [{"destination":"Cancun","trip_type":"beach","duration_days":6,"energy_rating":5,"returned_tired":True},{"destination":"Phuket","trip_type":"beach","duration_days":8,"energy_rating":5.5,"returned_tired":True},{"destination":"Miami","trip_type":"beach","duration_days":5,"energy_rating":4.8,"returned_tired":False}]}
        print(json.dumps(sample, indent=2)); return 0
    if args.command == "add-trip":
        add_past_trip(con, PastTrip(args.destination,args.trip_type,args.duration,args.energy,args.jet_lag,args.returned_tired)); print("Added past trip."); return 0
    if args.command == "gyres":
        result=detect_gyres(list_past_trips(con)); print(json.dumps(result, indent=2) if args.json else ("\n".join(g["warning"] for g in result) or "No low-return gyres detected.")); return 0
    if args.command == "forecast":
        past=list_past_trips(con)
        if args.input:
            raw=_load_json(args.input)
            baseline=PersonalBaseline.from_dict(raw.get("baseline", {}))
            dest=DestinationProfile.from_dict(raw.get("destination", {"name": args.destination}))
            trip=TripPlan.from_dict({**raw.get("trip", {}), "destination": raw.get("destination", dest.__dict__)})
            past += [PastTrip(**t) for t in raw.get("past_trips", [])]
        else:
            baseline=load_baseline(con) or _baseline_from_args(args)
            dest=DestinationProfile(args.destination,args.dest_tz,args.dest_temp,args.dest_complexity,args.dest_social,args.dest_novelty,args.dest_pace)
            trip=TripPlan(dest,args.duration,args.purpose,args.social_nights,args.rest_days,args.challenge)
        result=analyze_trip(baseline, trip, past)
        if args.save: save_analysis(con, trip.destination.name, result)
        print(render_json(result) if args.json else render_report(result)); return 0
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
