"""Trap reels from one script file: ./run trap-reel <script.json> -> voice (free) + plan + spec.

Script (JSON):
  {"name": "sugartrap-v3", "template": "sugartrap", "title": "...",
   "voice": {"provider": "kokoro", "voice": "hf_alpha", "lang": "hi", "speed": 1.0},
   "music": {"src": "assets/library/music/groove-143.mp3", "volume": 0.09},          (optional)
   "logo": "assets/library/logos/integrity.png",                                    (optional, template default)
   "scenes": [{"lines": ["line one", "line two"], "sfx": [{"src": ..., "at": 0.0, "volume": 0.3}]}, ...]}
One entry in "scenes" per sub-scene of the template (config/trap-templates.json). Each line is one voice segment;
ALL-CAPS words and numbers become accent words in the captions. sfx "at" is seconds after the scene starts
(default: one whoosh at every scene start).
Writes trigger/sample/<name>-plan.json and <name>-spec.json (no render starts; the sample workflow renders a spec),
and the voice to assets/library/voice/<name>.mp3 (+ .voice.json). --dry-run estimates the timings from the text
(no voice made) to check a script before spending time on the voice.
The hand-made reels (sugartrap-tara, bloodtrap-tara) are not touched: this only adds new files."""
import json
import re
from pathlib import Path

from .common import ROOT, log
from . import voice_step

TEMPLATES = ROOT / "config" / "trap-templates.json"
OUT_DIR = ROOT / "trigger" / "sample"
NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
WORD_S = 0.4          # dry-run estimate: Hinglish narration ~150 words a minute
LINE_PAUSE, SCENE_PAUSE, TAIL = 0.25, 0.5, 0.3


