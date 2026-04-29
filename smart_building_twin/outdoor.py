"""outdoor.py — Fetch Kozhikode weather from OpenWeatherMap API."""
import requests
from config import OWM_API_KEY, OWM_CITY, OWM_UNITS, SIMULATION

ICONS = {
    "clear sky":"☀️","few clouds":"🌤️","scattered clouds":"⛅",
    "broken clouds":"🌥️","overcast clouds":"☁️","light rain":"🌦️",
    "moderate rain":"🌧️","heavy rain":"🌧️","shower rain":"🌦️",
    "thunderstorm":"⛈️","mist":"🌫️","haze":"🌫️","smoke":"🌫️",
}

def fetch_outdoor_weather() -> dict:
    if OWM_API_KEY == "YOUR_API_KEY_HERE":
        return SIMULATION["outdoor_fallback"]
    try:
        r = requests.get(
            "http://api.openweathermap.org/data/2.5/weather",
            params={"q": OWM_CITY, "appid": OWM_API_KEY, "units": OWM_UNITS},
            timeout=10,
        )
        r.raise_for_status()
        d = r.json()
        desc = d["weather"][0]["description"].lower()
        return {
            "temp"       : round(d["main"]["temp"], 1),
            "humidity"   : d["main"]["humidity"],
            "feels_like" : round(d["main"]["feels_like"], 1),
            "description": desc.capitalize(),
            "icon"       : ICONS.get(desc, "🌡️"),
        }
    except Exception as e:
        print(f"[outdoor] API error: {e} — using fallback")
        return SIMULATION["outdoor_fallback"]
