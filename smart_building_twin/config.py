# ============================================================
# config.py — Smart Building Digital Twin (India)
# NIT Calicut / Kozhikode
# ============================================================

# OpenWeatherMap — register free at openweathermap.org/api
OWM_API_KEY       = "YOUR_API_KEY_HERE"   # replace with your key
OWM_CITY          = "Kozhikode"
OWM_UNITS         = "metric"
OWM_POLL_INTERVAL = 60   # seconds

# Flask + Socket.IO
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
SECRET_KEY = "smarttwin_nitc_2026"

# India comfort thresholds
COMFORT = {
    "temp_setpoint"    : 24.0,
    "temp_ac_on"       : 26.0,
    "temp_ac_off"      : 24.0,
    "humidity_ac_on"   : 70.0,
    "temp_fan_high"    : 28.0,
    "temp_fan_med"     : 26.0,
    "temp_fan_low"     : 24.0,
    "humidity_fan_high": 75.0,
    "lux_light_on"     : 200.0,
    "lux_light_dim"    : 400.0,
}

# Simulation fallback (used when no API key or API fails)
SIMULATION = {
    "update_interval" : 2,
    "outdoor_fallback": {
        "temp"       : 34.0,
        "humidity"   : 78.0,
        "feels_like" : 38.5,
        "description": "Humid and hot (Kozhikode, simulated)",
        "icon"       : "🌤️",
    },
    "ac_cooling_rate" : 0.05,
    "fan_cooling_rate": 0.02,
    "thermal_drift"   : 0.01,
}
