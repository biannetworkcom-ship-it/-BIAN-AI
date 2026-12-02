"""Sound for BIAN motion Reels: soft synthesized effects (whoosh on scene changes, pop on reveals).
Royalty-free, generated here. Background music is mixed in afterwards by tools/reel.sh if music/bg.mp3 exists.
Usage: python3 sfx.py timeline.json out.wav"""
import json, sys, wave
import numpy as np
SR = 44100

def whoosh(rng, dur=0.55):
    n = int(SR * dur); t = np.arange(n) / SR; noise = rng.random(n) * 2 - 1
    a = np.linspace(0.02, 0.35, n); y = np.empty(n); acc = acc2 = 0.0
    for i in range(n):
        acc += a[i] * (noise[i] - acc); acc2 += 0.01 * (acc - acc2); y[i] = acc - acc2
    return y * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5 * 1.6

def pop(freq=980, dur=0.09):
    t = np.arange(int(SR * dur)) / SR
    return np.sin(2 * np.pi * freq * t * (1 + 0.4 * np.exp(-t * 40))) * np.exp(-t * 38) * 0.35

tl = json.load(open(sys.argv[1]))
T = tl["T"]; rng = np.random.default_rng(3)
mix = np.zeros(int(SR * (T + 0.5)))
def add(sig, at, g):
    i = max(0, int(at * SR)); mix[i:i + len(sig)] += sig[: len(mix) - i] * g
for c in tl["cues"]:
    if c["k"] == "whoosh": add(whoosh(rng), c["t"], 0.55)
    else: add(pop(), c["t"], 0.5)
mix = mix[: int(SR * T)]
mix /= max(1e-6, np.abs(mix).max()) / 0.5
x = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.stack([x, x], 1).tobytes())
print("ok", sys.argv[2])
