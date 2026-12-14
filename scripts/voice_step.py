"""Voice step (free): narration script -> MP3 + timings JSON at a fixed path, skipped when nothing changed.

Script = the tts script format: {"provider": "kokoro", "voice": ..., "lang": ..., "segments": [{"id", "text", ...}]}
(any free engine from voice_providers; paid engines still need "allow_paid", Faiz's command).
Output, always the same place for the same name (default assets/library/voice/, mp3 is gitignored):
  <name>.mp3          48 kHz mono, 192 kbit/s
  <name>.voice.json   {name, script_sha, engine, voice, duration_s, segments: [{id, text, start_s, end_s,
                       words: [{w, t, e, key}]}], mp3: {bytes, duration_s, sample_rate, codec}}
Segment edges are exact (one synthesis call per segment); word times inside a segment are spread by letter count.
key = an ALL-CAPS word or a number (the trap templates show those in the accent colour).
Same script again -> skipped (script_sha matches and the mp3 is whole); force=True rebuilds.
Files are written under a temp name and renamed into place: a failed run never leaves half a file and keeps the
last good voice. No delete calls (temp audio lives in a temporary folder that Python clears)."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from .common import ROOT, log, run_cmd, tail

OUT_DIR = ROOT / "assets" / "library" / "voice"
NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def validate(script, name):
    if not NAME.match(name or ""):
        raise ValueError(f"bad voice name '{name}': use lower-case letters, digits, - and _ only")
    segs = script.get("segments")
    if not isinstance(segs, list) or not segs:
        raise ValueError("voice script has no segments")
    seen = set()
    for i, s in enumerate(segs):
        if not isinstance(s, dict) or not s.get("id"):
            raise ValueError(f"segment {i + 1} has no id")
        if not str(s.get("text", "")).strip():
            raise ValueError(f"segment {s['id']} has empty text")
        if s["id"] in seen:
            raise ValueError(f"duplicate segment id {s['id']}")
        seen.add(s["id"])


def script_sha(script):
    return hashlib.sha256(json.dumps(script, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def is_key(word):
    core = re.sub(r"[^\w]", "", word)
    return bool(core) and (core.isdigit() or (core.isupper() and len(core) >= 2))


def word_times(seg):
    """Spread the words of one segment over its exact start..end by letter count."""
    words = seg["text"].split()
    w8 = [len(re.sub(r"[^\w]", "", w)) + 1 for w in words]
    a, b, tot, acc, out = seg["start_s"], seg["end_s"], sum(w8), 0, []
    for w, n in zip(words, w8):
        t = a + (b - a) * acc / tot
        acc += n
        out.append({"w": w, "t": round(t, 3), "e": round(a + (b - a) * acc / tot, 3), "key": is_key(w)})
    return out


def probe(path):
    rc, out, err = run_cmd(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate,channels:format=duration",
                            "-of", "json", str(path)], timeout=60)
    if rc != 0:
        raise RuntimeError("voice mp3 cannot be read:\n" + tail(err))
    d = json.loads(out)
    st = d["streams"][0]
    return {"bytes": Path(path).stat().st_size, "duration_s": round(float(d["format"]["duration"]), 3),
            "sample_rate": int(st["sample_rate"]), "channels": int(st["channels"]), "codec": st["codec_name"]}


def _whole(mp3, meta, sha):
    return (mp3.exists() and meta.exists() and mp3.stat().st_size > 0
            and json.loads(meta.read_text(encoding="utf-8")).get("script_sha") == sha
            and json.loads(meta.read_text(encoding="utf-8")).get("mp3", {}).get("bytes") == mp3.stat().st_size)


def build(script, name, out_dir=None, force=False):
    """-> summary dict ({built: False} when the same script already made these files)."""
    validate(script, name)
    from . import tts
    out_dir = Path(out_dir or OUT_DIR)
    mp3, meta = out_dir / f"{name}.mp3", out_dir / f"{name}.voice.json"
    sha = script_sha(script)
    if not force and _whole(mp3, meta, sha):
        res = json.loads(meta.read_text(encoding="utf-8"))
        log(f"voice-step: {name} unchanged, skipped")
        return {"built": False, "name": name, "mp3": str(mp3), "duration_s": res["mp3"]["duration_s"], "bytes": res["mp3"]["bytes"]}
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="itcod-voice-") as td:
        wav, js = Path(td) / "voice.wav", Path(td) / "voice.json"
        res = tts.synth(script, wav, js)
        enc = Path(td) / "voice.mp3"
        rc, _, err = run_cmd(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ar", "48000", "-ac", "1",
                              "-c:a", "libmp3lame", "-b:a", "192k", str(enc)], timeout=600)
        if rc != 0:
            raise RuntimeError("voice mp3 encode failed:\n" + tail(err))
        info = probe(enc)
        if info["codec"] != "mp3" or abs(info["duration_s"] - res["duration_s"]) > 0.15:
            raise RuntimeError(f"voice mp3 check failed: {info} vs {res['duration_s']} s of voice")
        segs = [dict(s, words=word_times(s)) for s in res["segments"]]
        out = {"name": name, "script_sha": sha, "engine": res.get("engine"), "voice": res.get("voice"),
               "duration_s": res["duration_s"], "segments": segs, "mp3": info,
               "words": res.get("words"), "chars": res.get("chars")}
        tmp_mp3, tmp_meta = out_dir / f".{name}.mp3.tmp", out_dir / f".{name}.voice.json.tmp"
        tmp_mp3.write_bytes(enc.read_bytes())
        tmp_meta.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp_mp3, mp3)
        os.replace(tmp_meta, meta)
    log(f"voice-step: {name} {info['duration_s']} s, {info['bytes']} bytes")
    return {"built": True, "name": name, "mp3": str(mp3), "duration_s": info["duration_s"], "bytes": info["bytes"],
            "engine": res.get("engine"), "words": res.get("words"), "chars": res.get("chars"), "segments": len(segs)}
