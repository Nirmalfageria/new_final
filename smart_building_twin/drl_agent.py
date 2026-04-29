"""
drl_agent.py — Deep Q-Network (DQN) for AC control.

Implements paper: Gupta et al. (2021), Journal of Building Engineering 34, 101739
  "Energy-efficient heating control for smart buildings with deep RL"

Adapted:  Heating (Belgium, 21°C) → Cooling (India, 24°C setpoint)
State:    [T_outdoor, T_diff]                         — paper Eq. 7
Actions:  {OFF=0, ON=1}                               — paper Eq. 6
Reward:   -β·energy - (1-β)·T_diff²  (normalised)    — paper Eq. 8
Network:  Input(2)→Dense(64)→Dense(64)→Output(2)      — paper Fig. 7
Params:   exactly Table 1 of the paper
"""

import os, random
from collections import deque

# ── TensorFlow (optional — graceful fallback if not installed) ──
try:
    import numpy as np
    os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
    import tensorflow as tf
    from tensorflow import keras
    TF_OK = True
except ImportError:
    TF_OK = False

# ── Paper hyperparameters (Table 1) ────────────────────────────
LR         = 0.001
BATCH      = 32
EPISODES   = 800
GAMMA      = 0.95   # discount factor
BUF_SIZE   = 10_000
EPS_START  = 1.0
EPS_FINAL  = 0.01
EPS_DECAY  = 0.995

# ── India parameters ────────────────────────────────────────────
SETPOINT   = 24.0   # °C
BETA       = 0.4    # energy weight (0.4 energy, 0.6 comfort)
ACTION_ON  = 1
ACTION_OFF = 0

WEIGHTS    = os.path.join(os.path.dirname(__file__), "drl_weights.weights.h5")


# ── Replay Buffer ───────────────────────────────────────────────
class ReplayBuffer:
    def __init__(self):
        self.buf = deque(maxlen=BUF_SIZE)

    def push(self, s, a, r, ns, done):
        self.buf.append((s, a, r, ns, done))

    def sample(self):
        batch = random.sample(self.buf, BATCH)
        s, a, r, ns, d = zip(*batch)
        return (np.array(s, np.float32), np.array(a, np.int32),
                np.array(r, np.float32), np.array(ns, np.float32),
                np.array(d, np.float32))

    def __len__(self):
        return len(self.buf)


# ── Build Q-network ─────────────────────────────────────────────
def _build():
    m = keras.Sequential([
        keras.layers.Input(shape=(2,)),
        keras.layers.Dense(64, activation="relu"),
        keras.layers.Dense(64, activation="relu"),
        keras.layers.Dense(2),
    ])
    m.compile(optimizer=keras.optimizers.Adam(LR), loss="mse")
    return m


