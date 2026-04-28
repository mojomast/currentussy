from current.models import PersonalBaseline, DestinationProfile, TripPlan, PastTrip
from current.engine import classify_water_mass, halocline_strength, thermocline_crossing, ekman_drift, forecast_daily_currents, detect_gyres, residence_time, analyze_trip


def baseline(**kw):
    data=dict(home_timezone=-5, introversion=.7, climate_preference_f=58, complexity_tolerance=.8, novelty_seeking=.6, recovery_speed=.30, pace_preference=.45)
    data.update(kw); return PersonalBaseline(**data)

def dest(**kw):
    data=dict(name="Bali", timezone=8, avg_temp_f=90, cultural_complexity=.9, social_intensity=.9, novelty=.85, pace=.75)
    data.update(kw); return DestinationProfile(**data)

def plan(**kw):
    data=dict(destination=dest(), duration_days=9, purpose="leisure", planned_social_nights=6, planned_rest_days=1, challenge_level=.7)
    data.update(kw); return TripPlan(**data)


def test_classify_water_mass_labels():
    c=classify_water_mass(baseline())
    assert "slow-adaptor" in c["type"]
    assert c["social"] == "deep-water introvert"
    assert 0 <= c["psychological_density"] <= 1

def test_classify_fast_warm_extrovert():
    c=classify_water_mass(baseline(introversion=.2, climate_preference_f=82, recovery_speed=.9, complexity_tolerance=.2))
    assert "fast-adaptor" in c["type"]
    assert c["social"] == "surface-current extrovert"
    assert "warm" in c["climate"]

def test_halocline_detects_sharp_boundary():
    h=halocline_strength(baseline(), dest())
    assert h["label"] in {"moderate", "sharp"}
    assert h["adaptation_days"] >= 2
    assert h["largest_gradient"] in {"social_density","thermal_density","complexity","novelty","pace"}

def test_halocline_gentle_for_matched_destination():
    h=halocline_strength(baseline(climate_preference_f=70, introversion=.4), dest(avg_temp_f=70, social_intensity=.6, cultural_complexity=.8, novelty=.6, pace=.45))
    assert h["strength"] < .35

def test_thermocline_crossing_timezone_and_climate():
    t=thermocline_crossing(baseline(), dest())
    assert t["timezone_shift"] == 13
    assert t["climate_delta_f"] >= 27
    assert t["equilibration_nights"] >= 5

def test_thermocline_mild_nearby():
    t=thermocline_crossing(baseline(home_timezone=1, climate_preference_f=70, recovery_speed=.9), dest(timezone=2, avg_temp_f=72))
    assert t["disruption"] < .35


def test_ekman_drift_flags_off_course():
    e=ekman_drift(baseline(), plan())
    assert e["drift_degrees"] >= 18
    assert e["label"] in {"cross-current", "off-course"}


def test_ekman_drift_low_for_restful_plan():
    e=ekman_drift(baseline(introversion=.2, pace_preference=.6), plan(planned_social_nights=3, planned_rest_days=3, challenge_level=.2, destination=dest(pace=.6)))
    assert e["label"] == "on-current"


def test_forecast_length_and_bounds():
    f=forecast_daily_currents(baseline(), plan(duration_days=6))
    assert len(f) == 6
    assert all(0 <= d["energy"] <= 1 for d in f)
    assert all(d["state"] in {"upwelling window", "downwelling risk", "steady current"} for d in f)


def test_forecast_has_upwelling_day():
    f=forecast_daily_currents(baseline(recovery_speed=.7), plan(duration_days=10, challenge_level=.7))
    assert max(d["upwelling"] for d in f) > .45


def test_detect_gyres_flags_repetitive_low_return():
    trips=[PastTrip("Cancun","beach",6,5,returned_tired=True), PastTrip("Phuket","beach",8,5.5,returned_tired=True), PastTrip("Miami","beach",5,4.8)]
    g=detect_gyres(trips)
    assert len(g) == 1
    assert g[0]["trip_type"] == "beach"


def test_detect_gyres_ignores_high_energy_patterns():
    trips=[PastTrip("A","city",4,8), PastTrip("B","city",5,7.5), PastTrip("C","city",6,8)]
    assert detect_gyres(trips) == []


def test_residence_time_increases_with_intensity():
    low=residence_time(plan(duration_days=3, challenge_level=.1, destination=dest(novelty=.1, social_intensity=.1)), .8)
    high=residence_time(plan(duration_days=14, challenge_level=.9, destination=dest(novelty=.9, social_intensity=.9)), .4)
    assert high["half_life_days"] > low["half_life_days"]


def test_analyze_trip_contains_all_sections():
    a=analyze_trip(baseline(), plan(), [])
    for key in ["water_mass","halocline","thermocline","ekman_drift","forecast","upwelling_days","downwelling_days","gyres","residence_time","recommendations"]:
        assert key in a


def test_analyze_trip_with_history_includes_gyres():
    trips=[PastTrip("Cancun","beach",6,5,returned_tired=True), PastTrip("Phuket","beach",8,5.5,returned_tired=True), PastTrip("Miami","beach",5,4.8)]
    a=analyze_trip(baseline(), plan(), trips)
    assert a["gyres"]


def test_destination_normalization_ranges():
    n=dest(avg_temp_f=120, cultural_complexity=2, social_intensity=-1).normalized()
    assert all(0 <= v <= 1 for v in n.values())


def test_personal_normalization_ranges():
    n=baseline(introversion=2, complexity_tolerance=-1).normalized()
    assert all(0 <= v <= 1 for v in n.values())
