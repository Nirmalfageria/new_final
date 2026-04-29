"""
app.py — Flask + Socket.IO server for the Smart Building Digital Twin.
Start: python app.py  →  open http://localhost:5000
"""
import threading, time, datetime

import eventlet
eventlet.monkey_patch()

from flask import Flask, render_template
from flask_socketio import SocketIO

import config, outdoor, simulator, automation

app    = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
sio    = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")

# Shared state
_outdoor = config.SIMULATION["outdoor_fallback"].copy()
_indoor  = simulator.get()
_devices = {"ac":False,"fan_speed":0,"light":False,
            "light_brightness":0,"drl_q_on":0.0,"drl_q_off":0.0}
_reasons = {"ac":"","fan":"","light":"","summary":"Initialising…","drl_mode":"standby"}
_energy  = 0.0
_cycles  = 0
_last_ac = False


def outdoor_loop():
    global _outdoor
    while True:
        _outdoor = outdoor.fetch_outdoor_weather()
        eventlet.sleep(config.OWM_POLL_INTERVAL)


def control_loop():
    global _indoor, _devices, _reasons, _energy, _cycles, _last_ac
    iv = config.SIMULATION["update_interval"]
    while True:
        _indoor  = simulator.update(_devices, _outdoor)
        _devices, _reasons = automation.decide(_indoor, _outdoor, _devices)

        if _last_ac and not _devices["ac"]:
            _cycles += 1
        _last_ac = _devices["ac"]

        if not _devices["ac"]:
            _energy += (1.5 * iv) / 3600.0

        now = datetime.datetime.now()
        payload = {
            "timestamp"   : now.strftime("%H:%M:%S"),
            "date"        : now.strftime("%A, %d %B %Y"),
            "indoor"      : _indoor,
            "outdoor"     : _outdoor,
            "devices"     : _devices,
            "reasons"     : _reasons,
            "energy_saved": round(_energy, 4),
            "ac_cycles"   : _cycles,
        }
        sio.emit("twin_update", payload)
        eventlet.sleep(iv)


@app.route("/")
def index():
    return render_template("index.html")


@sio.on("connect")
def on_connect():
    now = datetime.datetime.now()
    sio.emit("twin_update", {
        "timestamp"   : now.strftime("%H:%M:%S"),
        "date"        : now.strftime("%A, %d %B %Y"),
        "indoor"      : _indoor, "outdoor": _outdoor,
        "devices"     : _devices, "reasons": _reasons,
        "energy_saved": round(_energy, 4), "ac_cycles": _cycles,
    })


@sio.on("manual_override")
def on_override(data):
    global _devices
    dev, val = data.get("device"), data.get("value")
    if dev == "ac":        _devices["ac"]        = bool(val)
    elif dev == "fan_speed": _devices["fan_speed"] = int(val)
    elif dev == "light":   _devices["light"]     = bool(val)



if __name__ == "__main__":
    print("=" * 56)
    print("  Smart Building Digital Twin — NIT Calicut")
    print(f"  Open: http://localhost:{config.FLASK_PORT}")
    print("=" * 56)
    _outdoor = outdoor.fetch_outdoor_weather()
    print(f"  Outdoor: {_outdoor['temp']}°C  {_outdoor['humidity']}%RH  {_outdoor['icon']}")
    print("=" * 56)
    eventlet.spawn(outdoor_loop)
    eventlet.spawn(control_loop)
    sio.run(app, host=config.FLASK_HOST, port=config.FLASK_PORT, debug=False)
