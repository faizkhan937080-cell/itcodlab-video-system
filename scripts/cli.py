"""Command line for ./run. Each subcommand is small; the logic lives in the other modules."""
import argparse
import json
import sys
from pathlib import Path


def _storage():
    from .storage import Storage
    return Storage()


# Kaggle accounts (GitHub secret names). Each account = its own free GPU hours. 4 = thecrushking (2026-11-10).
KAGGLE_ACCOUNTS = {1: ("KAGGLE_USERNAME", "KAGGLE_KEY"), 2: ("KAGGLE2_USERNAME", "KAGGLE2_KEY"),
                   3: ("KAGGLE3_USERNAME", "KAGGLE3_KEY"), 4: ("KAGGLE_THECRUSHKING_NAME", "KAGGLE_THECRUSHKING_KEY")}

def cmd_doctor(a):
    from .doctor import run
    return run()


def cmd_selftest(a):
    import subprocess
    from .common import ROOT
    return subprocess.call([sys.executable, "-m", "pytest", "-q", str(ROOT / "tests")] + a.extra)


def cmd_analyze_local(a):
    from .pack import run_pipeline
    res = run_pipeline(a.video, a.out, job_id=a.job_id, mode=a.mode, with_transcript=not a.no_transcript)
    print(json.dumps(res["manifest"], indent=2))
    return 0


def cmd_listen_reel(a):
    from . import listenreel
    listenreel.run(a.reel)
    return 0


def cmd_validate(a):
    from .dna import errors_tail, validate
    obj = json.loads(Path(a.file).read_text(encoding="utf-8"))
    errs = validate(a.schema, obj)
    print("VALID" if not errs else "INVALID\n" + errors_tail(errs))
    return 0 if not errs else 1


def cmd_dna_check(a):
    from .dna_check import check
    obj = json.loads(Path(a.file).read_text(encoding="utf-8"))
    summary = json.loads(Path(a.summary).read_text(encoding="utf-8")) if a.summary else None
    probs = check(a.type, obj, summary)
    print("PASS" + ("" if summary else " (schema+honesty only; give --summary to cross-check numbers)")
          if not probs else "FAIL\n" + "\n".join(probs[:20]))
    return 0 if not probs else 1


def cmd_dna_draft(a):
    from .dna_draft import DRAFTERS
    sm = json.loads(Path(a.summary).read_text(encoding="utf-8"))
    d = DRAFTERS[a.type](sm, a.job, a.link or "", a.creator or "")
    Path(a.out).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"measured part of {a.type} DNA written to {a.out}. Claude adds the judged sections, then ./run dna-check.")
    return 0


def cmd_clone_report(a):
    from .dna_check import clone_report
    tgt = json.loads(Path(a.target).read_text(encoding="utf-8"))
    out = json.loads(Path(a.summary).read_text(encoding="utf-8"))
    r = clone_report(a.type, tgt, out)
    print("CLONE OK" if r["pass"] else "CLONE DIFFERS\n" + "\n".join(r["differences"][:20]))
    return 0 if r["pass"] else 1


def cmd_evaluate(a):
    """After EVERY generation: compare output with the reference DNA, print the next step (rulebooks/21-evaluator.md)."""
    from . import evaluator as ev
    rd = lambda f: json.loads(Path(f).read_text(encoding="utf-8")) if f else None  # noqa: E731
    state = ev.load_state(a.state)
    r = ev.evaluate(a.type, rd(a.target), rd(a.summary) or {}, rd(a.qa) or [], rd(a.needs) or [], state)
    ev.save_state(a.state, r["state"])
    r.pop("state")
    print(json.dumps(r, indent=1, ensure_ascii=False))
    return 0 if r["verdict"] == "PASS" else 1


def cmd_approve_engine(a):
    """Only after Faiz's Y in chat: allow MiniMax H3 for this job's evaluator state."""
    from . import evaluator as ev
    st = ev.approve_minimax(ev.load_state(a.state))
    ev.save_state(a.state, st)
    print("minimax approved for", a.state)
    return 0


def cmd_corpus(a):
    from .dna import errors_tail, validate
    from .dna_corpus import aggregate
    dnas = [json.loads(Path(f).read_text(encoding="utf-8")) for f in a.files]
    out = aggregate(a.type, a.creator, dnas)
    errs = validate("corpus", out)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"corpus of {out['n_videos']} video(s): {len(out['signature'])} signature, "
          f"{len(out['situational'])} situational, provisional={out['provisional']}"
          + ("" if not errs else "\nINVALID\n" + errors_tail(errs)))
    return 0 if not errs else 1


def cmd_plan_stamp(a):
    """Prints rulebooks/23-protocol.md, then stamps the plan with its digest. A plan without the stamp is refused by the worker."""
    from . import protocol
    print(protocol.protocol_text())
    print("-" * 60)
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    out = protocol.stamp(plan, a.kind, a.reference, a.reason or "", a.sample_job, a.grade_off_reason, a.sample_skip,
                         a.director, a.beats_file)
    errs = []
    if a.kind == "sample" and protocol.plan_total_s(out) > 8.01:
        errs.append(f"a sample is at most 8 s; this plan is {protocol.plan_total_s(out):.1f} s")
    if a.kind == "full" and not a.sample_job and len(a.sample_skip or "") < 12:
        errs.append("a full plan needs --sample-job <approved sample job id> (or --sample-skip with Faiz's own words)")
    if a.reference == "none" and len(a.reason or "") < 8:
        errs.append("--reference none needs --reason (why there is no reference)")
    Path(a.out or a.plan).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"stamped {a.out or a.plan} (digest {protocol.digest()}, kind {a.kind})")
    for e in errs:
        print("PROBLEM:", e)
    return 1 if errs else 0


def cmd_look_ok(a):
    """After LOOKING at the frame collage (fetched with review-fetch): writes the marker the worker waits for."""
    import hashlib
    from . import protocol
    f = Path(a.collage)
    if not f.is_file() or f.stat().st_size < 5000:
        print("collage file not found: run `./run review-fetch <job> --out <dir>` first, LOOK at collage_frames.jpg, then pass it with --collage")
        return 1
    if len(a.saw.split()) < 6:
        print("--saw must say in a sentence what you saw (is the person solid, background gone, text readable, nothing empty or overlapping)")
        return 1
    sha = hashlib.sha256(f.read_bytes()).hexdigest()[:12]
    rev = a.plan_ver * 10 + (1 if a.stage == "preview" else 2)
    name, body = protocol.look_marker(a.job, rev, sha, a.saw)
    body["rev"] = rev
    name = f"{a.job}__gate{protocol.LOOK_GATE}__r{rev}.json"
    out = Path(a.out or ".") / name
    out.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    print(f"upload {out} to Drive jobs/approvals/ ; then ./run wake")
    return 0


def cmd_render_local(a):
    from .render import render_plan
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    res = render_plan(plan, a.quality, a.out)
    if res.get("ok"):
        # Loophole fix (2026-11-07): the mix came out at -20.7 LUFS because render-local skipped the loudness step
        # that jobs.py runs. Every final render gets the same -14 LUFS pass here.
        import tempfile
        from . import finish as finish_mod
        with tempfile.TemporaryDirectory(prefix="itcod-norm-") as wd:
            res["loudness"] = finish_mod.normalize_loudness(a.out, -14.0, Path(wd))
    print(json.dumps(res, indent=2, default=str))
    return 0 if res.get("ok") else 1


def cmd_clipcut(a):
    from . import clipcut, review
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    out = Path("work") / f"clipcut-{spec['name']}"
    res = clipcut.subs(spec, out)
    print(json.dumps(review.publish(out, f"clipcut-{spec['name']}"), ensure_ascii=False))
    print(f"videos read: {sum(1 for r in res if 'lines' in r)}/{len(res)}; errors: {[r.get('error','')[:80] for r in res if 'error' in r]}")
    return 0


def cmd_sample_render(a):
    """Runner: render the first seconds of a plan + frames sheet to branch review (nothing saved to Drive)."""
    from . import sample_render
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    spec["plan_file"] = str(Path(a.spec).parent / spec["plan"])
    res = sample_render.run(spec, _storage())
    print(json.dumps(res, indent=2, default=str))
    return 0 if res.get("ok") else 1


def _spec_of(path):
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    spec["plan_file"] = str(Path(path).parent / spec["plan"])
    return spec


def cmd_sample_shard(a):
    """Runner (parallel render): one piece of the video, or the sound (--part audio)."""
    from . import sample_render
    res = sample_render.shard(_spec_of(a.spec), _storage(), a.part, a.parts, a.out)
    print(json.dumps(res, default=str))
    return 0 if res.get("ok") else 1


def cmd_sample_join(a):
    """Runner (parallel render): glue the pieces + sound, then the usual finish (frames sheet / final delivery)."""
    from . import sample_render
    res = sample_render.join(_spec_of(a.spec), _storage(), a.parts_dir)
    print(json.dumps(res, indent=2, default=str))
    return 0 if res.get("ok") else 1


def cmd_ci(a):
    """One line about a workflow run; waits inside the script (zero tokens while waiting)."""
    from . import ci_brief
    print(ci_brief.brief(a.workflow, a.repo, wait_min=a.wait))
    return 0


def cmd_catalog(a):
    """Director's menu: where each motion graphic / sound / voice comes from."""
    from . import catalog
    print(catalog.show(a.word))
    return 0


def cmd_tools(a):
    """Everything we already own, before choosing how to build (inventory)."""
    from . import inventory
    print(inventory.render())
    return 0


def cmd_motion_check(a):
    """Motion-graphics QA gate (contact/penetration, frame, fill, movement, captions). --stamp = spec verified vs TSX."""
    from . import motion_check
    if a.stamp:
        motion_check.stamp()
        print("spec stamped with the current PotterObjects.tsx hashes")
        return 0
    ok, m = motion_check.render(motion_check.check_plan(json.loads(Path(a.plan).read_text(encoding="utf-8"))))
    print(m)
    return 0 if ok else 1


