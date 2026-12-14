"""Voice step: script -> MP3 + timings at a fixed path. Offline: the TTS engine is a fake tone, ffmpeg is real."""
import json
import shutil

import numpy as np
import pytest

from scripts import tts, voice_step as vs

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg missing")

SCRIPT = {"provider": "kokoro", "voice": "hf_alpha", "lang": "hi",
          "segments": [{"id": "s1", "text": "Pack ke front par likha NO ADDED SUGAR", "pause_after_s": 0.3},
                       {"id": "s2", "text": "sabse bada LABEL TRAP hota hai"}]}


@pytest.fixture
def fake_tts(monkeypatch):
    calls = []

    def synth(script, out_wav, out_json):
        import soundfile as sf
        calls.append(script)
        t, rows, parts = 0.15, [], [np.zeros(int(0.15 * 48000))]
        for seg in script["segments"]:
            d = 0.08 * len(seg["text"].split())
            parts += [0.2 * np.sin(np.linspace(0, 440 * 2 * np.pi * d, int(d * 48000))),
                      np.zeros(int(float(seg.get("pause_after_s", 0.25)) * 48000))]
            rows.append({"id": seg["id"], "text": seg["text"], "start_s": round(t, 3), "end_s": round(t + d, 3)})
            t += d + float(seg.get("pause_after_s", 0.25))
        y = np.concatenate(parts)
        sf.write(str(out_wav), y.astype(np.float32), 48000)
        res = {"engine": "fake", "voice": script.get("voice"), "duration_s": round(len(y) / 48000, 3),
               "segments": rows, "words": 12, "chars": 60}
        open(out_json, "w").write(json.dumps(res))
        return res
    monkeypatch.setattr(tts, "synth", synth)
    return calls


def test_builds_mp3_and_timings_at_fixed_path(tmp_path, fake_tts):
    res = vs.build(SCRIPT, "trap-x", tmp_path)
    mp3, js = tmp_path / "trap-x.mp3", tmp_path / "trap-x.voice.json"
    assert res["built"] and mp3.stat().st_size > 1000 and js.exists()
    meta = json.loads(js.read_text())
    assert meta["mp3"]["codec"] == "mp3" and meta["mp3"]["sample_rate"] == 48000
    assert abs(meta["mp3"]["duration_s"] - meta["duration_s"]) < 0.15
    for seg in meta["segments"]:
        ts = [w["t"] for w in seg["words"]]
        assert ts == sorted(ts) and seg["start_s"] <= ts[0] and seg["words"][-1]["e"] <= seg["end_s"] + 1e-6
    assert [w["key"] for w in meta["segments"][1]["words"]] == [False, False, True, True, False, False]
    assert not list(tmp_path.glob("*.tmp*"))                       # nothing half-written left behind


def test_same_script_is_skipped_and_force_rebuilds(tmp_path, fake_tts):
    vs.build(SCRIPT, "trap-x", tmp_path)
    again = vs.build(SCRIPT, "trap-x", tmp_path)
    assert not again["built"] and len(fake_tts) == 1
    vs.build(SCRIPT, "trap-x", tmp_path, force=True)
    assert len(fake_tts) == 2


def test_changed_text_rebuilds(tmp_path, fake_tts):
    vs.build(SCRIPT, "trap-x", tmp_path)
    s2 = json.loads(json.dumps(SCRIPT))
    s2["segments"][1]["text"] += " sach mein"
    assert vs.build(s2, "trap-x", tmp_path)["built"] and len(fake_tts) == 2


@pytest.mark.parametrize("bad, msg", [
    ({"segments": []}, "no segments"),
    ({"segments": [{"id": "a", "text": "  "}]}, "empty text"),
    ({"segments": [{"id": "a", "text": "x"}, {"id": "a", "text": "y"}]}, "duplicate"),
    ({"segments": [{"text": "x"}]}, "id"),
])
def test_bad_scripts_stop_before_any_file(tmp_path, fake_tts, bad, msg):
    out = tmp_path / "voice"
    with pytest.raises(ValueError, match=msg):
        vs.build(bad, "trap-x", out)
    assert not out.exists() and not fake_tts


def test_bad_name_is_refused(tmp_path, fake_tts):
    with pytest.raises(ValueError, match="name"):
        vs.build(SCRIPT, "../escape", tmp_path)


def test_failed_engine_keeps_the_last_good_voice(tmp_path, fake_tts, monkeypatch):
    vs.build(SCRIPT, "trap-x", tmp_path)
    before = (tmp_path / "trap-x.mp3").read_bytes()

    def boom(*a, **k):
        raise RuntimeError("engine down")
    monkeypatch.setattr(tts, "synth", boom)
    with pytest.raises(RuntimeError, match="engine down"):
        vs.build(SCRIPT, "trap-x", tmp_path, force=True)
    assert (tmp_path / "trap-x.mp3").read_bytes() == before and not list(tmp_path.glob("*.tmp*"))