# ── Agent ───────────────────────────────────────────────────────
class DQNAgent:
    def __init__(self):
        self.trained = False
        self.eps     = EPS_START

        if not TF_OK:
            return

        self.qnet   = _build()
        self.target = _build()
        self.buf    = ReplayBuffer()
        self.steps  = 0

        if os.path.exists(WEIGHTS):
            try:
                self.qnet.load_weights(WEIGHTS)
                self.target.set_weights(self.qnet.get_weights())
                self.eps     = EPS_FINAL
                self.trained = True
                print(f"[DRL] ✅ Weights loaded from {WEIGHTS}")
            except Exception as e:
                print(f"[DRL] Weight load failed ({e}), will train from scratch.")

    @staticmethod
    def state(t_out: float, t_in: float) -> list:
        """Paper Eq. 7: [T_outdoor, T_diff]"""
        return [t_out, t_in - SETPOINT]

    @staticmethod
    def reward(t_in: float, ac_on: bool) -> float:
        """Paper Eq. 8 (normalised): -β·cost - (1-β)·T_diff²"""
        tdiff = abs(t_in - SETPOINT) / 10.0      # normalise to [0,1]
        cost  = (1.0 if ac_on else 0.0)           # normalised energy
        return -(BETA * cost + (1 - BETA) * tdiff ** 2)

    def act(self, t_out: float, t_in: float) -> int:
        """ε-greedy action selection."""
        if not TF_OK or random.random() < self.eps:
            return random.choice([ACTION_ON, ACTION_OFF])
        q = self.qnet.predict(
            np.array([self.state(t_out, t_in)], np.float32), verbose=0)[0]
        return int(np.argmax(q))

    def train_step(self):
        if not TF_OK or len(self.buf) < BATCH:
            return None
        s, a, r, ns, d = self.buf.sample()
        nq  = self.target.predict(ns, verbose=0)
        tgt = r + GAMMA * np.max(nq, axis=1) * (1 - d)
        cq  = self.qnet.predict(s, verbose=0)
        for i, (ai, ti) in enumerate(zip(a, tgt)):
            cq[i][ai] = ti
        h = self.qnet.fit(s, cq, verbose=0, batch_size=BATCH)
        self.steps += 1
        if self.steps % 100 == 0:
            self.target.set_weights(self.qnet.get_weights())
        return h.history["loss"][0]

    def decay(self):
        self.eps = max(EPS_FINAL, self.eps * EPS_DECAY)

    def save(self):
        if TF_OK:
            self.qnet.save_weights(WEIGHTS)
            print(f"[DRL] 💾 Saved → {WEIGHTS}")

    def predict(self, t_out: float, t_in: float):
        """Returns (action, q_on, q_off) — no exploration."""
        if not TF_OK or not self.trained:
            a = ACTION_ON if t_in > SETPOINT else ACTION_OFF
            return a, 0.0, 0.0
        q = self.qnet.predict(
            np.array([self.state(t_out, t_in)], np.float32), verbose=0)[0]
        return int(np.argmax(q)), float(q[ACTION_ON]), float(q[ACTION_OFF])


# ── Offline training on UCI occupancy dataset ───────────────────
def train(csv_path: str, episodes: int = EPISODES, cb=None) -> DQNAgent:
    if not TF_OK:
        print("[DRL] TensorFlow not found. Run: pip install tensorflow")
        return None

    import csv

    rows = []
    with open(csv_path, newline="") as f:
        for row in csv.DictReader(f):
            try:
                rows.append(float(row["Temperature"]))
            except (ValueError, KeyError):
                continue

    if not rows:
        print("[DRL] No data loaded.")
        return None

    # Remap Belgian temps (20-23°C) → India range (26-36°C)
    lo, hi = min(rows), max(rows)
    def india(t):
        return 26.0 + ((t - lo) / max(hi - lo, 1)) * 10.0

    agent   = DQNAgent()
    agent.trained = False
    agent.eps     = EPS_START

    print(f"[DRL] Training {episodes} episodes on {len(rows)} data points…")

    for ep in range(episodes):
        t_in  = india(rows[0])
        t_out = t_in + 6.0
        total = 0.0

        for i, raw in enumerate(rows):
            target = india(raw)
            s  = agent.state(t_out, t_in)
            a  = agent.act(t_out, t_in)

            # Simulate thermal response
            if a == ACTION_ON:
                t_in -= 0.05 * (t_in - SETPOINT)
            else:
                t_in += 0.02 * (t_out - t_in)
            t_in  = max(20.0, min(t_in, 42.0))
            t_out += 0.01 * (target + 6.0 - t_out)

            ns   = agent.state(t_out, t_in)
            r    = agent.reward(t_in, a == ACTION_ON)
            done = float(i == len(rows) - 1)

            agent.buf.push(s, a, r, ns, done)
            agent.train_step()
            total += r

        agent.decay()
        if cb:
            cb(ep + 1, episodes, total)
        if (ep + 1) % 100 == 0:
            print(f"  ep {ep+1}/{episodes} | reward {total:.1f} | ε {agent.eps:.3f}")

    agent.trained = True
    agent.eps     = EPS_FINAL
    agent.save()
    return agent


# ── Singleton ───────────────────────────────────────────────────
_agent = None

def get_agent() -> DQNAgent:
    global _agent
    if _agent is None:
        _agent = DQNAgent()
    return _agent