def cmd_gate(a):
    """Repeat-proofing checks. gate-check <kind> ... | looked | waiting | approved"""
    from . import guards as g
    k = a.kind
    if k == "voice":
        ok, m = g.voice_pace(Path(a.file).read_text(encoding="utf-8"), a.seconds)
    elif k == "prompts":
        ok, m = g.prompts_fit(json.loads(Path(a.file).read_text(encoding="utf-8"))["prompts"])
    elif k == "motion":
        ok, m = g.motion_honest(json.loads(Path(a.file).read_text(encoding="utf-8")), a.faiz_ok)
    elif k == "looked":
        ok, m = (g.record_look(a.file, a.score, a.note) and True, f"recorded look for {a.file}: {a.score}/10") if a.score is not None else g.looked(a.file)
    elif k in ("motion-geom", "motion-check"):
        from . import motion_check
        ok, m = motion_check.render(motion_check.check_plan(json.loads(Path(a.file).read_text(encoding="utf-8"))))
    elif k == "shots":
        from . import shotbook
        d = json.loads(Path(a.file).read_text(encoding="utf-8"))
        ok, bad = shotbook.validate(d["shots"], d.get("target_s"), d.get("cuts_per_min"))
        m = "shot book ok" if ok else "; ".join(bad)
    elif k == "script":
        from . import script_gate
        d = json.loads(Path(a.file).read_text(encoding="utf-8"))
        ok, bad = script_gate.check(d["text"], a.seconds, d["ref"], d.get("facts"))
        m = "script gate ok" if ok else "; ".join(bad)
    elif k == "cost":
        from . import costs
        try:
            stg = _storage()
        except Exception:  # noqa: BLE001
            stg = None
        costs.record_claude_session(stg, "gate", "")   # count Claude tokens now: a job is not finished without them
        ok = costs.job_has_row(a.file, stg)
        cok, cmsg = costs.claude_status(stg)
        if ok and not cok:
            ok, m = False, cmsg
            print(("BLOCKED ") + m)
            return 3
        m = f"cost row exists for {a.file}; {cmsg}" if ok else f"NO cost row for {a.file}: job is not finished until its time + tokens are measured (./run cost backfill, or fix the job's costs.track)"
    elif k == "waiting":
        g.pending_add(a.file, a.note or a.file); ok, m = True, f"waiting: {a.file}"
    elif k == "approved":
        g.approved_add(a.file, a.note or a.file); ok, m = True, f"approved (never ask again): {a.file}"
    else:
        ok, m = False, "unknown kind"
    print(("OK " if ok else "BLOCKED ") + m)
    return 0 if ok else 3


def cmd_learn_yt(a):
    """Worker only: description, chapters and spoken words of YouTube videos Faiz gives for learning."""
    from . import yt_learn
    urls = [ln.strip() for ln in Path(a.file).read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    res = yt_learn.run(urls, _storage(), via=a.via)
    return 0 if all("error" not in r for r in res) else 1


def cmd_bench_render(a):
    """Speed test of Remotion concurrency on a real plan from Drive, with an identical-frames proof."""
    from . import bench_render
    st = _storage()
    plan = st.read_json(a.plan)
    fr = tuple(int(x) for x in a.frames.split("-"))
    cs = tuple(int(x) for x in a.concurrencies.split(","))
    if a.chunks:
        rep = bench_render.chunks(plan, st)
        return 0 if rep.get("pass") else 1
    rep = bench_render.run(plan, st, frames=fr, concurrencies=cs, quality=a.quality)
    return 0 if rep.get("best") else 1


def cmd_check(a):
    from .habits import survey
    rows = survey()
    for r in rows:
        print("CHECK " + r)
    if not rows and not a.quiet:
        print("check: OK")
    return 0


def cmd_test(a):
    from .habits import run_tests
    return run_tests(a.files)


def cmd_learn(a):
    from . import tripwire
    tripwire.add_lesson(a.text, a.rule_id, a.enforcer)
    try:
        tripwire.clear_halt(_storage(), reason="learning_needed")
    except Exception:  # noqa: BLE001
        pass
    print("lesson saved" + (f" + rule {a.rule_id} registered ({a.enforcer})" if a.rule_id else ""))
    return 0


def cmd_halt(a):
    from . import tripwire
    h = tripwire.current_halt()
    if a.what == "status" or not h:
        print(json.dumps(h) if h else "no halt")
        return 0
    if h["reason"] == "learning_needed":
        print("learning_needed clears only through `./run learn ...`")
        return 1
    from . import costs
    if not (costs.LOCAL.exists() and any(costs.LOCAL.glob("*.json"))) and not costs.load_rows(_storage()):
        print("tracking still has no cost row: repair it first")
        return 1
    tripwire.clear_halt(_storage())
    print("halt cleared")
    return 0


def cmd_rules(a):
    from . import tripwire
    for r in tripwire.load_rules():
        print(f"{r['id']} | {r.get('enforcer')} | {r['rule'][:90]}")
    for p in tripwire.verify_registry():
        print("GAP " + p)
    return 0


def cmd_scope(a):
    from . import tripwire
    if a.what == "set":
        tripwire.set_scope(a.paths, a.hours)
        print(f"scope set for {a.hours} h: {', '.join(a.paths)}")
    else:
        tripwire.clear_scope()
        print("scope cleared")
    return 0


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_director(a):
    from . import director
    card = director.brief_card(a.topic, a.ref, a.keep.split(",") if a.keep else None, length_s=a.length, language=a.language)
    prof = _read(a.profile) if a.profile else None
    print(director.dumps({"card": card, **director.plan_brief(card, prof)}))
    return 0


def cmd_profile(a):
    from . import director
    g = lambda p: _read(p) if p else None  # noqa: E731
    prof = director.build_profile(a.ref, g(a.style), g(a.script), g(a.voice), g(a.motion30), g(a.sound))
    if a.out:
        Path(a.out).write_text(director.dumps(prof), encoding="utf-8")
    else:
        director.save_profile(_storage(), prof)
    print(f"profile {a.ref}: parts {sorted(prof['parts'])} not measured {prof['missing']}")
    return 0


def cmd_beats(a):
    from . import anchors, beats
    doc = _read(a.beats)
    if a.what == "approve":
        beats.approve(doc)
        Path(a.beats).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"approved sha {doc['approved']['sha']} (any later change cancels it)")
        return 0
    words = anchors.words_from_transcript(_read(a.transcript))
    if a.what == "table":
        print(beats.table(doc, words))
        return 0
    errs = beats.validate(doc, words)
    for e in errs:
        print("PROBLEM:", e)
    print("beats: OK" if not errs else f"{len(errs)} problem(s)")
    return 1 if errs else 0


def cmd_gates(a):
    from . import gates
    plan = _read(a.plan)
    found = gates.plan_gates(plan) + (_read(a.qa).get("findings", []) if a.qa else [])
    v = gates.verdict(found)
    print(json.dumps(v, ensure_ascii=False))
    return 0 if v["verdict"] == "DELIVER" else 1


def cmd_notes(a):
    from . import notes, tripwire
    if a.what == "add":
        notes.add(a.job, a.text, a.t)
        print("note saved")
        return 0
    groups = notes.digest(min_repeat=a.min_repeat)
    for i, g in enumerate(groups):
        print(f"{i}: x{g['count']} jobs {g['jobs']} | {g['examples'][0]}")
    if a.what == "promote" and groups:
        g = groups[a.index]
        tripwire.add_lesson(notes.lesson_line(g), rule_id=f"note_{g['key'].split()[0]}", enforcer="none:")
        print(f"promoted group {a.index} to a lesson + rule (shows as GAP until an enforcer exists)")
    return 0


def cmd_blender(a):
    """Free photoreal 3D plate (Blender Cycles, procedural). Measured: seconds per frame go to render_report.json."""
    from . import blender3d
    from .common import stage
    only = [int(x) for x in a.frames.split(",")] if a.frames else None
    with stage("blender_render"):
        rep = blender3d.render_sample(a.out, a.seconds, a.w, a.h, 30, a.samples, only, a.seed)
    print(f"blender: {rep['frames']}/{rep['of']} frames {rep['w']}x{rep['h']} at {rep['samples']} samples, "
          f"{rep['sec_per_frame']} s/frame, total {rep['total_s']} s -> {a.out}")
    return 0


def cmd_ref_measure(a):
    from . import ref_measure
    out = ref_measure.measure(a.video, 30.0, a.max_s)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    c = out["camera"]
    print(f"measured {out['duration_s']} s at 30 fps: cuts {len(out['hard_cuts'])}, camera moving {c['moving_pct']} % (slow {c['slow_pct']} %), dark floor {out['dark_floor_p1']}")
    return 0


def cmd_guard_install(a):
    from .habits import install_global_hook
    ch = install_global_hook()
    print("guard hooks installed globally: " + (", ".join(ch) if ch else "already present"))
    return 0


def cmd_voice(a):
    from . import voice_providers as vp
    try:
        if a.what == "list":
            for k, v in vp.registry().items():
                ok = (v.get("consent") or {}).get("verified") if v.get("kind") == "clone" else "stock"
                print(f"{k}: {v['provider']} {v.get('kind')} {v.get('person')} consent={ok}")
        elif a.what == "register":
            vp.register(a.id, a.provider, a.person, a.kind, a.voice, a.remote_id, a.ref_audio, a.consent_doc, expires=a.expires)
            print(f"registered {a.id} (clone stays locked until: ./run voice verify {a.id})")
        elif a.what == "verify":
            vp.verify(a.id)
            print(f"{a.id}: consent verified")
    except vp.ConsentError as e:
        print("CONSENT: " + str(e))
        return 1
    return 0


def cmd_voice_run(a):
    """Worker side of a voice job: synth a script file (secrets from env), upload wav + timings to Drive output/voice/<name>/."""
    import tempfile
    from . import costs, tts
    from .common import stage, to_native
    script = json.loads(Path(a.script).read_text(encoding="utf-8"))
    name = a.name or Path(a.script).stem
    _stg = None if a.no_upload else _storage()
    with costs.track(_stg, name, "voice", media={}, extra={"segments": len(script.get("segments", []))}) as _trk, tempfile.TemporaryDirectory(prefix="itcod-voice-") as wd:
        wav, js = Path(wd) / f"{name}.wav", Path(wd) / f"{name}.json"
        with stage("tts"):
            res = tts.synth(script, wav, js)
        costs.add("tts", calls=len(script["segments"]), audio_s=res["duration_s"], words=res["words"], chars=res.get("chars", 0), engine=res["engine"])
        _trk.media.update(duration_s=res["duration_s"])
        if a.no_upload:   # test runs: nothing goes to Drive (rule: tests never save)
            print(json.dumps(to_native({k: v for k, v in res.items() if k != "segments"}), ensure_ascii=False))
            print("test run: not uploaded")
            if script.get("test"):   # test voice: small mp3 -> review branch so Claude/Faiz can listen (never Drive)
                import subprocess
                from . import review
                pk = Path(wd) / "pack"
                pk.mkdir()
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-ac", "1", "-b:a", "96k", str(pk / "voice.mp3")], check=True)
                (pk / "voice.json").write_text(js.read_text(encoding="utf-8"), encoding="utf-8")
                print("REVIEW", json.dumps(review.publish(pk, f"{name}")))
            return 0
        stg = _storage()
        rel = f"output/voice/{name}"
        stg.ensure_dir(rel)
        stg.put_file(wav, f"{rel}/{name}.wav")
        stg.put_file(js, f"{rel}/{name}.json")
    print(json.dumps(to_native({k: v for k, v in res.items() if k != "segments"}), ensure_ascii=False))
    print(f"uploaded to Drive {rel}")
    print("SEGTIMES " + json.dumps([[s["id"], s["start_s"], s["end_s"]] for s in res.get("segments", [])]))   # so Claude reads times from the Actions log
    return 0


