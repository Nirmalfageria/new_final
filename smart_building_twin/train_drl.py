"""
train_drl.py — Train the DQN AC controller (run ONCE before app.py).
Usage: python train_drl.py
"""
import os, sys, time

try:
    import tensorflow as tf
    print(f"✅ TensorFlow {tf.__version__}")
except ImportError:
    print("❌ TensorFlow not found.\n   Run: pip install tensorflow")
    sys.exit(1)

import drl_agent
from drl_agent import EPISODES, SETPOINT, BETA

DATA = os.path.join(os.path.dirname(__file__), "..", "datatraining.txt")

def bar(ep, total, reward):
    w  = 40
    f  = int(w * ep / total)
    b  = "█" * f + "░" * (w - f)
    print(f"\r  [{b}] {ep:4d}/{total}  reward={reward:8.1f}", end="", flush=True)

def main():
    print("=" * 56)
    print("  DQN AC Controller — Offline Training")
    print("  Gupta et al. (2021) adapted for India cooling")
    print(f"  Episodes: {EPISODES}  Setpoint: {SETPOINT}°C  β={BETA}")
    print("=" * 56)

    if not os.path.exists(DATA):
        print(f"\n❌ Dataset not found:\n   {DATA}")
        sys.exit(1)

    t0    = time.time()
    agent = drl_agent.train(DATA, EPISODES, bar)
    print(f"\n\n✅ Done in {time.time()-t0:.0f}s — drl_weights.weights.h5 saved")
    print("   Now run: python app.py")

if __name__ == "__main__":
    main()
