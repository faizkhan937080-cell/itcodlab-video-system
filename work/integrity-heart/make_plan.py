"""Integrity heart reel -> one-scene 'cutaway' plan. Run: python3 work/integrity-heart/make_plan.py <voice-name> '<SEG json [[id,start,end],...]>' [sample_seconds]
Phrase times inside a segment are proportional to the Hinglish word counts (no per-word timing: flagged in the report)."""
import json
import sys
sys.path.insert(0, ".")
from pathlib import Path

VOICE = sys.argv[1]
SEG = json.loads(sys.argv[2])
SAMPLE = float(sys.argv[3]) if len(sys.argv) > 3 else None
S = json.load(open("work/integrity-heart/script-v2.json", encoding="utf-8"))["segments"]
assert len(SEG) == len(S), (len(SEG), len(S))
LEAD = 0.15
ph = []          # (seg idx, phrase idx, t0, t1, english)
for i, (s, (_, a, b)) in enumerate(zip(S, SEG)):
    ws = [max(1, len(p["roman"].split())) for p in s["phrases"]]
    tot, cum = sum(ws), 0
    for j, (p, w) in enumerate(zip(s["phrases"], ws)):
        ph.append((i, j, a + (b - a) * cum / tot, a + (b - a) * (cum + w) / tot, p["en"]))
        cum += w
T = {(i, j): t0 for i, j, t0, _, _ in ph}
sp_end = SEG[-1][2]
ev = {"start": 0.0, "flood": T[(0, 1)], "wall": T[(1, 0)], "two": T[(1, 1)], "back": T[(2, 0)], "valves": T[(2, 1)], "flip": T[(3, 0)],
      "strings": T[(3, 1)], "starve": T[(4, 0)], "coronary": T[(4, 1)], "desync": T[(5, 0)], "node": T[(5, 1)], "count": T[(6, 0)],
      "life": T[(7, 0)], "closer": T[(8, 0)], "follow": T[(9, 0)]}
ev = {k: round(max(0.0, v - (LEAD if k != "start" else 0)), 3) for k, v in ev.items()}
ev["end"] = ev["follow"]
LOGO_T = round(sp_end + 0.55, 2)
END = round(LOGO_T + 2.6, 2)
caps = []
for k, (i, j, t0, t1, en) in enumerate(ph):
    nxt = ph[k + 1][2] if k + 1 < len(ph) else sp_end + 0.3
    caps.append({"t0": 0.0 if k == 0 else round(t0 - 0.05, 3), "t1": round(min(nxt - 0.02, t1 + 0.5), 3), "text": en})
caps[-1]["t1"] = round(sp_end + 0.4, 3)
props = {"ev": ev, "caps": caps, "end_s": END, "logo": {"src": "brand/integrity-logo.jpg", "t0": LOGO_T}, "cap_bottom": 262}
total = SAMPLE or END
scenes = [{"id": "s1", "duration_s": total, "template": "cutaway", "props": props, "transition_in": {"type": "cut"}}]
SFX = "assets/library/sfx"


def sfx(name, at, vol, dur=0.8):
    return {"src": f"{SFX}/{name}.wav", "at_s": round(max(0.0, at), 3), "duration_s": dur, "role": "sfx", "volume": vol}


sf = [sfx("softpop", ev[k] + 0.12, 0.45) for k in ("flood", "wall", "valves", "flip", "strings", "starve", "coronary", "desync", "node", "life")]
sf += [sfx("swish", ev[k] - 0.05, 0.22, 0.5) for k in ("wall", "valves", "coronary", "node", "closer")]
sf.append(sfx("softpop", LOGO_T + 0.25, 0.6))
sf = [s for s in sf if s["at_s"] < total]
voice = {"src": f"output/voice/{VOICE}/{VOICE}.wav", "at_s": 0, "role": "voice", "volume": 1.0}
music = {"src": "assets/library/music/groove-143.mp3", "at_s": 0, "duration_s": total, "role": "music", "volume": 0.16, "fade_in_s": 0.4, "fade_out_s": 2.2,
         "duck": [{"from_s": a, "to_s": b, "gain": 0.6} for _, a, b in SEG]}
plan = {"title": "Integrity heart cutaway (mildly.elsewhere style)", "fps": 30, "orientation": "portrait", "width": 1080, "height": 1920,
        "scenes": scenes, "captions": [], "audio": [voice, music] + sf, "audio_target_lufs": -14, "vignette": 0.0, "grain": False}
name = "heart3-sample" if SAMPLE else "heart3-full"
d = Path("trigger/sample")
(d / f"{name}-plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
from scripts import motion_check as mc  # noqa: E402
times = mc.beat_times({"scenes": [{"template": "cutaway", "props": props}]}) if not SAMPLE else [0.4, 1.4, 2.6, 3.6, 4.6, 5.4]
times = sorted({round(min(total - 0.1, x), 2) for x in times} | ({ev['follow'] + 0.8, ev['follow'] + 2.0, ev['follow'] + 3.3, LOGO_T + 0.2, LOGO_T + 1.2, END - 0.3} if not SAMPLE else set()))
spec = {"name": name, "plan": f"{name}-plan.json", "seconds": total, "times": times}
if not SAMPLE:
    spec.update({"cols": 6, "tile_w": 250})
(d / f"{name}-spec.json").write_text(json.dumps(spec), encoding="utf-8")
print(name, total, json.dumps(ev), len(caps), "captions", len(sf), "sfx")
