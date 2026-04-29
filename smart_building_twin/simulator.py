"""
simulator.py — Realistic Kozhikode room sensor simulation.
No hardware needed. Updates every SIMULATION['update_interval'] seconds.
"""
import math, datetime
from config import COMFORT, SIMULATION

_state = {
    "indoor_temp"    : 29.0,
    "indoor_humidity": 68.0,
    "lux"            : 300.0,
    "co2"            : 520.0,
    "occupancy"      : 0,
}

def _tf() -> float:
    n = datetime.datetime.now()
    return (n.hour * 3600 + n.minute * 60 + n.second) / 86400.0

def _ambient(tf: float) -> float:
    """Kozhikode summer: min 27°C at 5am, max 35°C at 2pm."""
    return 31.0 + 4.0 * math.sin(2 * math.pi * (tf - 0.208))

def _lux(tf: float) -> float:
    """Natural light: sunrise 6:15, sunset 18:30."""
    if tf < 0.26 or tf > 0.771:
        return 0.0
    mid = (0.26 + 0.771) / 2
    t   = (tf - mid) / ((0.771 - 0.26) / 2)
    return max(0.0, 800.0 * (1 - t * t))

def _occupied(tf: float) -> int:
    h = tf * 24
    return 1 if (8 <= h < 13) or (14 <= h < 20) else 0

def update(devices: dict, outdoor: dict) -> dict:
    tf  = _tf()
    amb = _ambient(tf)
    cur = _state["indoor_temp"]

    drift = SIMULATION["thermal_drift"] * (amb - cur)
    if devices.get("ac", False):
        sp = COMFORT["temp_setpoint"]
        if cur > sp:
            drift -= SIMULATION["ac_cooling_rate"]
    fs = devices.get("fan_speed", 0)
    if fs > 0 and _state["indoor_humidity"] > 55:
        drift -= SIMULATION["fan_cooling_rate"] * (fs / 3.0)
    _state["indoor_temp"] = round(cur + drift, 2)

    th = outdoor["humidity"] * 0.85
    if devices.get("ac", False):
        th *= 0.75
    _state["indoor_humidity"] = round(
        _state["indoor_humidity"] + 0.05 * (th - _state["indoor_humidity"]), 1)

    art = 450.0 if devices.get("light", False) else 0.0
    _state["lux"] = round(_lux(tf) + art, 1)

    _state["occupancy"] = _occupied(tf)

    base = 420.0 + (120.0 if _state["occupancy"] else 0.0)
    _state["co2"] = round(_state["co2"] + 0.1 * (base - _state["co2"]), 1)

    return dict(_state)

def get() -> dict:
    return dict(_state)
