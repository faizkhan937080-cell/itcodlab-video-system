"""Medical AI ranked (glass bars) -> one-scene 'rankbars' plan + captions + sfx. Run:
python3 work/health-ai-rank/make_plan.py <voice-name> '<SEG json [[id,start,end],...]>' [sample_seconds]
Word times inside a segment are proportional to character counts (no per-word timing: flagged in the report)."""
import json
import sys
sys.path.insert(0, ".")
from pathlib import Path

VOICE = sys.argv[1]
SEG = json.loads(sys.argv[2])
SAMPLE = float(sys.argv[3]) if len(sys.argv) > 3 else None
S = json.load(open("work/health-ai-rank/script-v1.json", encoding="utf-8"))["segments"]
assert len(SEG) == len(S), (len(SEG), len(S))
LEAD = 0.12
st = {s[0]: s for s in SEG}
sp_end = SEG[-1][2]
ev = {"hook": 0.0, "hook2": st["s2"][1] - LEAD, "ghosts": st["s3"][1] - LEAD, "n3": st["s4"][1] - LEAD, "n2": st["s5"][1] - LEAD, "n1": st["s6"][1] - LEAD,
      "wrap": st["s7"][1] - LEAD, "follow": st["s8"][1] - LEAD}
ev = {k: round(max(0.0, v), 3) for k, v in ev.items()}
LOGO_T = round(sp_end + 0.5, 2)
END = round(LOGO_T + 2.6, 2)
ev["end"] = LOGO_T
caps = []
for s, (_, a, b) in zip(S, SEG):
    ws = s["text"].replace(",", "").split()
    tot = sum(len(w) + 1 for w in ws)
    cum = 0
    words = []
    for w in ws:
        t0 = a + (b - a) * cum / tot
        cum += len(w) + 1
        words.append({"text": w, "start_s": round(t0, 3), "end_s": round(a + (b - a) * cum / tot, 3)})
    caps.append({"text": " ".join(ws), "start_s": words[0]["start_s"], "end_s": words[-1]["end_s"], "words": words})
caps_style = {"look": "ext", "component": "caption-active-pop", "font": "Montserrat", "y": 0.68, "max_width": 0.94,
              "props": {"fontSize": 104, "fontWeight": 900, "activeColor": "#19E3B5", "combineTokensWithinMilliseconds": 900, "popScale": 1.1}}
props = {"ev": ev, "end_s": END, "logo": {"src": "brand/integrity-logo.jpg", "t0": LOGO_T}}
total = SAMPLE or END
scenes = [{"id": "s1", "duration_s": total, "template": "rankbars", "props": props, "transition_in": {"type": "cut"}}]
SFX = "assets/library/sfx"


def sfx(name, at, vol, dur=0.8):
    return {"src": f"{SFX}/{name}.wav", "at_s": round(max(0.0, at), 3), "duration_s": dur, "role": "sfx", "volume": vol}


sf = [sfx("boom", 0.05, 0.5, 1.2), sfx("boom", ev["hook2"] + 0.05, 0.4, 1.2), sfx("swish", ev["ghosts"] - 0.05, 0.22, 0.5)]
for k in ("n3", "n2", "n1"):
    sf.append(sfx("softpop", ev[k] + 3.05, 0.35))
for k in ("n3", "n2", "n1"):
    sf += [sfx("softpop", ev[k] + 0.1, 0.5), sfx("swish", ev[k] - 0.1, 0.22, 0.5)]
sf += [sfx("boom", ev["n1"] + 0.9, 0.45, 1.2), sfx("ding", ev["wrap"] + 0.1, 0.35, 0.8), sfx("softpop", ev["follow"] + 0.15, 0.5), sfx("softpop", LOGO_T + 0.25, 0.6)]
sf = [s for s in sf if s["at_s"] < total]
voice = {"src": f"output/voice/{VOICE}/{VOICE}.wav", "at_s": 0, "role": "voice", "volume": 1.0}
music = {"src": "assets/library/music/groove-143.mp3", "at_s": 0, "duration_s": total, "role": "music", "volume": 0.12, "fade_in_s": 0.4, "fade_out_s": 2.0,
         "duck": [{"from_s": a, "to_s": b, "gain": 0.6} for _, a, b in SEG]}
plan = {"title": "Medical AI ranked - glass bars (Integrity Hospital)", "fps": 30, "orientation": "portrait", "width": 1080, "height": 1920,
        "scenes": scenes, "captions": caps, "caption_style": caps_style, "audio": [voice, music] + sf, "audio_target_lufs": -14, "vignette": 0.0, "grain": False}
name = "airank-sample" if SAMPLE else "airank-full"
d = Path("trigger/sample")
(d / f"{name}-plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
from scripts import motion_check as mc  # noqa: E402
times = mc.beat_times({"scenes": [{"template": "rankbars", "props": props}]})
extra = {0.4, 1.4, ev["hook2"] + 1.2, ev["ghosts"] + 0.8, ev["wrap"] + 2.0, ev["follow"] + 0.8, LOGO_T + 0.2, LOGO_T + 1.2, END - 0.3}
times = sorted({round(min(total - 0.1, x), 2) for x in times + list(extra)})
spec = {"name": name, "plan": f"{name}-plan.json", "seconds": total, "times": times}
if not SAMPLE:
    spec.update({"cols": 6, "tile_w": 250})
(d / f"{name}-spec.json").write_text(json.dumps(spec), encoding="utf-8")
print(name, total, json.dumps(ev), len(caps), "captions", len(sf), "sfx")
