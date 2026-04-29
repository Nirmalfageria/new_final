/* twin.js — Three.js 3D Digital Twin Room */
"use strict";

const canvas   = document.getElementById("twin-canvas");
const renderer = new THREE.WebGLRenderer({canvas, antialias:true, alpha:true});
renderer.setPixelRatio(window.devicePixelRatio);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type    = THREE.PCFSoftShadowMap;

const scene  = new THREE.Scene();
scene.fog    = new THREE.FogExp2(0x050912, 0.035);

const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 100);
camera.position.set(5.5, 4.5, 7);
camera.lookAt(0, 1, 0);

const controls = new THREE.OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.minDistance   = 3;
controls.maxDistance   = 14;
controls.maxPolarAngle = Math.PI / 2.1;
controls.target.set(0, 1, 0);

function resize() {
  const p = canvas.parentElement;
  renderer.setSize(p.clientWidth, p.clientHeight);
  camera.aspect = p.clientWidth / p.clientHeight;
  camera.updateProjectionMatrix();
}
window.addEventListener("resize", resize);
resize();

// helpers
const C = h => new THREE.Color(h);

// Materials
const floorM = new THREE.MeshStandardMaterial({color:C("#181c2a"), roughness:.9, metalness:.05});
const wallM  = new THREE.MeshStandardMaterial({color:C("#0f1424"), roughness:.85});
const ceilM  = new THREE.MeshStandardMaterial({color:C("#0d1220"), roughness:.7, metalness:.1});

// Room W=6, H=3, D=6
const W=6, H=3, D=6;

// Floor
const floor = new THREE.Mesh(new THREE.BoxGeometry(W,.1,D), floorM);
floor.position.y = -.05; floor.receiveShadow = true; scene.add(floor);
scene.add(new THREE.GridHelper(W, 12, 0x1e3a5f, 0x0a1a2e));

// Walls
function wall(gx,gy,gz, px,py,pz) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(gx,gy,gz), wallM);
  m.position.set(px,py,pz); m.receiveShadow = true; scene.add(m); return m;
}
wall(W,.1,D,   0,H+.05,0);          // ceiling (same as wall but we'll use ceilM)
wall(W,H,.1,   0,H/2,-D/2);         // back
wall(.1,H,D,  -W/2,H/2,0);          // left
wall(.1,H,D,   W/2,H/2,0);          // right

// Ceiling with different material
scene.children.find(m=>m.position.y===H+.05).material = ceilM;

// Window (right wall)
const winG = new THREE.Mesh(new THREE.BoxGeometry(.04,1.2,2),
  new THREE.MeshPhysicalMaterial({color:C("#7ec8e3"),transparent:true,opacity:.18,roughness:.05}));
winG.position.set(W/2-.02, H*.55, 0); scene.add(winG);

// ── SPLIT AC UNIT ───────────────────────────────────────────────
const acGrp = new THREE.Group();
acGrp.position.set(-1.2, H-.3, -D/2+.15);

const acBody = new THREE.Mesh(new THREE.BoxGeometry(2,.35,.2),
  new THREE.MeshStandardMaterial({color:C("#e0e8f4"),roughness:.3,metalness:.3}));
acGrp.add(acBody);

const acLed = new THREE.Mesh(new THREE.SphereGeometry(.03,8,8),
  new THREE.MeshStandardMaterial({color:C("#22c55e"),emissive:C("#22c55e"),emissiveIntensity:0}));
acLed.position.set(.85,.08,.12); acLed.name="acLed"; acGrp.add(acLed);

// vents
for(let i=-4;i<=4;i++){
  const v=new THREE.Mesh(new THREE.BoxGeometry(.18,.02,.07),
    new THREE.MeshStandardMaterial({color:C("#c0c8d8"),roughness:.5}));
  v.position.set(i*.22,-.06,.14); acGrp.add(v);
}
// AC stripe glow
const stripe = new THREE.Mesh(new THREE.BoxGeometry(1.8,.04,.06),
  new THREE.MeshStandardMaterial({color:C("#0ea5e9"),emissive:C("#0ea5e9"),emissiveIntensity:0}));
stripe.position.set(0,-.1,.14); stripe.name="stripe"; acGrp.add(stripe);
scene.add(acGrp);

// ── AC AIRFLOW PARTICLES ────────────────────────────────────────
const PC = 80;
const pPos = new Float32Array(PC*3);
const pVel = [];
for(let i=0;i<PC;i++){
  pPos[i*3]   = (Math.random()-.5)*2-1.2;
  pPos[i*3+1] = H-.4-Math.random()*.5;
  pPos[i*3+2] = -D/2+.35+Math.random()*.3;
  pVel.push({x:(Math.random()-.5)*.005, y:-(0.003+Math.random()*.004), z:.005+Math.random()*.005});
}
const pGeo = new THREE.BufferGeometry();
pGeo.setAttribute("position", new THREE.BufferAttribute(pPos,3));
const pMat = new THREE.PointsMaterial({color:C("#bae6fd"),size:.04,transparent:true,opacity:0,
  blending:THREE.AdditiveBlending,depthWrite:false});
const pts = new THREE.Points(pGeo, pMat); scene.add(pts);

// ── CEILING FAN ─────────────────────────────────────────────────
const fanGrp = new THREE.Group();
fanGrp.position.set(0, H, 0);

// canopy
fanGrp.add(Object.assign(
  new THREE.Mesh(new THREE.CylinderGeometry(.12,.12,.07,16),
    new THREE.MeshStandardMaterial({color:C("#2a2a3a"),metalness:.8,roughness:.2})),
  {position: new THREE.Vector3(0,-.04,0)}
));
// rod
const rod = new THREE.Mesh(new THREE.CylinderGeometry(.02,.02,.28,8),
  new THREE.MeshStandardMaterial({color:C("#222230"),metalness:.9}));
