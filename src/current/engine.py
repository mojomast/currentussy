from __future__ import annotations
from math import exp
from statistics import mean
from .models import PersonalBaseline, DestinationProfile, TripPlan, PastTrip, DailyChoice, clamp


def classify_water_mass(p: PersonalBaseline) -> dict[str, str | float]:
    n = p.normalized()
    adaptation = "fast-adaptor" if n["recovery"] >= 0.67 else "slow-adaptor" if n["recovery"] < 0.34 else "moderate-adaptor"
    complexity = "high-complexity" if n["complexity"] >= 0.67 else "sheltered" if n["complexity"] < 0.34 else "mixed-complexity"
    climate = "cold-climate preferring" if p.climate_preference_f < 62 else "warm-climate preferring" if p.climate_preference_f > 76 else "temperate-climate preferring"
    social = "deep-water introvert" if p.introversion >= 0.67 else "surface-current extrovert" if p.introversion < 0.34 else "tidal ambivert"
    density = round((n["complexity"] + (1-n["social_density"]) + (1-n["pace"])) / 3, 3)
    return {"type": f"{adaptation}, {complexity}, {climate}", "adaptation": adaptation, "complexity": complexity, "climate": climate, "social": social, "psychological_density": density}


def halocline_strength(p: PersonalBaseline, d: DestinationProfile) -> dict[str, float | str]:
    pn = p.normalized(); dn = d.normalized()
    diffs = {k: abs(pn.get(k, 0.5) - dn.get(k, 0.5)) for k in dn}
    strength = clamp(sum(diffs.values()) / len(diffs))
    days = max(1, round(1 + strength * 6 - p.recovery_speed * 2))
    label = "sharp" if strength >= 0.55 else "moderate" if strength >= 0.28 else "gentle"
    return {"strength": round(strength, 3), "label": label, "adaptation_days": days, "largest_gradient": max(diffs, key=diffs.get)}


def thermocline_crossing(p: PersonalBaseline, d: DestinationProfile) -> dict[str, float | str]:
    timezone_shift = abs(d.timezone - p.home_timezone)
    climate_delta = abs(d.avg_temp_f - p.climate_preference_f)
    disruption = clamp((timezone_shift / 12) * 0.55 + (climate_delta / 65) * 0.35 + (1-p.recovery_speed) * 0.25)
    nights = max(1, round(1 + timezone_shift * 0.45 + climate_delta / 30 - p.recovery_speed * 1.2))
    return {"timezone_shift": timezone_shift, "climate_delta_f": climate_delta, "disruption": round(disruption,3), "equilibration_nights": nights, "label": "steep" if disruption>=0.55 else "manageable" if disruption>=0.28 else "mild"}


def ekman_drift(p: PersonalBaseline, plan: TripPlan) -> dict[str, float | str]:
    social_excess = max(0, plan.planned_social_nights - max(1, round((1-p.introversion)*plan.duration_days)))
    rest_deficit = max(0, round(plan.duration_days/4) - plan.planned_rest_days)
    pace_mismatch = abs(plan.destination.pace - p.pace_preference)
    degrees = min(90.0, social_excess*8 + rest_deficit*10 + pace_mismatch*35 + plan.challenge_level*10)
    return {"drift_degrees": round(degrees,1), "label": "off-course" if degrees>=35 else "cross-current" if degrees>=18 else "on-current", "rest_deficit_days": rest_deficit, "social_excess_nights": social_excess}