def _parallax_run(raw, name, a):
    """raw: {"mode": "parallax", "stills": "output/stills/<name>", "scenes": [{"id", "image", "seconds", "move"}], "w", "h", "test"?}
    Each scene -> <id>.mp4 (H.264, CRF 16) in Drive output/footage/<name>/. Collage of first/mid/last frames -> review branch."""
    import subprocess
    import sys
    import tempfile
    from . import costs, parallax3d, review
    from .blender3d import contact_sheet
    from .common import stage
    try:
        import bpy  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "bpy==4.5.3"], check=True)
    stg = _storage()
    w, h, fps = int(raw.get("w", 1080)), int(raw.get("h", 1920)), int(raw.get("fps", 30))
    rel = f"output/footage/{name}"
    for mq in raw.get("music", []):   # background bed from Openverse (cc0 > pdm > by), added to assets/library by name
        import os
        from . import library
        e = library.fetch_from_openverse(stg, mq["query"], "music", mq["name"], mq.get("tags", []), token=os.environ.get("OPENVERSE_TOKEN"))
        print("MUSIC", json.dumps({"query": mq["query"], "got": (e or {}).get("id"), "path": (e or {}).get("path"), "licence": (e or {}).get("licence")}))
    done = []
    with tempfile.TemporaryDirectory(prefix="itcod-px-") as wd:
        wd = Path(wd)
        sheet = wd / "sheet"
        sheet.mkdir()
        for sc in raw["scenes"]:
            if raw.get("only") and sc["id"] not in raw["only"]:
                continue   # redo just these clips (the others are already in Drive)
            img, dep = wd / f"{sc['image']}.png", wd / f"{sc['image']}_d.png"
            if not img.exists():
                stg.fetch(f"{raw['stills']}/img_{sc['image']}.png", img)
                stg.fetch(f"{raw['stills']}/depth_{sc['image']}.png", dep)
            fr = wd / f"fr_{sc['id']}"
            with stage("parallax_render"):
                rep = parallax3d.render_clip(img, dep, fr, float(sc["seconds"]), sc.get("move", "push"), w, h, fps,
                                             float(sc.get("relief", 0.22)))
            out = wd / f"{sc['id']}.mp4"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", str(fr / "f_%04d.png"), "-c:v", "libx264",
                            "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-colorspace", "bt709", str(out)], check=True)
            fs = sorted(fr.glob("f_*.png"))
            for k, f in enumerate((fs[0], fs[len(fs) // 2], fs[-1])):
                f.rename(sheet / f"f_{sc['id']}_{k}.png")
            costs.add("parallax", calls=1, frames=rep["frames"], sec_per_frame=rep["sec_per_frame"])
            print("CLIP", json.dumps({"id": sc["id"], **rep}))
            if not raw.get("test") and not a.no_upload:
                stg.ensure_dir(rel)
                stg.put_file(out, f"{rel}/{sc['id']}{raw.get('tag', '')}.mp4")
            done.append(sc["id"])
        contact_sheet(sheet, max_tiles=min(10, len(list(sheet.glob("*.png")))))
        (sheet / "collage.jpg").rename(sheet / "collage_parallax.jpg")
        print("REVIEW", json.dumps(review.publish(sheet, f"parallax-{name}")))
    print(f"parallax: {len(done)} clips -> Drive {rel}")
    return 0


def _stills_api_run(raw, name, a):
    """Stills (free image API) + CPU depth maps -> Drive output/stills/<name>/, collage -> review branch.
    "after_parallax": "<spec path>" chains the 3D clips right after, in the same job."""
    import tempfile
    from . import review, stills_api
    from .blender3d import contact_sheet
    from .common import stage
    stg = _storage()
    with tempfile.TemporaryDirectory(prefix="itcod-stills-") as wd:
        wd = Path(wd)
        rel = f"output/stills/{name}"

        def _fetch(nm, dest):   # resume: a finished picture in Drive is never made twice
            try:
                stg.fetch(f"{rel}/{nm}", dest)
                return dest.exists() and dest.stat().st_size > 0
            except Exception:  # noqa: BLE001
                return False

        def _put(path):   # each file goes to Drive the moment it exists
            if not a.no_upload:
                stg.ensure_dir(rel)
                stg.put_file(path, f"{rel}/{path.name}")
        with stage("stills_api"):
            rep = stills_api.make(raw, wd / "st", fetch=_fetch, put=_put)
        print("ENGINES", json.dumps(rep))
        sheet = wd / "sheet"
        sheet.mkdir()
        for f in sorted((wd / "st").glob("img_*.png")):
            (sheet / f"f_{f.stem[4:]}.png").write_bytes(f.read_bytes())
        contact_sheet(sheet, max_tiles=min(10, len(list(sheet.glob("f_*.png")))))
        (sheet / "collage.jpg").rename(sheet / "collage_images.jpg")
        print("REVIEW", json.dumps(review.publish(sheet, f"stills-{name}")))
    if raw.get("after_parallax"):
        px = json.loads(Path(raw["after_parallax"]).read_text(encoding="utf-8"))
        return _parallax_run(px, Path(raw["after_parallax"]).stem, a)
    return 0


def cmd_cf_images(a):
    """Free keyframes from Cloudflare Workers AI (runner only). Spec = trigger/videogen/*.json. Test: collage -> review, not Drive."""
    import tempfile
    from . import cfimage, costs, review
    from .blender3d import contact_sheet
    raw = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    name = Path(a.spec).stem
    with tempfile.TemporaryDirectory(prefix="itcod-cf-") as wd:
        wd = Path(wd)
        rep = cfimage.make(raw, wd)
        print("ENGINES", json.dumps(rep))
        costs.add("cloudflare_workers_ai", calls=len(rep), images=len(rep), ok=True, paid=False)
        sheet = wd / "sheet"
        sheet.mkdir()
        for f in sorted(wd.glob("key_*.png")):
            (sheet / f"f_{f.stem[4:]}.png").write_bytes(f.read_bytes())
        contact_sheet(sheet, max_tiles=10)
        (sheet / "collage.jpg").rename(wd / "collage_frames.jpg")
        print("REVIEW", json.dumps(review.publish(wd, f"sample-{name}")))
    return 0


def cmd_health(a):
    """Checker: which free services are alive today (run on the runner: ./run health)."""
    from . import health
    return health.main()


def cmd_videogen_run(a):
    """Worker side of a footage job: gate the engine, run it on a Kaggle GPU, upload the clip to Drive output/footage/<name>/."""
    import tempfile
    from . import costs, evaluator as ev, videogen
    from .common import ROOT, stage, to_native
    raw = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    name = a.name or Path(a.spec).stem
    acct = int(raw.get("account", 1))
    if acct in KAGGLE_ACCOUNTS and acct != 1:   # extra Kaggle accounts: each has its own free GPU hours
        import os
        un, kn = KAGGLE_ACCOUNTS[acct]
        u, k = os.environ.get(un), os.environ.get(kn)
        if not (u and k):
            print(f"BLOCKED: spec says account {acct} but secrets {un} / {kn} are missing")
            return 2
        os.environ["KAGGLE_USERNAME"], os.environ["KAGGLE_KEY"] = u, k
    try:
        st_path = a.state or raw.get("approved_state")   # file made by `./run approve-engine` after Faiz's Y
        videogen.gate(raw, ev.load_state(st_path) if st_path else None)
    except videogen.EngineBlocked as e:
        print("BLOCKED:", e)
        return 2
    image = (ROOT / raw["image"]) if raw.get("image") else None
    if raw.get("image_drive"):   # start picture from Drive (e.g. input/test-face-1.png), cropped, fitted to the clip size
        import subprocess
        from .common import workdir
        iw = workdir() / f"img_{name}"
        iw.mkdir(parents=True, exist_ok=True)
        _storage().fetch(raw["image_drive"], iw / "raw.png")
        w, h = int(raw.get("width", 768)), int(raw.get("height", 512))
        vf = (f"crop={raw['image_crop']}," if raw.get("image_crop") else "") + f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(iw / "raw.png"), "-vf", vf, str(iw / "start.png")], check=True)
        image = iw / "start.png"
    if raw.get("reel_url"):   # test from Faiz's reel: first frame -> model, collage -> review branch (Claude looks), no Drive
        from . import review
        from .common import workdir
        rw = workdir() / f"reel_{name}"
        fr = videogen.reel_frames(raw["reel_url"], rw, float(raw.get("frame_s", 0.3)))
        print("REEL", json.dumps({k: fr[k] for k in ("duration_s", "width", "height")}))
        print("REVIEW", json.dumps(review.publish(fr["pack"], f"test-{name}")))
        if raw.get("peek"):
            return 0
        image = Path(fr["first"])
    if getattr(a, "smoke", False) or raw.get("mode") in ("image", "parallax") and raw.get("engine", "api") == "api" and not getattr(a, "no_smoke", False):
        from . import smoke   # Tester: tiny end-to-end check first; a failure stops the long run now
        ok, why = smoke.run(raw, _storage())
        print("SMOKE", "OK" if ok else "FAILED", why)
        if not ok:
            return 3
        if getattr(a, "smoke", False):
            return 0
    if raw.get("mode") == "image" and raw.get("engine") == "api":   # stills on this runner via free image APIs, no Kaggle GPU
        return _stills_api_run(raw, name, a)
    if raw.get("mode") == "parallax":   # 3D camera moves on stills, on this runner (Blender CPU), no Kaggle
        return _parallax_run(raw, name, a)
    spec = videogen.build_spec(raw, image)
    if spec.get("mode") == "faceswap":   # test: reel video + a face from Drive (input/faces/...), result only to the review branch
        import subprocess
        rw = Path(fr["src"]).parent
        face = rw / "face_raw.png"
        _storage().fetch(raw["face"], face)
        crop = raw.get("face_crop")   # e.g. "iw/3:ih:0:0" = left third (front view of a 3-panel sheet)
        if crop:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(face), "-vf", f"crop={crop}", str(rw / "face.png")], check=True)
        else:
            face.rename(rw / "face.png")
        spec["_video"], spec["_face"] = fr["src"], str(rw / "face.png")
        # resumable: finished pieces live in work/faceswap-cache/<name>-<settings> (kept by the workflow's cache step)
        import hashlib
        from .faceswap_kaggle import run_chunks
        sig = hashlib.sha1(json.dumps([raw.get("reel_url"), raw.get("face"), raw.get("quality"), raw.get("chunk_s", 9)],
                                      sort_keys=True).encode()).hexdigest()[:10]
        with tempfile.TemporaryDirectory(prefix="itcod-footage-") as wd:
            with stage("videogen"):
                r = run_chunks(spec, fr["src"], spec.pop("_face"), ROOT / "work" / "faceswap-cache" / f"{name}-{sig}",
                               Path(wd) / "video.mp4", lambda s, d: videogen.run(s, None, d),
                               chunk_s=float(raw.get("chunk_s", 9)), log=print)
            spec.pop("_video", None)
            costs.add("videogen", calls=1, engine="faceswap", probe=False, ok=bool(r.get("ok")))
            print("RESULT", json.dumps(to_native({k: v for k, v in r.items() if k != "last_piece"}), ensure_ascii=False)[:3000])
            if r.get("ok"):
                from . import review
                print("REVIEW", json.dumps(review.publish(wd, f"faceswap-{name}")))
        return 0 if r.get("ok") else 1
    with tempfile.TemporaryDirectory(prefix="itcod-footage-") as wd:
        with stage("videogen"):
            res = videogen.run_modal(spec, image, wd) if spec["engine"] in ("ltx", "minimax") and spec.get("mode") not in ("gguf", "h3") else videogen.run(spec, image, wd)
        costs.add("videogen", calls=1, engine=spec["engine"], probe=spec["probe"], gen_s=res.get("gen_s", 0), load_s=res.get("load_s", 0), ok=bool(res.get("ok")))
        if res.get("steps"):   # gguf probe: one short line per step so nothing gets cut off
            for k, v in res["steps"].items():
                body = v if not isinstance(v, dict) else {a: b for a, b in v.items() if a != "info" or k not in ("survey", "repo_sizes")}
                print("STEP", k, json.dumps(to_native(body), ensure_ascii=False)[:4000])
            print("RESULT", json.dumps(to_native({k: v for k, v in res.items() if k != "steps"}), ensure_ascii=False)[:400])
        else:
            print(json.dumps(to_native(res), ensure_ascii=False)[:7000])
        if spec.get("mode") == "image":   # stills: collage -> review branch (Claude looks); originals -> Drive output/stills/<name>/
            from . import imagegen_kaggle, review
            imgs = sorted(Path(wd).glob("img_*.png"))
            if imgs:
                imagegen_kaggle.collage(wd)
                print("REVIEW", json.dumps(review.publish(wd, f"stills-{name}")))
                if not a.no_upload and not raw.get("test"):   # "test": true = only the review branch, never Drive
                    stg = _storage()
                    rel = f"output/stills/{name}"
                    stg.ensure_dir(rel)
                    for im in imgs + sorted(Path(wd).glob("depth_*.png")):
                        stg.put_file(im, f"{rel}/{im.name}")
                    print(f"uploaded {len(imgs)} stills to Drive {rel}")
            return 0 if res.get("ok") else 1
        vid = Path(wd) / "video.mp4"
        if raw.get("test") and res.get("ok") and vid.exists():   # test clip: Faiz sees it via the review branch, never Drive
            from . import review
            print("REVIEW", json.dumps(review.publish(wd, f"clip-{name}")))
        if res.get("ok") and vid.exists() and not a.no_upload and not spec["probe"] and not raw.get("test"):   # "test": true = never saved to Drive
            stg = _storage()
            rel = f"output/footage/{name}"
            stg.ensure_dir(rel)
            stg.put_file(vid, f"{rel}/{name}.mp4")
            print(f"uploaded to Drive {rel}")
    return 0 if res.get("ok") else 1