rod.position.y = -.22; fanGrp.add(rod);

// hub
const hub = new THREE.Mesh(new THREE.CylinderGeometry(.1,.08,.12,16),
  new THREE.MeshStandardMaterial({color:C("#1e1e2e"),metalness:.7,roughness:.3}));
hub.position.y = -.43; fanGrp.add(hub);

// blades group
const blades = new THREE.Group();
blades.position.y = -.43; blades.name = "blades";
for(let i=0;i<4;i++){
  const b = new THREE.Mesh(new THREE.BoxGeometry(1,.02,.22),
    new THREE.MeshStandardMaterial({color:C("#4a3728"),roughness:.7}));
  b.position.x = .52;
  const arm = new THREE.Group(); arm.add(b);
  arm.rotation.y = i*Math.PI/2;
  blades.add(arm);
}
fanGrp.add(blades);
scene.add(fanGrp);

// ── CEILING LIGHTS ───────────────────────────────────────────────
const spots=[], bulbs=[];
function addLight(x,z){
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(.07,12,12),
    new THREE.MeshStandardMaterial({color:C("#fffde7"),emissive:C("#fffde7"),emissiveIntensity:0}));
  bulb.position.set(x,H-.06,z); scene.add(bulb); bulbs.push(bulb);

  const housing = new THREE.Mesh(new THREE.CylinderGeometry(.11,.1,.06,16),
    new THREE.MeshStandardMaterial({color:C("#181828"),metalness:.6}));
  housing.position.set(x,H-.03,z); scene.add(housing);

  const s = new THREE.SpotLight(0xfff8e1, 0, 6, Math.PI/5, .4, 1.5);
  s.position.set(x,H-.1,z); s.target.position.set(x,0,z);
  s.castShadow = true; scene.add(s); scene.add(s.target); spots.push(s);
}
addLight(-1.5,-1); addLight(1.5,1);

// ── DESK + MONITOR ───────────────────────────────────────────────
const deskM = new THREE.MeshStandardMaterial({color:C("#1c2a3a"),roughness:.8});
const desk  = new THREE.Mesh(new THREE.BoxGeometry(2,.06,.8), deskM);
desk.position.set(-1.5,.72,1.5); desk.castShadow=desk.receiveShadow=true; scene.add(desk);
[[-0.9,-0.35],[0.9,-0.35],[-0.9,0.35],[0.9,0.35]].forEach(([dx,dz])=>{
  const leg=new THREE.Mesh(new THREE.BoxGeometry(.05,.72,.05),deskM);
  leg.position.set(-1.5+dx,.36,1.5+dz); scene.add(leg);
});
const mon=new THREE.Mesh(new THREE.BoxGeometry(.7,.5,.04),
  new THREE.MeshStandardMaterial({color:C("#111827"),roughness:.4,metalness:.6,
    emissive:C("#0a1628"),emissiveIntensity:.5}));
mon.position.set(-1.5,1.18,1.15); scene.add(mon);

// ── LIGHTS ───────────────────────────────────────────────────────
scene.add(new THREE.AmbientLight(0x0d1a2e, 1.4));
const sun = new THREE.DirectionalLight(0x1a3a5c, .4);
sun.position.set(-4,6,4); sun.castShadow=true; scene.add(sun);
const win = new THREE.PointLight(0x7ec8e3,.5,6);
win.position.set(W/2,H/2,0); scene.add(win);

// ── STATE ────────────────────────────────────────────────────────
window.twinState = {acOn:false, fanSpeed:0, lightOn:false, lightBrightness:0};
const FAN_DEG = [0, 40, 90, 160]; // deg/sec per speed
let fanAngle = 0;
const clock = new THREE.Clock();

// ── ANIMATE ──────────────────────────────────────────────────────
function animate(){
  requestAnimationFrame(animate);
  const dt = clock.getDelta();
  const st = window.twinState;

  // Fan spin
  fanAngle += THREE.MathUtils.degToRad(FAN_DEG[st.fanSpeed]||0) * dt;
  blades.rotation.y = fanAngle;

  // AC LED + stripe glow
  const led = acGrp.getObjectByName("acLed");
  const str = acGrp.getObjectByName("stripe");
  const acOn = st.acOn;
  if(led){ led.material.emissiveIntensity = acOn ? 1.0 : 0.0;
           led.material.emissive = new THREE.Color(acOn?"#22c55e":"#333"); }
  if(str){ str.material.emissiveIntensity = acOn ? .4+.3*Math.sin(Date.now()*.003) : 0; }

  // AC particles
  pMat.opacity = acOn ? .5 : 0;
  if(acOn){
    const pa = pGeo.attributes.position;
    for(let i=0;i<PC;i++){
      pa.array[i*3]   += pVel[i].x;
      pa.array[i*3+1] += pVel[i].y;
      pa.array[i*3+2] += pVel[i].z;
      if(pa.array[i*3+1]<.3){
        pa.array[i*3]   = (Math.random()-.5)*2-1.2;
        pa.array[i*3+1] = H-.4-Math.random()*.1;
        pa.array[i*3+2] = -D/2+.35+Math.random()*.1;
      }
    }
    pa.needsUpdate = true;
  }

  // Lights
  const br = st.lightBrightness/100;
  spots.forEach(s=>s.intensity=br*3);
  bulbs.forEach(b=>b.material.emissiveIntensity=br*1.5);

  controls.update();
  renderer.render(scene, camera);
}
animate();
