"""Script-driven trap reels: one script file -> voice + plan + spec. Offline (the voice step is faked)."""
import copy
import json

import pytest

from scripts import trap_reel as tr, voice_step
from scripts.common import ROOT
from scripts.dna import validate

SCRIPT = {"name": "trap-demo", "template": "bloodtrap", "title": "Demo trap",
          "voice": {"provider": "kokoro", "voice": "hf_alpha", "lang": "hi"},
          "music": {"src": "assets/library/music/groove-143.mp3", "volume": 0.09},
          "scenes": [{"lines": [f"Scene {i} ka PEHLA point", "aur DUSRA bhi"]} for i in range(1, 7)]}


def fake_voice(vscript, name):
    t, segs = 0.15, []
    for s in vscript["segments"]:
        d = 0.3 * len(s["text"].split())
        seg = {"id": s["id"], "text": s["text"], "start_s": round(t, 3), "end_s": round(t + d, 3)}
        segs.append(dict(seg, words=voice_step.word_times(seg)))
        t += d + s["pause_after_s"]
    return {"name": name, "duration_s": round(t, 3), "segments": segs, "mp3": {"duration_s": round(t, 3)}}


def test_script_builds_a_valid_plan_and_spec():
    plan, spec = tr.build(SCRIPT, fake_voice(tr.voice_script(SCRIPT), "trap-demo"))
    assert validate("scene", plan) == []
    sc = plan["scenes"][0]["props"]["sc"]
    assert len(sc) == 7 and sc[0] == 0 and sc == sorted(sc) and sc[-1] == plan["scenes"][0]["duration_s"]
    assert plan["scenes"][0]["template"] == "bloodtrap"
    caps = plan["scenes"][0]["props"]["caps"]
    words = [w for c in caps for w in c["words"]]
    assert len(words) == sum(len(l.split()) for s in SCRIPT["scenes"] for l in s["lines"])
    assert all(len(c["words"]) <= 3 and c["s"] < c["e"] for c in caps)
    assert [w["w"] for w in words if w["key"]][:3] == ["1", "PEHLA", "DUSRA"]       # numbers and ALL CAPS stand out
    voice = [a for a in plan["audio"] if a["role"] == "voice"]
    assert voice == [dict(voice[0], src="assets/library/voice/trap-demo.mp3")]
    music = [a for a in plan["audio"] if a["role"] == "music"][0]
    assert len(music["duck"]) == 12 and music["duration_s"] == spec["seconds"]
    assert spec["name"] == "trap-demo" and spec["plan"] == "trap-demo-plan.json" and len(spec["times"]) == 30


def test_each_scene_starts_when_its_first_line_is_spoken():
    v = fake_voice(tr.voice_script(SCRIPT), "trap-demo")
    plan, _ = tr.build(SCRIPT, v)
    sc = plan["scenes"][0]["props"]["sc"]
    firsts = [s["start_s"] for s in v["segments"] if s["id"].endswith("l1")]
    for k in range(1, 6):
        assert firsts[k] - 0.2 <= sc[k] <= firsts[k]


@pytest.mark.parametrize("change, msg", [
    (lambda s: s.update(template="nope"), "template"),
    (lambda s: s["scenes"].pop(), "6 scenes"),
    (lambda s: s["scenes"][2].update(lines=[]), "scene 3"),
    (lambda s: s["scenes"][2].update(lines=["  "]), "scene 3"),
    (lambda s: s.update(name="Bad Name"), "name"),
    (lambda s: s.pop("voice"), "voice"),
    (lambda s: s["music"].update(src="../secret.mp3"), "path"),
])
def test_bad_scripts_are_refused_with_a_clear_reason(change, msg):
    s = copy.deepcopy(SCRIPT)
    change(s)
    with pytest.raises(ValueError, match=msg):
        tr.validate_script(s)


def test_run_writes_plan_and_spec_and_reuses_voice(tmp_path, monkeypatch):
    calls = []

    def fake_build(vscript, name, out_dir=None, force=False):
        calls.append(name)
        meta = fake_voice(vscript, name)
        (tmp_path / f"{name}.voice.json").write_text(json.dumps(meta))
        return {"built": True}
    monkeypatch.setattr(voice_step, "build", fake_build)
    monkeypatch.setattr(voice_step, "OUT_DIR", tmp_path)
    p = tmp_path / "trap-demo.json"
    p.write_text(json.dumps(SCRIPT))
    res = tr.run(p, out_dir=tmp_path / "trigger")
    plan = json.loads((tmp_path / "trigger" / "trap-demo-plan.json").read_text())
    spec = json.loads((tmp_path / "trigger" / "trap-demo-spec.json").read_text())
    assert calls == ["trap-demo"] and res["seconds"] == spec["seconds"] and validate("scene", plan) == []


def test_dry_run_writes_plan_without_any_voice(tmp_path, monkeypatch):
    monkeypatch.setattr(voice_step, "build", lambda *a, **k: pytest.fail("dry run must not make a voice"))
    p = tmp_path / "trap-demo.json"
    p.write_text(json.dumps(SCRIPT))
    res = tr.run(p, out_dir=tmp_path / "trigger", dry_run=True)
    plan = json.loads((tmp_path / "trigger" / "trap-demo-plan.json").read_text())
    assert res["dry_run"] and validate("scene", plan) == [] and len(plan["scenes"][0]["props"]["sc"]) == 7


@pytest.mark.parametrize("name", ["sugartrap-tara", "bloodtrap-tara"])
def test_existing_trap_reels_are_untouched_and_still_valid(name):
    plan = json.loads((ROOT / "trigger" / "sample" / f"{name}-plan.json").read_text())
    assert validate("scene", plan) == []
    tpl = tr.templates()[plan["scenes"][0]["template"]]
    assert len(plan["scenes"][0]["props"]["sc"]) == tpl["scenes"] + 1      # registry matches the hand-made reels
    assert any(a["src"] == f"assets/library/voice/{name}.mp3" for a in plan["audio"])


def test_every_template_in_the_registry_exists_in_remotion():
    main = (ROOT / "remotion" / "src" / "Main.tsx").read_text()
    schema = (ROOT / "schemas" / "scene.schema.json").read_text()
    for key, t in tr.templates().items():
        assert f"<{t['component']} " in main and f'"{key}"' in schema


def test_example_script_is_valid_and_builds():
    s = json.loads((ROOT / "config" / "trap-reel-example.json").read_text())
    tr.validate_script(s)
    voice = tr.estimate_voice(tr.voice_script(s), s["name"])
    plan, _ = tr.build(s, voice)
    assert validate("scene", plan) == []