def cmd_kaggle_check(a):
    """Prove each Kaggle account logs in (no secret printed). Accounts: 1 = KAGGLE_*, 2 = KAGGLE2_*, 3 = KAGGLE3_*."""
    import os
    from . import kaggle_gpu as kg
    bad = 0
    for n, (u, k) in KAGGLE_ACCOUNTS.items():
        saved = {x: os.environ.get(x) for x in ("KAGGLE_USERNAME", "KAGGLE_KEY")}
        if not os.environ.get(u) or not os.environ.get(k):
            print(f"account {n}: secrets missing")
            bad += 1
            continue
        os.environ["KAGGLE_USERNAME"], os.environ["KAGGLE_KEY"] = os.environ[u], os.environ[k]
        rc, out, err = kg._cli(["kernels", "list", "--mine", "--page-size", "1"], 120)
        print(f"account {n} ({' '.join(os.environ[u])}): {'LOGIN OK' if rc == 0 else 'LOGIN FAILED ' + (err or out)[-160:]}")
        bad += rc != 0
        for x, v in saved.items():
            if v is None:
                os.environ.pop(x, None)
            else:
                os.environ[x] = v
    return 1 if bad else 0


def cmd_indic_tts_ab(a):
    """Free Hindi A/B on Kaggle GPU (AI4Bharat Indic Parler-TTS). Uploads one wav per voice to Drive output/voice-ab/<name>/."""
    import tempfile
    from . import costs, indic_tts_kaggle as itk
    from .common import stage, to_native
    script = json.loads(Path(a.script).read_text(encoding="utf-8"))
    name = a.name or Path(a.script).stem
    with tempfile.TemporaryDirectory(prefix="itcod-hab-") as wd:
        with stage("indic_tts"):
            res = itk.run(script, wd)
        costs.add("indic_tts", calls=1, engine="indic-parler", ok=bool(res.get("ok")), kaggle_s=res.get("kaggle_wall_s", 0))
        print(json.dumps(to_native(res), ensure_ascii=False)[:1200])
        if res.get("ok") and not a.no_upload:
            stg = _storage()
            rel = f"output/voice-ab/{name}"
            stg.ensure_dir(rel)
            for wv in Path(wd).glob("*.wav"):
                stg.put_file(wv, f"{rel}/{wv.name}")
            print(f"uploaded to Drive {rel}")
    return 0 if res.get("ok") else 1


def cmd_worker(a):
    from .jobs import Worker
    from .sheets import SheetsClient
    sheets = None if a.no_sheet else SheetsClient()
    w = Worker(_storage(), sheets)
    if a.until_idle:
        for jid, status in w.run_until_idle(max_minutes=a.max_minutes, grace_s=a.grace, warm_s=a.warm):
            print(f"{jid}: {status}")
    elif a.loop:
        w.loop(max_minutes=a.max_minutes)
    else:
        for jid, status in w.process_once():
            print(f"{jid}: {status}")
    return 0


def cmd_wake(a):
    """Claude's doorbell: push a tiny file under trigger/ so the GitHub Actions worker starts now."""
    from .common import ROOT, now_iso, run_cmd
    f = ROOT / "trigger" / "wake.txt"
    f.parent.mkdir(exist_ok=True)
    reason = a.reason + (" [turbo]" if getattr(a, "turbo", False) else "")
    f.write_text(f"{now_iso()} {reason}\n", encoding="utf-8")
    run_cmd(["git", "-C", str(ROOT), "add", "trigger/wake.txt"])
    rc, out, err = run_cmd(["git", "-C", str(ROOT), "commit", "-q", "-m", f"wake worker: {reason}"])
    if rc != 0:
        print("nothing to commit: " + (err or out)[-200:])
        return 1
    rc, out, err = run_cmd(["git", "-C", str(ROOT), "push", "-q", "origin", "HEAD:main"], timeout=120)
    print("worker woken (GitHub Actions starts in ~10 s)" if rc == 0 else "push failed: " + err[-300:])
    return 0 if rc == 0 else 1


def cmd_vm(a):
    """Claude's power switch for our Google Cloud VMs: pushes trigger/vm.txt, workflow vm-power does start/stop/status (no key, no PC)."""
    import time
    from .common import ROOT, now_iso, run_cmd
    name = a.name or ("" if a.action == "status" else "itcod-gpu")
    f = ROOT / "trigger" / "vm.txt"
    f.parent.mkdir(exist_ok=True)
    f.write_text(f"{now_iso()} {a.action} {name}\n", encoding="utf-8")
    run_cmd(["git", "-C", str(ROOT), "add", "trigger/vm.txt"])
    rc, out, err = run_cmd(["git", "-C", str(ROOT), "commit", "-q", "-m", f"vm {a.action} {name}"])
    if rc != 0:
        print("nothing to commit: " + (err or out)[-200:])
        return 1
    rc, out, err = run_cmd(["git", "-C", str(ROOT), "push", "-q", "origin", "HEAD:main"], timeout=120)
    if rc != 0:
        print("push failed: " + err[-300:])
        return 1
    print(f"sent: {a.action} {name}")
    if not a.wait:
        return 0
    time.sleep(20)
    for _ in range(30):   # gh may be missing: then just stop waiting
        rc, out, err = run_cmd(["gh", "run", "list", "--workflow=vm-power.yml", "--limit", "1", "--json", "status,conclusion,databaseId", "-q",
                                '.[0] | "\\(.status) \\(.conclusion) \\(.databaseId)"'])
        if rc != 0:
            print("cannot read the run (gh): " + err[-150:])
            return 0
        st = out.split()
        if st and st[0] == "completed":
            rc, log, _ = run_cmd(["gh", "run", "view", st[2], "--log"])
            lines = [x.split("\t")[-1][29:] for x in log.splitlines() if "ACTION" in x or "before:" in x or "after:" in x or "NOT FOUND" in x
                     or "itcod-" in x or "ERROR" in x]
            print("\n".join(lines[-12:]) or f"run {st[2]}: {st[1]}")
            return 0 if st[1] == "success" else 1
        time.sleep(10)
    print("still running; check later")
    return 0


def cmd_bulk_jobs(a):
    """Many reels of one creator: one job file per link, measured only. Needs ONE Y from Faiz for the whole batch."""
    from .common import now_iso
    from .dna import errors_tail, validate
    links = [x.strip() for x in Path(a.links_file).read_text(encoding="utf-8").splitlines() if x.strip()]
    st = _storage()
    made = []
    for i, link in enumerate(links, 1):
        job = {"id": f"{a.batch}-{i:03d}", "type": "analyze", "created": now_iso(), "link": link, "mode": a.mode,
               "target": f"creator:{a.creator}", "gate1_approved_by_user": True, "bulk": True, "batch": a.batch,
               "batch_size": len(links)}
        errs = validate("job", job)
        if errs:
            print("INVALID\n" + errors_tail(errs))
            return 1
        st.put_json(f"jobs/inbox/{job['id']}.json", job)
        made.append(job["id"])
    print(f"{len(made)} bulk job(s) queued for creator {a.creator}: {made[0]} .. {made[-1]}")
    return 0


def cmd_status(a):
    st = _storage()
    names = [n for n in st.list_dir("jobs/state") if n.endswith(".json")]
    if a.job:
        names = [f"{a.job}.json"] if f"{a.job}.json" in names else []
    if not names:
        print("no jobs")
        return 0
    for n in names:
        s = st.read_json(f"jobs/state/{n}")
        print(f"{s['id']:30} {s['status']:18} {s.get('note', '')[:110]}")
    return 0


def cmd_new_job(a):
    """Write a job file to Drive jobs/inbox (normally Claude does this from chat)."""
    from .dna import errors_tail, validate
    from .common import now_iso
    from . import reelid
    job = {"id": a.id, "type": a.type, "created": now_iso(), "command_text": a.command_text or ""}
    if a.type == "analyze":
        job.update({"mode": a.mode, "target": a.target, "gate1_approved_by_user": True})
        if a.link:
            code = reelid.shortcode(a.link)
            job["link"] = reelid.canonical(a.link)
            if code:  # one reel = one ID = one folder
                where = reelid.find_reel(_storage(), code)
                if where and not a.rerun:
                    print(f"ALREADY ANALYSED: {where}. Use the existing folder (or --rerun to make a new run).")
                    return 1
                try:
                    job["id"] = reelid.new_job_id(_storage(), code)
                except ValueError as e:
                    print(f"REFUSED: {e}")
                    return 1
                job["reel_id"] = code
        if a.file:
            job["file"] = a.file
    errs = validate("job", job)
    if errs:
        print("INVALID\n" + errors_tail(errs))
        return 1
    print(_storage().put_json(f"jobs/inbox/{job['id']}.json", job))
    return 0


