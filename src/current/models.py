from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))

@dataclass
class PersonalBaseline:
    home_timezone: float = 0.0
    sleep_midpoint: float = 23.0
    introversion: float = 0.5
    climate_preference_f: float = 68.0
    complexity_tolerance: float = 0.5
    novelty_seeking: float = 0.5
    recovery_speed: float = 0.5
    pace_preference: float = 0.5

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PersonalBaseline":
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})

    def normalized(self) -> dict[str, float]:
        return {
            "social_density": 1.0 - clamp(self.introversion),
            "thermal_density": clamp((self.climate_preference_f - 35.0) / 65.0),
            "complexity": clamp(self.complexity_tolerance),
            "novelty": clamp(self.novelty_seeking),
            "recovery": clamp(self.recovery_speed),
            "pace": clamp(self.pace_preference),
        }

@dataclass
class DestinationProfile:
    name: str
    timezone: float = 0.0
    avg_temp_f: float = 70.0
    cultural_complexity: float = 0.5
    social_intensity: float = 0.5
    novelty: float = 0.5
    pace: float = 0.5

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DestinationProfile":
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})

    def normalized(self) -> dict[str, float]:
        return {
            "social_density": clamp(self.social_intensity),
            "thermal_density": clamp((self.avg_temp_f - 35.0) / 65.0),
            "complexity": clamp(self.cultural_complexity),
            "novelty": clamp(self.novelty),
            "pace": clamp(self.pace),
        }

@dataclass
class TripPlan:
    destination: DestinationProfile
    duration_days: int
    purpose: str = "leisure"
    planned_social_nights: int = 0
    planned_rest_days: int = 0
    challenge_level: float = 0.5

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TripPlan":
        dest = DestinationProfile.from_dict(data.get("destination", {}))
        return cls(destination=dest, **{k: data[k] for k in ["duration_days","purpose","planned_social_nights","planned_rest_days","challenge_level"] if k in data})

@dataclass
class PastTrip:
    destination: str
    trip_type: str
    duration_days: int
    energy_rating: float
    jet_lag_severity: float = 0.0
    returned_tired: bool = False

@dataclass
class DailyChoice:
    day: int
    sleep_hours: float = 7.5
    social_hours: float = 2.0
    novelty: float = 0.5
    challenge: float = 0.5
    connection: float = 0.5
    fatigue: float = 0.2


def to_jsonable(obj: Any) -> Any:
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    if isinstance(obj, list):
        return [to_jsonable(x) for x in obj]
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items()}
    return obj