def forecast_daily_currents(p: PersonalBaseline, plan: TripPlan) -> list[dict[str, float | int | str]]:
    out=[]
    halo = halocline_strength(p, plan.destination)["strength"]
    thermo = thermocline_crossing(p, plan.destination)["disruption"]
    for day in range(1, plan.duration_days+1):
        adaptation_penalty = float(halo) * exp(-(day-1)/(1.5 + 4*p.recovery_speed))
        jet_penalty = float(thermo) * exp(-(day-1)/(1.2 + 3*p.recovery_speed))
        novelty_peak = exp(-((day - max(2, plan.duration_days*0.42))**2) / max(2, plan.duration_days))
        rest_bonus = 0.12 if day % 4 == 0 or day > plan.duration_days-2 else 0.0
        upwelling = clamp((plan.destination.novelty * 0.42 + plan.challenge_level * 0.28 + novelty_peak * 0.30) * (1 - adaptation_penalty*0.45))
        downwelling = clamp(adaptation_penalty*0.55 + jet_penalty*0.35 + max(0, plan.destination.pace-p.pace_preference)*0.25 - rest_bonus)
        energy = clamp(0.72 + upwelling*0.28 - downwelling*0.55)
        state = "upwelling window" if upwelling > 0.62 and energy > 0.55 else "downwelling risk" if downwelling > 0.46 else "steady current"
        out.append({"day": day, "energy": round(energy,3), "upwelling": round(upwelling,3), "downwelling": round(downwelling,3), "state": state})
    return out


def detect_gyres(trips: list[PastTrip]) -> list[dict[str, object]]:
    by_type: dict[str, list[PastTrip]] = {}
    for t in trips:
        by_type.setdefault(t.trip_type.lower(), []).append(t)
    gyres=[]
    for typ, group in sorted(by_type.items()):
        if len(group) >= 3:
            avg = mean(t.energy_rating for t in group)
            tired = sum(1 for t in group if t.returned_tired)
            if avg < 6.5 or tired >= len(group)/2:
                gyres.append({"trip_type": typ, "count": len(group), "avg_energy": round(avg,2), "returned_tired": tired, "warning": f"Repeating {typ} trips is forming a low-return gyre; change pace, structure, or destination density."})
    return gyres


def residence_time(plan: TripPlan, avg_energy: float) -> dict[str, float | str]:
    intensity = clamp(plan.challenge_level*0.45 + plan.destination.novelty*0.25 + plan.destination.social_intensity*0.15 + plan.duration_days/30*0.15)
    half_life = max(2.0, 2 + plan.duration_days*0.32 + intensity*7 - avg_energy*2)
    return {"half_life_days": round(half_life,1), "mixout_days": round(half_life*2.2,1), "label": "long afterglow" if half_life>7 else "quick mixing" if half_life<4 else "moderate residence"}


def analyze_trip(p: PersonalBaseline, plan: TripPlan, past_trips: list[PastTrip] | None = None) -> dict[str, object]:
    forecast = forecast_daily_currents(p, plan)
    avg_energy = mean(float(d["energy"]) for d in forecast) if forecast else 0.5
    best_days = [d["day"] for d in sorted(forecast, key=lambda x: x["upwelling"], reverse=True)[:2]]
    risk_days = [d["day"] for d in forecast if d["state"] == "downwelling risk"]
    return {
        "water_mass": classify_water_mass(p),
        "halocline": halocline_strength(p, plan.destination),
        "thermocline": thermocline_crossing(p, plan.destination),
        "ekman_drift": ekman_drift(p, plan),
        "forecast": forecast,
        "upwelling_days": sorted(best_days),
        "downwelling_days": risk_days,
        "gyres": detect_gyres(past_trips or []),
        "residence_time": residence_time(plan, avg_energy),
        "recommendations": recommendations(p, plan, forecast),
    }


def recommendations(p: PersonalBaseline, plan: TripPlan, forecast: list[dict[str, object]]) -> list[str]:
    rec=[]
    down=[d for d in forecast if d["state"] == "downwelling risk"]
    up=sorted(forecast, key=lambda x: x["upwelling"], reverse=True)[:2]
    if down:
        rec.append(f"Pre-schedule comfort/rest on day(s) {', '.join(str(d['day']) for d in down)} to buffer downwelling.")
    if up:
        rec.append(f"Place signature experiences on day(s) {', '.join(str(d['day']) for d in up)} when upwelling probability peaks.")
    if plan.planned_social_nights > plan.duration_days * (1-p.introversion+0.15):
        rec.append("Reduce consecutive social nights; add solitary evenings to prevent Ekman drift.")
    if abs(plan.destination.avg_temp_f - p.climate_preference_f) > 20:
        rec.append("Smooth the sleep thermocline with shade/light layers, hydration, and a low-stakes first morning.")
    if not rec:
        rec.append("Trip is broadly on-current; protect one quiet re-entry day after return.")
    return rec