def cmd_approve(a):
    """Write an approval file (normally Claude does this from chat after the user's clear Y/N)."""
    from .common import now_iso
    rel = f"jobs/approvals/{a.job}__gate{a.gate}__r{a.rev}.json"
    print(_storage().put_json(rel, {"job": a.job, "gate": a.gate, "rev": a.rev, "decision": a.decision.upper(),
                                    "feedback": a.feedback or "", "by": "user", "ts": now_iso()}))
    return 0


def cmd_brain_read(a):
    from . import braingate
    ok, text = braingate.read_brain(" ".join(a.words))
    print(text)
    return 0 if ok else 1


def cmd_sync(a):
    from . import chatsync
    if a.action == "read":
        print(chatsync.read(int(a.words[0]) if a.words else 40))
    elif a.action == "nudge":
        print(chatsync.nudge())
    else:
        if len(a.words) < 2:
            print("usage: sync add <chat> <text..>")
            return 1
        ok, msg = chatsync.add(a.words[0], " ".join(a.words[1:]))
        print(msg)
        return 0 if ok else 1
    return 0


def cmd_mem(a):
    from . import mem
    if a.action == "brief":
        print(mem.brief())
    elif a.action == "index":
        print("\n".join(mem.build_index()))
    elif a.action == "find":
        hits = mem.find(a.words)
        print("\n".join(hits) if hits else "no match")
    elif a.action == "add":
        if len(a.words) < 2:
            print("usage: mem add <shard> <text..>")
            return 1
        p = mem.add(a.words[0], " ".join(a.words[1:]), keys=a.keys or "")
        mem.build_index()
        print(f"added to {p.relative_to(mem.ROOT)}")
    return 0


def cmd_sfx(a):
    """Add sound effects to a scene plan: Openverse (commercial licences only) -> number check -> plan.audio."""
    import os
    from . import sfx
    plan_path = Path(a.plan)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    res = sfx.fetch_all(plan, a.assets_dir, token=os.environ.get("OPENVERSE_TOKEN"))
    cues = sfx.plan_cues(plan)
    if not a.dry_run:
        plan["audio"] = [x for x in plan.get("audio", []) if not str(x.get("src", "")).startswith("assets/sfx/")]
        plan["audio"] += sfx.audio_defs(cues, res["files"])
        if getattr(a, "meme_fx", False):
            print(f"meme fx added: {sfx.fx_for_cues(plan, cues)}")
        plan_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
        if res["credits"]:
            (plan_path.parent / "sfx_credits.json").write_text(json.dumps(res["credits"], indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"cues": len(cues), "files": res["files"], "credits": len(res["credits"]), "skipped": res["skipped"]}, indent=2))
    return 0


def cmd_library(a):
    """Asset library: scan (index files Faiz dropped in), add (free item with licence), find, list."""
    from . import library
    st = _storage()
    if a.action == "scan":
        res = library.scan(st)
        print(json.dumps({"new": [r["id"] for r in res]}, indent=2))
    elif a.action == "fetch":
        import os
        e = library.fetch_from_openverse(st, a.word, a.type or "sfx", a.name, [t for t in (a.tags or "").split(",") if t],
                                         token=os.environ.get("OPENVERSE_TOKEN"))
        print(json.dumps(e, indent=2, ensure_ascii=False) if e else "NOTHING USABLE (no cc0/pdm/by match within limits)")
        return 0 if e else 1
    elif a.action == "add":
        print(json.dumps(library.add_entry(st, a.type, a.name, a.licence, a.source, a.file, a.credit,
                                           [t for t in (a.tags or "").split(",") if t], accept_risk=a.accept_risk), indent=2, ensure_ascii=False))
    else:
        items = library.find(st, a.word, a.type) if a.action == "find" else library.load(st)
        print("\n".join(f"{i['id']} | {i['licence']} | {i.get('file') or i.get('source')}" for i in items) or "empty")
    return 0


def cmd_resolve(a):
    """Which named elements of this reel's recipe are in the library, which must be fetched/licensed."""
    from . import clients, resolve
    st = _storage()
    reel, folder = clients.find_reel_json(st, a.reel)
    card = st.read_json(f"{folder}/recipe.json")
    res = resolve.resolve(st, card)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


def cmd_ext_index(a):
    """Index a company's shared Drive folder (no copy). --check only lists the top level to test access."""
    import os
    from . import extdrive
    st = _storage()
    fid = extdrive.folder_id(a.link)
    remote = st.remote or os.environ.get("ITCOD_RCLONE_REMOTE", "gdrive")
    if a.check:
        top = extdrive.list_folder(remote, fid, depth=1)
        print(f"ACCESS OK: {len(top)} top-level entries: " + ", ".join(x["Path"] for x in top[:15]))
        return 0
    idx = extdrive.build_index(extdrive.list_folder(remote, fid), a.company, fid, a.licence_note or "")
    base = extdrive.write_index(st, idx)
    print(f"indexed {idx['count']} files ({idx['by_type']}) -> {base}/INDEX.json; exact duplicates skipped: {len(idx['exact_duplicates'])}")
    return 0


def cmd_snapshot(a):
    from . import snapshot
    p = snapshot.write_local(_storage(), a.out)
    print(f"manifest written: {p} ({p.stat().st_size} bytes)")
    return 0


def cmd_kaggle_compare(a):
    """Same wav on CPU and on the free Kaggle GPU: prints equality + seconds. The GPU path stays OFF until identical=true.
    `--job <id>` (worker): pulls the job's own Drive copy of the reel, extracts the audio and saves the report to Drive costs/compare/."""
    import os
    import tempfile
    import time
    from . import audio, kaggle_gpu
    os.environ.pop("ITCOD_KAGGLE_GPU", None)
    stg, wav, tmp = None, a.wav, None
    if a.job:
        stg = _storage()
        st = stg.read_json(f"jobs/state/{a.job}.json")
        rel = (st.get("paths") or {}).get("source_drive")
        if not rel:
            print(json.dumps({"ok": False, "why": "job has no source_drive"}))
            return 1
        tmp = tempfile.mkdtemp(prefix="itcod-kc-")
        src = stg.fetch(rel, Path(tmp) / ("source" + (Path(rel).suffix or ".mp4")))
        wav = str(audio.extract_wav(src, Path(tmp) / "ears.wav"))
    if not wav:
        print(json.dumps({"ok": False, "why": "give a wav or --job"}))
        return 1
    t = time.time()
    cpu = audio.transcribe(wav)
    cpu_s = round(time.time() - t, 1)
    t = time.time()
    gpu = kaggle_gpu.transcribe(wav)
    gpu_s = round(time.time() - t, 1)
    if not gpu:
        rep = {"ok": False, "why": "gpu path returned nothing (see log lines above)", "cpu_s": cpu_s}
        code = 1
    else:
        rep = {"ok": True, "cpu_s": cpu_s, "gpu_s": gpu_s, **kaggle_gpu.compare(cpu, gpu)}
        code = 0 if rep["identical"] else 2
    print(json.dumps(rep, ensure_ascii=False))
    if stg is not None:
        try:
            stg.put_json(f"costs/compare/{a.job}__kaggle__{time.strftime('%Y%m%dT%H%M%S')}.json", {"job": a.job, **rep})
        except Exception as e:  # noqa: BLE001
            print("report not saved: " + type(e).__name__)
    return code


def cmd_qa_sheet(a):
    """Frames of our own render at given times, in one image (QA)."""
    from .render import contact_sheet
    times = [float(x) for x in a.times.split(",") if x.strip()]
    print(contact_sheet(a.video, times, a.out, cols=a.cols))
    return 0


def cmd_tts(a):
    """Voiceover from a script JSON (Kokoro, free). Writes the wav + timings JSON; measured like every step."""
    from . import costs, tts
    from .common import to_native
    script = json.loads(Path(a.script).read_text(encoding="utf-8"))
    from .common import stage
    with stage("tts"):
        res = tts.synth(script, a.out_wav, a.out_json)
    costs.add("tts", calls=len(script["segments"]), audio_s=res["duration_s"], words=res["words"], chars=res.get("chars", 0), engine=res["engine"])
    print(json.dumps(to_native({k: v for k, v in res.items() if k != "segments"}), ensure_ascii=False))
    return 0


def cmd_voice_step(a):
    """Free voice step: script JSON -> <name>.mp3 + <name>.voice.json (fixed path; skipped when unchanged)."""
    from . import costs, voice_step
    from .common import stage, to_native
    script = json.loads(Path(a.script).read_text(encoding="utf-8"))
    name = a.name or Path(a.script).stem.removesuffix(".voice")
    with stage("tts"):
        res = voice_step.build(script, name, a.out_dir, force=a.force)
    if res["built"]:
        costs.add("tts", calls=res["segments"], audio_s=res["duration_s"], words=res["words"] or 0,
                  chars=res["chars"] or 0, engine=res["engine"])
    print(json.dumps(to_native(res), ensure_ascii=False))
    return 0


def cmd_trap_reel(a):
    """One script file -> free voice + trap reel plan + spec (trigger/sample/). --dry-run: no voice, estimated timings."""
    from . import trap_reel
    from .common import stage, to_native
    with stage("trap_reel"):
        res = trap_reel.run(a.script, a.out_dir, dry_run=a.dry_run, force_voice=a.force_voice, voice_dir=a.voice_dir)
    print(json.dumps(to_native(res), ensure_ascii=False))
    return 0


def cmd_cost(a):
    """Time + money data. report = totals and free quota left; estimate = predict a reel; claude = log Claude tokens for a job."""
    from . import costs
    try:
        stg = _storage()
    except Exception:  # noqa: BLE001
        stg = None
    if a.what == "claude":
        costs.add("claude", model=a.model, in_tok=a.tin, out_tok=a.tout, calls=1, estimated=True)
        p = costs.record(stg, a.job, "claude", stages={}, extra={"note": a.note or "tokens are Claude's own estimate"})
        print("saved: " + str(p))
        return 0
    if a.what == "claude-auto":   # Stop hook: reads {"session_id", "transcript_path"} from stdin; silent, never fails the hook
        try:
            h = json.loads(sys.stdin.read() or "{}") if not sys.stdin.isatty() else {}
            costs.record_claude_session(stg, h.get("session_id", "x"), h.get("transcript_path", ""))
        except Exception as e:  # noqa: BLE001
            costs._hook_log(f"claude-auto failed: {type(e).__name__}: {e}")
        return 0
    if a.what == "backfill":
        print(f"backfilled {costs.backfill_github(a.repo)} row(s) from GitHub runs into costs/local")
        return 0
    rows = costs.load_rows(stg)
    if stg is None:
        print("WARNING: Drive not connected here, real cost rows NOT read. Real numbers: worker log step 'Cost summary' (gh run view --log).", file=sys.stderr)
    if a.what == "report":
        print(json.dumps(costs.report(rows), ensure_ascii=False, indent=1))
        return 0
    out = costs.estimate(rows, a.seconds, kind=a.kind, machine_name=a.machine)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out["ok"] else 1