def templates():
    return {k: v for k, v in json.loads(TEMPLATES.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def _asset(path, what):
    if not isinstance(path, str) or not path.startswith("assets/") or ".." in Path(path).parts:
        raise ValueError(f"{what}: path must be inside assets/ ('{path}')")


def validate_script(s):
    if not NAME.match(str(s.get("name", ""))):
        raise ValueError(f"bad name '{s.get('name')}': lower-case letters, digits, - and _ only")
    tpl = templates().get(s.get("template"))
    if not tpl:
        raise ValueError(f"unknown template '{s.get('template')}' (have: {', '.join(templates())})")
    if not isinstance(s.get("voice"), dict):
        raise ValueError("voice settings missing (e.g. {\"provider\": \"kokoro\", \"voice\": \"hf_alpha\", \"lang\": \"hi\"})")
    scenes = s.get("scenes") or []
    if len(scenes) != tpl["scenes"]:
        raise ValueError(f"template {s['template']} needs exactly {tpl['scenes']} scenes, script has {len(scenes)}")
    for i, sc in enumerate(scenes, 1):
        lines = sc.get("lines") or []
        if not lines or any(not str(x).strip() for x in lines):
            raise ValueError(f"scene {i} needs at least one line and no empty lines")
        for fx in sc.get("sfx", []):
            _asset(fx.get("src"), f"scene {i} sfx")
    if s.get("music"):
        _asset(s["music"].get("src"), "music")
    if s.get("logo"):
        _asset(s["logo"], "logo")


def voice_script(s):
    segs = []
    for i, sc in enumerate(s["scenes"], 1):
        for j, line in enumerate(sc["lines"], 1):
            last = j == len(sc["lines"])
            segs.append({"id": f"c{i}l{j}", "text": str(line).strip(), "pause_after_s": SCENE_PAUSE if last else LINE_PAUSE})
    return dict(s["voice"], segments=segs)


def estimate_voice(vscript, name):
    """Dry run: timings from word counts, same shape as a real <name>.voice.json."""
    t, segs = 0.15, []
    for seg in vscript["segments"]:
        d = WORD_S * len(seg["text"].split())
        row = {"id": seg["id"], "text": seg["text"], "start_s": round(t, 3), "end_s": round(t + d, 3)}
        segs.append(dict(row, words=voice_step.word_times(row)))
        t += d + seg["pause_after_s"]
    return {"name": name, "duration_s": round(t, 3), "segments": segs, "mp3": {"duration_s": round(t, 3)}, "estimated": True}


def _caps(segments):
    caps = []
    for seg in segments:
        ws = seg["words"]
        groups = [ws[k:k + 3] for k in range(0, len(ws), 3)]
        for g, nxt in zip(groups, groups[1:] + [None]):
            caps.append({"s": g[0]["t"], "e": nxt[0]["t"] if nxt else seg["end_s"],
                         "words": [{"w": w["w"], "key": w["key"], "t": w["t"]} for w in g]})
    return caps


def build(s, voice):
    """-> (plan, spec) from a validated script and its voice timings (pure: no files, no network)."""
    validate_script(s)
    tpl = templates()[s["template"]]
    segs = voice["segments"]
    voice_s = float(voice["mp3"]["duration_s"])
    total = round(voice_s + TAIL, 2)
    firsts = [next(x["start_s"] for x in segs if x["id"] == f"c{i}l1") for i in range(1, tpl["scenes"] + 1)]
    sc = [0.0] + [round(max(f - 0.1, 0.0), 2) for f in firsts[1:]] + [total]
    audio = [{"src": f"assets/library/voice/{s['name']}.mp3", "at_s": 0.0, "trim_start_s": 0.0, "duration_s": voice_s,
              "role": "voice", "volume": 1.0, "fade_in_s": 0.01, "fade_out_s": 0.15}]
    if s.get("music"):
        m = s["music"]
        audio.append({"src": m["src"], "at_s": 0, "duration_s": total, "role": "music", "volume": float(m.get("volume", 0.09)),
                      "fade_in_s": 0.2, "fade_out_s": 0.6,
                      "duck": [{"from_s": round(max(x["start_s"] - 0.05, 0), 2), "to_s": round(x["end_s"] + 0.05, 2), "gain": 0.55}
                               for x in segs]})
    for i, scene in enumerate(s["scenes"]):
        for fx in scene.get("sfx") or [{"src": "assets/library/sfx/whoosh.wav", "at": 0.0, "volume": 0.3}]:
            audio.append({"src": fx["src"], "at_s": round(sc[i] + float(fx.get("at", 0.0)) + (0.1 if i == 0 else 0), 3),
                          "duration_s": float(fx.get("duration_s", 0.6)), "role": "sfx", "volume": float(fx.get("volume", 0.3))})
    plan = {"title": s.get("title") or s["name"], "fps": 30, "orientation": "portrait", "width": 1080, "height": 1920,
            "scenes": [{"id": "s1", "duration_s": total, "template": s["template"],
                        "props": {"caps": _caps(segs), "sc": sc, "logo": s.get("logo") or tpl["logo"]},
                        "transition_in": {"type": "cut"}}],
            "captions": [], "audio": audio, "audio_target_lufs": -14, "vignette": 0.0, "grain": False}
    n = 30
    times = [round(0.4 + k * (total - 0.5) / (n - 1), 1) for k in range(n)]
    spec = {"name": s["name"], "plan": f"{s['name']}-plan.json", "seconds": total, "times": times, "cols": 6, "tile_w": 250}
    return plan, spec


def run(script_path, out_dir=None, dry_run=False, force_voice=False, voice_dir=None):
    s = json.loads(Path(script_path).read_text(encoding="utf-8"))
    validate_script(s)
    vscript = voice_script(s)
    if dry_run:
        voice = estimate_voice(vscript, s["name"])
    else:
        vdir = Path(voice_dir or voice_step.OUT_DIR)
        voice_step.build(vscript, s["name"], vdir, force=force_voice)
        voice = json.loads((vdir / f"{s['name']}.voice.json").read_text(encoding="utf-8"))
    plan, spec = build(s, voice)
    from .dna import validate
    errs = validate("scene", plan)
    if errs:
        raise ValueError("plan does not match the scene schema: " + "; ".join(errs[:3]))
    out = Path(out_dir or OUT_DIR)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{s['name']}-plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / f"{s['name']}-spec.json").write_text(json.dumps(spec, ensure_ascii=False) + "\n", encoding="utf-8")
    res = {"name": s["name"], "template": s["template"], "seconds": spec["seconds"], "scene_starts": plan["scenes"][0]["props"]["sc"],
           "captions": len(plan["scenes"][0]["props"]["caps"]), "plan": str(out / spec["plan"]), "dry_run": dry_run}
    log(f"trap-reel: {res['name']} {res['seconds']} s, {res['captions']} caption groups" + (" (dry run)" if dry_run else ""))
    return res
