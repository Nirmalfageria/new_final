/* ui.js — Socket.IO handler + panel updates */
"use strict";

const socket = io();
const $ = id => document.getElementById(id);

socket.on("connect", () => {
  $("conn-lbl").textContent = "Live · DRL Active";
  $("conn-dot").style.background = "#34d399";
});
socket.on("disconnect", () => {
  $("conn-lbl").textContent = "Disconnected";
  $("conn-dot").style.background = "#f87171";
});

socket.on("twin_update", d => {
  const {indoor:I, outdoor:O, devices:D, reasons:R,
         energy_saved, ac_cycles, timestamp, date} = d;

  // Header
  $("hdr-time").textContent = timestamp;
  $("hdr-date").textContent = date;

  // Outdoor
  $("out-icon").textContent  = O.icon;
  $("out-temp").textContent  = `${O.temp}°C`;
  $("out-hum").textContent   = `${O.humidity}%`;
  $("out-feels").textContent = `${O.feels_like}°C`;
  $("out-desc").textContent  = `${O.icon}  ${O.description}`;

  // Indoor
  $("in-temp").textContent = I.indoor_temp.toFixed(1);
  $("in-hum").textContent  = I.indoor_humidity.toFixed(0);
  $("in-lux").textContent  = I.lux.toFixed(0);
  $("in-co2").textContent  = I.co2.toFixed(0);
  $("si-temp").classList.toggle("alert", I.indoor_temp > 28);
  $("si-hum").classList.toggle("alert",  I.indoor_humidity > 75);

  // Occupancy
  const ob = $("occ-badge");
  if(I.occupancy){ ob.textContent="Occupied"; ob.classList.add("occ"); }
  else           { ob.textContent="Unoccupied"; ob.classList.remove("occ"); }

  // Comfort
  $("comfort-txt").textContent = R.summary;

  // DRL panel
  const drlMode = R.drl_mode || "—";
  $("drl-mode").textContent = drlMode==="drl"?"🧠 Active":drlMode==="rule_fallback"?"⚙️ Rule fallback":"💤 Standby";
  $("q-on").textContent  = D.drl_q_on  !== undefined ? D.drl_q_on.toFixed(4)  : "—";
  $("q-off").textContent = D.drl_q_off !== undefined ? D.drl_q_off.toFixed(4) : "—";
  const tdiff = I.indoor_temp - 24.0;
  $("t-diff").textContent = `${tdiff >= 0 ? "+" : ""}${tdiff.toFixed(2)}°C`;

  // ── AC ────────────────────────────────────────────────────────
  const cardAC = $("card-ac");
  const acSt   = $("ac-status");
  if(D.ac){
    acSt.textContent = "COOLING ❄️"; acSt.className = "dev-status s-cool";
    cardAC.classList.add("ac-on");
    $("ac-toggle").classList.add("on");
  } else {
    acSt.textContent = "OFF"; acSt.className = "dev-status";
    cardAC.classList.remove("ac-on");
    $("ac-toggle").classList.remove("on");
  }
  $("ac-mode").textContent = drlMode==="drl" ? "DQN 🧠" : "RULE";
  $("ac-reason").textContent = R.ac;

  // ── FAN ───────────────────────────────────────────────────────
  const spd = D.fan_speed;
  const fanSt = $("fan-status");
  const SLBL  = ["OFF","LOW","MED","HIGH"];
  if(spd > 0){
    fanSt.textContent = `${SLBL[spd]} 🌀`; fanSt.className="dev-status s-on";
    $("card-fan").classList.add("fan-on");
  } else {
    fanSt.textContent = "OFF"; fanSt.className="dev-status";
    $("card-fan").classList.remove("fan-on");
  }
  for(let i=0;i<=3;i++){
    const dot=$(`sb${i}`);
    dot.classList.toggle("on", i<=spd && spd>0);
  }
  const sl = $("fan-lbl");
  sl.textContent = SLBL[spd];
  sl.classList.toggle("on", spd>0);
  $("fan-reason").textContent = R.fan;

  // ── LIGHT ─────────────────────────────────────────────────────
  const br = D.light_brightness;
  const ltSt = $("light-status");
  if(D.light){
    ltSt.textContent=`ON · ${br}% 💡`; ltSt.className="dev-status s-amb";
    $("card-light").classList.add("lt-on");
    $("light-toggle").classList.add("on");
  } else {
    ltSt.textContent="OFF"; ltSt.className="dev-status";
    $("card-light").classList.remove("lt-on");
    $("light-toggle").classList.remove("on");
  }
  $("br-fill").style.width = `${br}%`;
  $("br-pct").textContent  = `${br}%`;
  $("light-reason").textContent = R.light;

  // ── ENERGY ────────────────────────────────────────────────────
  $("e-saved").textContent  = energy_saved.toFixed(4);
  $("e-cycles").textContent = ac_cycles;

  // ── SYNC 3D ───────────────────────────────────────────────────
  window.twinState = {
    acOn:D.ac, fanSpeed:D.fan_speed,
    lightOn:D.light, lightBrightness:D.light_brightness,
  };
});

// Manual toggles
["ac-toggle","light-toggle"].forEach(id=>{
  const el = document.getElementById(id);
  if(!el) return;
  el.addEventListener("click", ()=>{
    const dev  = id.replace("-toggle","");
    const isOn = el.classList.contains("on");
    socket.emit("manual_override",{device:dev, value:!isOn});
  });
});