def cmd_security(a):
    from . import security
    if a.baseline:
        d = security.write_baseline()
        print(f"baseline written for {len(d)} critical file(s)")
        return 0
    r = security.report()
    print(f"SECURITY {r['verdict']}")
    for k in ("secrets", "workflows", "integrity"):
        for x in r[k]:
            print(f"  [{k}] {x}")
    if a.net:
        from .netguard import guard
        try:
            guard().attach(_storage())
        except Exception as e:  # noqa: BLE001
            print(f"  [net] could not read the shared ledger: {type(e).__name__}")
        for host, v in guard().status().items():
            print(f"  [net] {host}: today {v['today']}, strikes {v['strikes']}, {'BLOCKED' if v['blocked'] else 'ok'}{' - ' + str(v['reason']) if v['reason'] else ''}")
    return 1 if r["verdict"] == "FAIL" and a.strict else 0


def cmd_addon(a):
    from . import addons
    if a.action == "catalog":
        print(addons.catalog(a.src), "components in catalog")
    elif a.action == "search":
        for c in addons.search(" ".join(a.names))[:40]:
            print(f"{c['name']:28s} {c['title']} | {c['description'][:110]}")
    elif a.action == "add":
        print(json.dumps(addons.add(a.names, a.src, commit=a.commit or ""), indent=1))
    elif a.action == "font":
        print("fonts:", addons.write_fonts(a.names))
    else:
        for k, v in addons.load_registry().items():
            print(f"{k:28s} {v['source']} {v['licence']} {v['url']}")


def cmd_vet(a):
    from . import security
    v = security.vet_file(a.file, a.kind)
    print(json.dumps(v))
    return 0 if v["ok"] else 1


def cmd_audit_links(a):
    from . import linkcheck
    issues = linkcheck.run(_storage())
    print("\n".join(issues) if issues else "OK: no broken links, duplicates or orphans")
    return 1 if issues else 0


def cmd_clients(a):
    """clients init <company> | made-from <company> <video> <reel> | gate <company> <video>"""
    from . import clients
    st = _storage()
    if a.action == "init":
        print(clients.init_company(st, a.company))
    elif a.action == "made-from":
        base, mf = clients.write_made_from(st, a.company, a.video, a.reel)
        print(base, "pinned", len(mf["dna_pinned"]), "DNA files")
    else:
        base = f"clients/{clients._slug(a.company)}/videos/{clients._slug(a.video)}"
        credits = st.read_json(f"{base}/credits.json")
        if getattr(a, "accept_risk", None):
            credits, marked = clients.accept_risk(credits, a.accept_risk)
            st.put_json(f"{base}/credits.json", credits)
            print("RISK ACCEPTED by Faiz (" + a.accept_risk + "): " + (", ".join(marked) or "nothing needed it"))
            return 0
        bad = clients.licence_blockers(credits)
        print("ALERT (Faiz decides, rulebook 18): licence not cleared for commercial use: " + ", ".join(bad) if bad
              else "OK: all licences commercial-ok or risk accepted")
        return 1 if bad else 0
    return 0


def cmd_story(a):
    """'Kahani update': rebuild the memory index, check the 60-line rule, then save everything to GitHub so a lost
    sandbox never loses the story. Claude runs it when Faiz says "kahani update" and on its own after work chats."""
    from . import mem
    from .common import ROOT, now_iso, run_cmd
    mem.build_index()
    over = []
    for d in ("memory", "lessons", "rulebooks"):
        for f in sorted((ROOT / d).rglob("*.md")):
            n = len(f.read_text(encoding="utf-8").splitlines())
            if n > 60:
                over.append(f"{f.relative_to(ROOT)} ({n} lines)")
    state = (ROOT / "memory" / "state.md").read_text(encoding="utf-8").splitlines()
    upd = next((x for x in state if x.startswith("updated:")), "updated: ?")
    print(f"state.md {upd}")
    if over:
        print("TOO LONG (split or roll): " + ", ".join(over))
    paths = ["memory", "lessons", "rulebooks", "CLAUDE.md", "config"]
    run_cmd(["git", "-C", str(ROOT), "add", *paths])
    rc, out, err = run_cmd(["git", "-C", str(ROOT), "diff", "--cached", "--quiet"])
    if rc == 0:
        print("story already saved (nothing new)")
        return 1 if over else 0
    rc, out, err = run_cmd(["git", "-C", str(ROOT), "commit", "-q", "-m", f"story update {now_iso()}"])
    if rc != 0:
        print("commit failed: " + (err or out)[-200:])
        return 1
    rc, out, err = run_cmd(["git", "-C", str(ROOT), "push", "-q", "origin", "HEAD:main"], timeout=120)
    print("story saved to GitHub" if rc == 0 else "push failed: " + err[-300:])
    return 0 if rc == 0 and not over else 1


def cmd_republish(a):
    """Worker: copy a finished job's pack from Drive to its own review branch again (after a lost force-push)."""
    import os
    import tempfile
    from pathlib import Path
    from . import review
    st = _storage()
    for jid in a.jobs:
        state = st.read_json(f"jobs/state/{jid}.json")
        pack = state["paths"]["pack"]
        tmp = Path(tempfile.mkdtemp())
        for name in st.list_dir(pack):
            if name.endswith((".jpg", ".json")):
                st.fetch(f"{pack}/{name}", tmp / name)
        os.environ["ITCOD_ONLY_JOBS"] = jid
        print(jid, json.dumps(review.publish(tmp, jid)))
    return 0


def cmd_voice_preview(a):
    """Worker: Drive output/voice/<name>/<name>.wav -> small mp3 -> review branch (review/<name>-voice/voice.mp3) so Faiz can listen."""
    import subprocess
    import tempfile
    from pathlib import Path
    from . import review
    st = _storage()
    tmp = Path(tempfile.mkdtemp())
    st.fetch(f"output/voice/{a.name}/{a.name}.wav", tmp / "in.wav")
    pack = tmp / "pack"
    pack.mkdir()
    try:   # segment times (needed to place graphics on the spoken words); the preview still works without them
        st.fetch(f"output/voice/{a.name}/{a.name}.json", pack / "voice.json")
    except Exception as e:  # noqa: BLE001
        print("no voice json:", str(e)[:120])
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "in.wav"), "-ac", "1", "-b:a", "64k", str(pack / "voice.mp3")], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("mp3 failed: " + r.stderr[-300:])
    print("REVIEW", json.dumps(review.publish(pack, __import__("re").sub(r"-v\d+$", "", a.name) + "-voice")))
    return 0


def cmd_cand_upload(a):
    """Worker: copy Claude's candidate files (git folder trigger/cand/<code>/) to the reel folder on Drive."""
    from pathlib import Path
    st = _storage()
    for jid in a.jobs:
        state = st.read_json(f"jobs/state/{jid}.json")
        base = state["paths"]["analysis"]
        src = Path("trigger/cand") / jid.replace("reel-", "", 1)
        for f in sorted(src.glob("*.json")):
            st.put_file(str(f), f"{base}/{f.name}")
            print("uploaded", jid, f.name)
    return 0


def cmd_creator_upload(a):
    """Worker: copy trigger/cand/_creator/{corpus-<type>-v1.json,BREAKDOWN.md} into creators/<h>/ on Drive."""
    from pathlib import Path
    st = _storage()
    src = Path("trigger/cand") / ("_creator_" + a.creator)
    base = f"creators/{a.creator}"
    for t in ("editing", "scripting", "sound"):
        f = src / f"corpus-{t}-v1.json"
        if f.exists():
            st.put_file(str(f), f"{base}/style/{t}/corpus-v1.json")
            print("uploaded", f.name)
    b = src / "BREAKDOWN.md"
    if b.exists():
        st.put_file(str(b), f"{base}/BREAKDOWN.md")
        print("uploaded BREAKDOWN.md")
    return 0


