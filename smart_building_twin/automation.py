"""
automation.py — AC via DRL, Fan + Light via rules.
"""
from config import COMFORT
import drl_agent as _drl

_agent = None

def _get():
    global _agent
    if _agent is None:
        _agent = _drl.get_agent()
    return _agent

def _fan_speed(temp, hum):
    if hum  > COMFORT["humidity_fan_high"]: return 3
    if temp > COMFORT["temp_fan_high"]:     return 3
    if temp > COMFORT["temp_fan_med"]:      return 2
    if temp > COMFORT["temp_fan_low"]:      return 1
    return 0

def _brightness(lux):
    if lux < COMFORT["lux_light_on"]:  return 100
    if lux < COMFORT["lux_light_dim"]: return 50
    return 0

def _heat_index(t, h):
    hi = (-8.78469475556 + 1.61139411*t + 2.3385248*h
          - 0.14611605*t*h - 0.012308094*t**2
          - 0.016424828*h**2 + 0.002211732*t**2*h
          + 0.00072546*t*h**2 - 0.000003582*t**2*h**2)
    return round(max(t, hi), 1)

def _label(hi):
    if hi < 27: return "😊 Comfortable"
    if hi < 32: return "🌡️ Warm"
    if hi < 39: return "🥵 Hot"
    if hi < 46: return "🔥 Very Hot"
    return "⚠️ Extreme Heat"

def decide(indoor, outdoor, prev):
    t, h  = indoor["indoor_temp"], indoor["indoor_humidity"]
    lux   = indoor["lux"]
    occ   = bool(indoor["occupancy"])
    to    = outdoor["temp"]
    oh    = outdoor["humidity"]

    dev = dict(prev)
    rsn = {}

    if not occ:
        dev = {"ac":False,"fan_speed":0,"light":False,
               "light_brightness":0,"drl_q_on":0.0,"drl_q_off":0.0}
        rsn = {"ac":"Room empty — AC OFF","fan":"Room empty — Fan OFF",
               "light":"Room empty — Light OFF",
               "summary":"🏠 Room is empty. All devices OFF.",
               "drl_mode":"standby"}
        return dev, rsn

    # ── AC via DRL ──────────────────────────────────────────────
    ag = _get()
    action, q_on, q_off = ag.predict(to, t)
    ac = (action == _drl.ACTION_ON)

    # Fallback rule if not trained yet
    if not ag.trained:
        ac = (t > COMFORT["temp_ac_on"] or h > COMFORT["humidity_ac_on"])
        drl_mode = "rule_fallback"
        rsn["ac"] = (f"⚙️ Rule fallback — {'AC ON' if ac else 'AC OFF'} "
                     f"(temp={t:.1f}°C, RH={h:.0f}%)")
    else:
        drl_mode = "drl"
        td = t - _drl.SETPOINT
        if ac:
            rsn["ac"] = (f"🧠 DQN → AC ON  [Q_on={q_on:.3f} > Q_off={q_off:.3f}]  "
                         f"T_diff={td:+.1f}°C from {_drl.SETPOINT}°C")
        else:
            rsn["ac"] = (f"🧠 DQN → AC OFF [Q_off={q_off:.3f} > Q_on={q_on:.3f}]  "
                         f"T_diff={td:+.1f}°C — saving energy")

    dev["ac"]        = ac
    dev["drl_q_on"]  = round(q_on, 4)
    dev["drl_q_off"] = round(q_off, 4)

    # ── Light via rules ─────────────────────────────────────────
    br = _brightness(lux)
    dev["light"]            = br > 0
    dev["light_brightness"] = br
    if br == 100: rsn["light"] = f"💡 Dark ({lux:.0f} lux) — Light ON"
    elif br == 50: rsn["light"] = f"💡 Dim ({lux:.0f} lux) — Light 50%"
    else: rsn["light"] = f"🌞 Bright ({lux:.0f} lux) — Light OFF"

    # ── Fan via rules ───────────────────────────────────────────
    spd = _fan_speed(t, h)
    if ac and t < _drl.SETPOINT + 1:
        spd = min(spd, 1)
    dev["fan_speed"] = spd
    lbl = {0:"OFF",1:"LOW",2:"MED",3:"HIGH"}
    rsn["fan"] = f"🌀 Fan {lbl[spd]} (temp={t:.1f}°C, RH={h:.0f}%)"

    # ── Summary ─────────────────────────────────────────────────
    hi = _heat_index(t, h)
    rsn["summary"]  = (f"{_label(hi)}  |  Indoor {t:.1f}°C/{h:.0f}%RH  "
                       f"|  Outdoor {to:.1f}°C/{oh:.0f}%RH")
    rsn["drl_mode"] = drl_mode
    return dev, rsn
