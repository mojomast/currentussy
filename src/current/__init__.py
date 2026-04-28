"""Current: thermohaline circulation for travel energy management."""
from .models import PersonalBaseline, DestinationProfile, TripPlan, PastTrip, DailyChoice
from .engine import classify_water_mass, analyze_trip, detect_gyres, forecast_daily_currents
__all__ = ['PersonalBaseline','DestinationProfile','TripPlan','PastTrip','DailyChoice','classify_water_mass','analyze_trip','detect_gyres','forecast_daily_currents']
__version__ = '0.1.0'