def cmd_review_fetch(a):
    from .review import fetch
    for f in fetch(a.job, a.out):
        print(f)
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="run", description="itcodlab video system")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("mem", help="project memory: brief | find | add | index")
    s.add_argument("action", choices=["brief", "find", "add", "index"])
    s.add_argument("words", nargs="*")
    s.add_argument("--keys", default="")
    s.set_defaults(fn=cmd_mem)

    s = sub.add_parser("brain-read", help="read the brain (state + other chats + topic); writes the marker the brain barrier checks")
    s.add_argument("words", nargs="*")
    s.set_defaults(fn=cmd_brain_read)
    s = sub.add_parser("sync", help="shared chat log across all chats: read | add <chat> <text> | nudge")
    s.add_argument("action", choices=["read", "add", "nudge"])
    s.add_argument("words", nargs="*")
    s.set_defaults(fn=cmd_sync)

    s = sub.add_parser("sfx", help="add SFX to a scene plan (Openverse, commercial licences only, number-checked)")
    s.add_argument("--plan", required=True)
    s.add_argument("--assets-dir", required=True, help="folder that becomes assets/sfx for the render")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--meme-fx", action="store_true", help="also add picture effects (zoom-punch, shake, flash, RGB split) on the hit/whoosh cues")
    s.set_defaults(fn=cmd_sfx)
    s = sub.add_parser("listen-reel", help="worker: listen to a reference reel again (sound events + music name) -> listen.json")
    s.add_argument("reel", help="<handle>/<code>")
    s.set_defaults(fn=cmd_listen_reel)
    s = sub.add_parser("resolve", help="clone by name: recipe elements -> library found / missing")
    s.add_argument("reel")
    s.set_defaults(fn=cmd_resolve)
    s = sub.add_parser("ext-index", help="index a company's shared Drive folder (no copy)")
    s.add_argument("--company", required=True)
    s.add_argument("--link", required=True)
    s.add_argument("--licence-note", default="")
    s.add_argument("--check", action="store_true", help="only test that the folder can be read")
    s.set_defaults(fn=cmd_ext_index)
    s = sub.add_parser("snapshot", help="text manifest of what is in Drive (goes to GitHub)")
    s.add_argument("--out", default="docs/snapshots/drive-manifest.json")
    s.set_defaults(fn=cmd_snapshot)
    s = sub.add_parser("kaggle-compare", help="prove the Kaggle GPU transcript equals the CPU one on the same wav")
    s.add_argument("wav", nargs="?", default="")
    s.add_argument("--job", default="", help="worker mode: use this job's Drive copy and save the report to Drive costs/compare/")
    s.set_defaults(fn=cmd_kaggle_compare)

    s = sub.add_parser("qa-sheet", help="frames of our own render at given times in one image (QA)")
    s.add_argument("video")
    s.add_argument("--times", required=True, help="comma-separated seconds")
    s.add_argument("--out", required=True)
    s.add_argument("--cols", type=int, default=4)
    s.set_defaults(fn=cmd_qa_sheet)

    s = sub.add_parser("tts", help="voiceover from a script JSON (Kokoro, free, CPU): wav + segment timings")
    s.add_argument("script")
    s.add_argument("--out-wav", required=True)
    s.add_argument("--out-json", required=True)
    s.set_defaults(fn=cmd_tts)

    s = sub.add_parser("voice-step", help="free voice: script JSON -> <name>.mp3 + timings (assets/library/voice/, skipped when unchanged)")
    s.add_argument("script")
    s.add_argument("--name", help="file name (default: script file name)")
    s.add_argument("--out-dir", help="default assets/library/voice/")
    s.add_argument("--force", action="store_true", help="rebuild even when the script did not change")
    s.set_defaults(fn=cmd_voice_step)

    s = sub.add_parser("trap-reel", help="new trap reel from ONE script file: free voice + plan + spec (see scripts/trap_reel.py)")
    s.add_argument("script")
    s.add_argument("--dry-run", action="store_true", help="no voice: estimated timings, to check the script first")
    s.add_argument("--force-voice", action="store_true", help="remake the voice even if the lines did not change")
    s.add_argument("--out-dir", help="default trigger/sample/")
    s.add_argument("--voice-dir", help="default assets/library/voice/")
    s.set_defaults(fn=cmd_trap_reel)

    s = sub.add_parser("cost", help="time + cost data: report | estimate --seconds N | claude --job J --model M --tin N --tout N")
    s.add_argument("what", choices=["report", "estimate", "claude", "claude-auto", "backfill"])
    s.add_argument("--seconds", type=float, default=60.0, help="reel length for estimate")
    s.add_argument("--kind", default="analysis", help="analysis | render_preview | render_final")
    s.add_argument("--machine", default=None, help="github-ubuntu-2core | gcp-gpu-vm | local")
    s.add_argument("--job", default="session")
    s.add_argument("--model", default="sonnet-5.5")
    s.add_argument("--tin", type=int, default=0)
    s.add_argument("--tout", type=int, default=0)
    s.add_argument("--note", default="")
    s.add_argument("--repo", default="faizkhan937080-cell/itcodlab-video-system")
    s.set_defaults(fn=cmd_cost)

    s = sub.add_parser("security", help="secrets, workflows, guard-file integrity (+ --net: per-host counters and cooldowns)")
    s.add_argument("--baseline", action="store_true", help="renew the integrity baseline AFTER checking the change")
    s.add_argument("--net", action="store_true")
    s.add_argument("--strict", action="store_true", help="exit 1 on FAIL (CI)")
    s.set_defaults(fn=cmd_security)
    s = sub.add_parser("addon", help="outside Remotion add-ons (remocn): catalog | search | add | list")
    s.add_argument("action", choices=["catalog", "search", "add", "font", "list"])
    s.add_argument("names", nargs="*")
    s.add_argument("--src", help="local clone of the source registry (e.g. /tmp/extsrc/remocn)")
    s.add_argument("--commit", default="")
    s.set_defaults(fn=cmd_addon)
    s = sub.add_parser("vet", help="safety-check one incoming file (type, size, virus scan)")
    s.add_argument("file")
    s.add_argument("kind", choices=["video", "audio", "image", "font", "pdf", "model", "other"])
    s.set_defaults(fn=cmd_vet)
    s = sub.add_parser("audit-links", help="find orphans, duplicates, broken links (read-only)")
    s.set_defaults(fn=cmd_audit_links)
    s = sub.add_parser("clients", help="company folders: init | made-from | gate")
    s.add_argument("action", choices=["init", "made-from", "gate"])
    s.add_argument("company")
    s.add_argument("video", nargs="?", default="")
    s.add_argument("reel", nargs="?", default="")
    s.add_argument("--accept-risk", default=None, help="gate only: Faiz's words; marks items as risk accepted and passes")
    s.set_defaults(fn=cmd_clients)
    s = sub.add_parser("library", help="asset library: scan | add | find | list")
    s.add_argument("action", choices=["scan", "add", "fetch", "find", "list"])
    s.add_argument("word", nargs="?", default="")
    s.add_argument("--type", default=None)
    s.add_argument("--name"); s.add_argument("--licence"); s.add_argument("--source", default="")
    s.add_argument("--file", default=None); s.add_argument("--credit", default=""); s.add_argument("--tags", default="")
    s.add_argument("--accept-risk", default=None, help="Faiz's words: add an item whose licence is not cleared for commercial use anyway")
    s.set_defaults(fn=cmd_library)
    s = sub.add_parser("story", help="kahani update: index + 60-line check + save memory/rules to GitHub")
    s.set_defaults(fn=cmd_story)

    s = sub.add_parser("review-fetch", help="Claude: pull collages of a job from the review branch")
    s.add_argument("job")
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_review_fetch)

    s = sub.add_parser("doctor", help="check tools and libraries")
    s.set_defaults(fn=cmd_doctor)

    s = sub.add_parser("selftest", help="run the automatic tests")
    s.add_argument("extra", nargs="*")
    s.set_defaults(fn=cmd_selftest)

    s = sub.add_parser("analyze-local", help="analyse a local video file (no Drive, no gates)")
    s.add_argument("--video", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--job-id", default="local")
    s.add_argument("--mode", choices=["video", "audio", "both"], default="both")
    s.add_argument("--no-transcript", action="store_true")
    s.set_defaults(fn=cmd_analyze_local)

    s = sub.add_parser("validate", help="validate a JSON file against a schema")
    s.add_argument("--schema", required=True, choices=["editing", "scripting", "sound", "corpus", "scene", "job"])
    s.add_argument("--file", required=True)
    s.set_defaults(fn=cmd_validate)

    s = sub.add_parser("dna-check", help="accuracy gate for a DNA candidate (schema + honesty + cross-check)")
    s.add_argument("--type", required=True, choices=["editing", "scripting", "sound"])
    s.add_argument("--file", required=True)
    s.add_argument("--summary", help="metrics_summary.json of the same job")
    s.set_defaults(fn=cmd_dna_check)

    s = sub.add_parser("dna-draft", help="pre-fill the measured sections of a DNA candidate from the pack")
    s.add_argument("--type", required=True, choices=["editing", "scripting", "sound"])
    s.add_argument("--summary", required=True)
    s.add_argument("--job", required=True)
    s.add_argument("--link")
    s.add_argument("--creator")
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_dna_draft)

    s = sub.add_parser("clone-report", help="compare our rendered video's metrics with the DNA it was made from")
    s.add_argument("--type", required=True, choices=["editing", "scripting", "sound"])
    s.add_argument("--target", required=True, help="DNA or corpus json")
    s.add_argument("--summary", required=True, help="metrics_summary.json of OUR output video")
    s.set_defaults(fn=cmd_clone_report)

    s = sub.add_parser("evaluate", help="after a generation: compare with reference DNA, say PASS / FIX (plan|ltx|minimax) / ASK / FAILED")
    s.add_argument("--type", required=True, choices=["editing", "scripting", "sound"])
    s.add_argument("--target", help="DNA or corpus json (omit = only QA/footage checks)")
    s.add_argument("--summary", help="metrics_summary.json of OUR output video")
    s.add_argument("--qa", help="json list of qa findings")
    s.add_argument("--needs", help="json list of shots code cannot make (Claude's judgement from the collage)")
    s.add_argument("--state", required=True, help="per-job evaluator state json (created if missing)")
    s.set_defaults(fn=cmd_evaluate)

    s = sub.add_parser("approve-engine", help="Faiz said Y in chat: allow MiniMax H3 for this job")
    s.add_argument("engine", choices=["minimax"])
    s.add_argument("--state", required=True)
    s.set_defaults(fn=cmd_approve_engine)

    s = sub.add_parser("corpus", help="aggregate many v2 DNA files of one creator into corpus DNA")
    s.add_argument("--type", required=True, choices=["editing", "scripting", "sound"])
    s.add_argument("--creator", required=True)
    s.add_argument("--files", nargs="+", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_corpus)

    s = sub.add_parser("plan-stamp", help="stamp a scene plan with the protocol digest (prints rulebooks/23 first)")
    s.add_argument("--plan", required=True)
    s.add_argument("--out")
    s.add_argument("--kind", choices=["sample", "full"], required=True)
    s.add_argument("--reference", required=True, help="Drive path of style_record.json, or 'none'")
    s.add_argument("--reason", default="")
    s.add_argument("--sample-job")
    s.add_argument("--grade-off-reason", help="only if plan.grade.mode is off: what Faiz said (grading is automatic by default)")
    s.add_argument("--sample-skip", help="full plan without a sample: Faiz's own words in chat asking to skip the sample")
    s.add_argument("--director", help="Director brief id: the plan must then carry the approved beats table")
    s.add_argument("--beats-file", help="Drive path of the approved beats json (with --director)")
    s.set_defaults(fn=cmd_plan_stamp)

    s = sub.add_parser("look-ok", help="record that I LOOKED at the frame collage of a preview/final")
    s.add_argument("--job", required=True)
    s.add_argument("--plan-ver", type=int, required=True)
    s.add_argument("--stage", choices=["preview", "final"], required=True)
    s.add_argument("--collage", required=True, help="local path of the fetched collage_frames.jpg")
    s.add_argument("--saw", required=True)
    s.add_argument("--out")
    s.set_defaults(fn=cmd_look_ok)

    s = sub.add_parser("gate-check", help="repeat-proofing: voice | prompts | motion | motion-geom | looked | waiting | approved")
    s.add_argument("kind")
    s.add_argument("file", help="file or key")
    s.add_argument("--seconds", type=float, default=0)
    s.add_argument("--score", type=int)
    s.add_argument("--note", default="")
    s.add_argument("--faiz-ok", action="store_true")
    s.set_defaults(fn=cmd_gate)

    s = sub.add_parser("motion-check", help="3D motion QA gate on a plan (no render): contact, frame, fill, movement, captions")
    s.add_argument("plan", nargs="?", default="")
    s.add_argument("--stamp", action="store_true")
    s.set_defaults(fn=cmd_motion_check)

    s = sub.add_parser("tools", help="inventory of every tool/model/runner we own (read before building)")
    s.set_defaults(fn=cmd_tools)

    s = sub.add_parser("ci", help="token saver: wait for the newest run of a workflow, print one line (+20 log lines if failed)")
    s.add_argument("workflow")
    s.add_argument("--wait", type=int, default=0, help="minutes to wait inside the script")
    s.add_argument("--repo", default="faizkhan937080-cell/itcodlab-video-system")
    s.set_defaults(fn=cmd_ci)

    s = sub.add_parser("clipcut", help="runner: clip-and-text reels (phase subs: read subtitles of YouTube links -> branch review)")
    s.add_argument("phase", choices=["subs"])
    s.add_argument("spec")
    s.set_defaults(fn=cmd_clipcut)
    s = sub.add_parser("catalog", help="director menu: where each motion graphic / sound / voice comes from")
    s.add_argument("word", nargs="?", default="")
    s.set_defaults(fn=cmd_catalog)
    s = sub.add_parser("sample-shard", help="runner: one parallel piece of a render (--part N | audio)")
    s.add_argument("spec"); s.add_argument("--part", required=True); s.add_argument("--parts", type=int, default=8); s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_sample_shard)
    s = sub.add_parser("sample-join", help="runner: glue parallel pieces + sound and finish")
    s.add_argument("spec"); s.add_argument("--parts-dir", required=True)
    s.set_defaults(fn=cmd_sample_join)
    s = sub.add_parser("sample-render", help="runner: first seconds of a plan -> frames sheet on branch review")
    s.add_argument("spec")
    s.set_defaults(fn=cmd_sample_render)

    s = sub.add_parser("render-local", help="render a scene plan locally")
    s.add_argument("--plan", required=True)
    s.add_argument("--quality", choices=["preview", "final"], default="preview")
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_render_local)

    s = sub.add_parser("check", help="tiny survey of my own mistakes + token habits (silent when clean)")
    s.add_argument("--quiet", action="store_true")
    s.set_defaults(fn=cmd_check)
    s = sub.add_parser("test", help="run tests; full suite is skipped when already green for this exact tree")
    s.add_argument("files", nargs="*")
    s.set_defaults(fn=cmd_test)
    s = sub.add_parser("learn", help="feed ONE lesson 'M: .. | C: .. | R: ..' (clears a learning halt); --rule-id registers it as a rule")
    s.add_argument("text")
    s.add_argument("--rule-id")
    s.add_argument("--enforcer", default="none:", help="guard:<text> | test:<text> | worker:<text> | check:<text> | none:")
    s.set_defaults(fn=cmd_learn)
    s = sub.add_parser("halt", help="status | clear (tracking_failed only, after the cost row is written)")
    s.add_argument("what", choices=["status", "clear"], nargs="?", default="status")
    s.set_defaults(fn=cmd_halt)
    s = sub.add_parser("rules", help="written rules with their enforcer; GAP lines = written but not enforced")
    s.set_defaults(fn=cmd_rules)
    s = sub.add_parser("scope", help="limit Write/Edit to given paths for N hours (wrong-track guard)")
    s.add_argument("what", choices=["set", "clear"])
    s.add_argument("paths", nargs="*")
    s.add_argument("--hours", type=float, default=6)
    s.set_defaults(fn=cmd_scope)
    s = sub.add_parser("director", help="brief card from a small clue + frozen set from the saved profile (or the questions to ask Faiz)")
    s.add_argument("--topic", default="")
    s.add_argument("--ref")
    s.add_argument("--keep", help="comma list: tone,motion,voice,script_formula,colour,sound")
    s.add_argument("--length", type=int, default=30)
    s.add_argument("--language", default="hinglish")
    s.add_argument("--profile", help="profile json (from `profile`)")
    s.set_defaults(fn=cmd_director)
    s = sub.add_parser("profile", help="build + save the Tone/Style profile of a reference from its measured records")
    s.add_argument("--ref", required=True)
    for k in ("style", "script", "voice", "motion30", "sound"):
        s.add_argument("--" + k)
    s.add_argument("--out", help="write here instead of Drive profiles/")
    s.set_defaults(fn=cmd_profile)
    s = sub.add_parser("beats", help="table | check | approve a beats file (approve only after Faiz's Y in chat)")
    s.add_argument("what", choices=["table", "check", "approve"])
    s.add_argument("--beats", required=True)
    s.add_argument("--transcript")
    s.set_defaults(fn=cmd_beats)
    s = sub.add_parser("gates", help="final gates on a plan (+ qa findings): DELIVER or BLOCK")
    s.add_argument("--plan", required=True)
    s.add_argument("--qa")
    s.set_defaults(fn=cmd_gates)
    s = sub.add_parser("notes", help="review notes: add | digest | promote (a repeated note becomes a rule)")
    s.add_argument("what", choices=["add", "digest", "promote"])
    s.add_argument("--job")
    s.add_argument("--text")
    s.add_argument("--t", type=float)
    s.add_argument("--min-repeat", type=int, default=2)
    s.add_argument("--index", type=int, default=0)
    s.set_defaults(fn=cmd_notes)
    s = sub.add_parser("ref-measure", help="worker only: measure a reference at 30 fps (numbers: camera, cuts, light, colour)")
    s.add_argument("--video", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--max-s", type=float)
    s.set_defaults(fn=cmd_ref_measure)
    s = sub.add_parser("blender", help="free photoreal 3D plate with Blender (procedural organic tunnel look)")
    s.add_argument("--out", required=True)
    s.add_argument("--seconds", type=float, default=5.0)
    s.add_argument("--w", type=int, default=540)
    s.add_argument("--h", type=int, default=960)
    s.add_argument("--samples", type=int, default=24)
    s.add_argument("--frames", help="comma list of frames to render only (test)")
    s.add_argument("--seed", type=int, default=7)
    s.set_defaults(fn=cmd_blender)
    s = sub.add_parser("guard-install", help="make the guard + survey hooks active from any folder (~/.claude/settings.json)")
    s.set_defaults(fn=cmd_guard_install)
    s = sub.add_parser("learn-yt", help="worker only: YouTube learning videos -> Drive research/youtube-learning/")
    s.add_argument("--file", default="trigger/yt_learn.txt")
    s.add_argument("--via", choices=["gemini"], default=None, help="read the videos through Gemini only")
    s.set_defaults(fn=cmd_learn_yt)
    s = sub.add_parser("bench-render", help="worker only: Remotion concurrency speed test with identical-frame proof")
    s.add_argument("--plan", required=True, help="Drive path of a scene plan, e.g. jobs/plans/<job>-v3.json")
    s.add_argument("--frames", default="0-299")
    s.add_argument("--concurrencies", default="2,3,4")
    s.add_argument("--quality", choices=["preview", "final"], default="preview")
    s.add_argument("--chunks", action="store_true", help="prove + time 'render only changed shots' instead")
    s.set_defaults(fn=cmd_bench_render)
    s = sub.add_parser("voice", help="voice registry: list | register | verify (clone needs signed consent, verified by Faiz in chat)")
    s.add_argument("what", choices=["list", "register", "verify"])
    s.add_argument("id", nargs="?")
    s.add_argument("--provider", default="elevenlabs")
    s.add_argument("--person", default="")
    s.add_argument("--kind", default="stock", choices=["stock", "clone"])
    s.add_argument("--voice")
    s.add_argument("--remote-id")
    s.add_argument("--ref-audio")
    s.add_argument("--consent-doc")
    s.add_argument("--expires")
    s.set_defaults(fn=cmd_voice)
    s = sub.add_parser("videogen-run", help="worker: make a footage clip with LTX on a free Kaggle GPU (spec json), upload to Drive output/footage/")
    s.add_argument("spec")
    s.add_argument("--name")
    s.add_argument("--state", help="evaluator state json (needed for gated engines)")
    s.add_argument("--no-upload", action="store_true")
    s.add_argument("--smoke", action="store_true", help="only the tiny preflight test, nothing saved")
    s.add_argument("--no-smoke", action="store_true", help="skip the automatic preflight test")
    s.set_defaults(fn=cmd_videogen_run)

    s = sub.add_parser("cf-images", help="free keyframes via Cloudflare Workers AI (runner only)")
    s.add_argument("spec")
    s.set_defaults(fn=cmd_cf_images)
    s = sub.add_parser("health", help="checker: which free services (voice, image, GPU) are alive today")
    s.set_defaults(fn=cmd_health)

    s = sub.add_parser("indic-tts-ab", help="Hindi A/B on a free Kaggle GPU (Indic Parler-TTS) -> Drive output/voice-ab/")
    s.add_argument("script")
    s.add_argument("--name")
    s.add_argument("--no-upload", action="store_true")
    s.set_defaults(fn=cmd_indic_tts_ab)

    s = sub.add_parser("voice-run", help="worker: synth a voice script file (needs engine secrets in env) and upload to Drive output/voice/")
    s.add_argument("script")
    s.add_argument("--name")
    s.add_argument("--no-upload", action="store_true")
    s.set_defaults(fn=cmd_voice_run)
    s = sub.add_parser("republish", help="worker: publish finished packs to review-<job> branches again")
    s.add_argument("jobs", nargs="+")
    s.set_defaults(fn=cmd_republish)
    s = sub.add_parser("voice-preview", help="worker: voice wav on Drive -> small mp3 on the review branch")
    s.add_argument("name")
    s.set_defaults(fn=cmd_voice_preview)
    s = sub.add_parser("cand-upload", help="worker: upload trigger/cand/<code>/*.json to each reel folder on Drive")
    s.add_argument("jobs", nargs="+")
    s.set_defaults(fn=cmd_cand_upload)
    s = sub.add_parser("creator-upload", help="worker: upload corpus + BREAKDOWN of a creator from trigger/cand/_creator")
    s.add_argument("creator")
    s.set_defaults(fn=cmd_creator_upload)
    s = sub.add_parser("worker", help="process jobs from Drive jobs/inbox")
    s.add_argument("--loop", action="store_true")
    s.add_argument("--until-idle", action="store_true", help="work, then stop after --grace idle seconds (GitHub Actions)")
    s.add_argument("--grace", type=int, default=180)
    s.add_argument("--warm", type=int, default=0, help="after real work, stay ready this many idle seconds for the next step")
    s.add_argument("--max-minutes", type=int, default=60)
    s.add_argument("--no-sheet", action="store_true")
    s.set_defaults(fn=cmd_worker)

    s = sub.add_parser("kaggle-check", help="test that both Kaggle accounts log in")
    s.set_defaults(fn=cmd_kaggle_check)
    s = sub.add_parser("wake", help="start the GitHub Actions worker now (after writing a job/approval/candidate)")
    s.add_argument("--reason", default="work waiting")
    s.add_argument("--turbo", action="store_true", help="run this on the GPU VM (only when Faiz says speed up)")
    s.set_defaults(fn=cmd_wake)

    s = sub.add_parser("vm", help="power switch for our Google Cloud VMs: start / stop / status / describe (workflow vm-power)")
    s.add_argument("action", choices=["start", "stop", "status", "describe"])
    s.add_argument("name", nargs="?", help="VM name, default itcod-gpu (status: all)")
    s.add_argument("--wait", action="store_true", help="wait for the workflow and print the result")
    s.set_defaults(fn=cmd_vm)

    s = sub.add_parser("bulk-jobs", help="queue many reels of one creator (measured only, one approval)")
    s.add_argument("--creator", required=True)
    s.add_argument("--batch", required=True)
    s.add_argument("--links-file", required=True)
    s.add_argument("--mode", choices=["video", "audio", "both"], default="both")
    s.set_defaults(fn=cmd_bulk_jobs)

    s = sub.add_parser("status", help="show job status")
    s.add_argument("--job")
    s.set_defaults(fn=cmd_status)

    s = sub.add_parser("new-job", help="create a job file in Drive jobs/inbox")
    s.add_argument("--id", default="job", help="ignored for reel links: the ID is reel-<instagram code>")
    s.add_argument("--rerun", action="store_true", help="analyse a reel again (new run)")
    s.add_argument("--type", choices=["analyze", "render"], required=True)
    s.add_argument("--link")
    s.add_argument("--file")
    s.add_argument("--mode", choices=["video", "audio", "both"], default="both")
    s.add_argument("--target", default="general")
    s.add_argument("--command-text")
    s.set_defaults(fn=cmd_new_job)

    s = sub.add_parser("approve", help="write an approval file (user said Y or N)")
    s.add_argument("--job", required=True)
    s.add_argument("--gate", type=int, required=True, choices=[2, 3, 4, 5, 6])
    s.add_argument("--rev", type=int, default=1)
    s.add_argument("--decision", required=True, choices=["Y", "N", "y", "n"])
    s.add_argument("--feedback")
    s.set_defaults(fn=cmd_approve)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
