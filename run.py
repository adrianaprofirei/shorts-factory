#!/usr/bin/env python3
"""Shorts Factory - commands:

  python run.py ideas [--n 15] [--theme "..."]          new premise ideas
  python run.py new --premise "..."                     script + voice + mix + job card + animatic
  python run.py new --ideas FILE.json --pick 1          the same, starting from a generated idea
  python run.py prep SLUG                               redo voice/mix/job card/animatic after you edit script.json
  python run.py library                                 prompts for the reference images (assets/library/)
  python run.py shotsheet SLUG                          redo shot_prompts.html (image/video prompts per shot)
  python run.py assemble SLUG                           clips/ + keyframes/ -> render.mp4, cut to the shots
  python run.py final SLUG [--render path.mp4]          final assembly (captions, zoom, audio) + QA
  python run.py music-pack                              generate music for the moods that have none (ElevenLabs)
  python run.py voices | models                         list the ElevenLabs voices / models
  python run.py sfx-pack                                generate the missing sound effects (ElevenLabs)
  python run.py selftest                                full test with no API (checks the installation)

Add --mock to ideas/new/prep to run without API keys.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from factory import audio, captions, jobcard, qa, shotsheet, story, timing, video, voice
from factory.config import PROJECTS, load_config, load_env, project_dir, slugify
from factory.ff import check_tools, duration, run


def _save(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ ideas
def cmd_ideas(args, cfg):
    n = args.n or cfg["llm"]["ideas_per_batch"]
    print(f"Generating {n} ideas...")
    data = story.generate_ideas(cfg, n, args.theme, args.mock)
    PROJECTS.mkdir(exist_ok=True)
    out = PROJECTS / f"ideas_{datetime.now():%Y%m%d_%H%M%S}.json"
    _save(out, data)
    for i, idea in enumerate(data.get("ideas", []), 1):
        sc = idea.get("scores", {})
        print(f"\n{i:2d}. {idea['premise']}  [total {sum(sc.values())}]")
        print(f"    cost: {idea.get('limit')} | crisis: {idea.get('crisis')} | ending: {idea.get('ending_type')}")
    print(f"\nSaved to {out}\nNext step: python run.py new --ideas {out} --pick <number>")


# -------------------------------------------------------------- pipeline
def prep(slug: str, cfg: dict, mock: bool) -> None:
    """Voice -> timing -> mix -> captions -> job card -> animatic."""
    check_tools()
    d = project_dir(slug)
    script = _load(d / "script.json")
    errs_now, warns_now = story.validate_script(script, cfg)
    script["_validation"] = {"errors": errs_now, "warnings": warns_now, "words": story.word_count(script)}
    _save(d / "script.json", script)
    if errs_now:
        print("The script has errors; fix script.json and run 'prep' again:")
        for e in errs_now:
            print("  -", e)
        sys.exit(1)

    text = story.full_narration(script)
    print("  voice...")
    if mock:
        alignment = voice.mock_tts(text, d / "voice.wav")
        voice_file = d / "voice.wav"
    else:
        voice_file = d / "voice.mp3"
        alignment = voice.tts_cached(text, cfg, voice_file)
    tempo = float(cfg["voice"].get("tempo", 1.0) or 1.0)
    if abs(tempo - 1.0) > 0.001:
        fast = d / "voice_tempo.wav"
        run(["ffmpeg", "-y", "-hide_banner", "-i", str(voice_file), "-af", f"atempo={tempo}",
             "-ar", str(cfg["audio"]["sample_rate"]), str(fast)])
        alignment = voice.scale_alignment(alignment, tempo)
        voice_file = fast
    max_pause = float(cfg["voice"].get("max_pause", 0) or 0)
    if max_pause > 0:
        trimmed = d / "voice_trimmed.wav"
        alignment, cut = audio.cap_pauses(voice_file, alignment, max_pause, cfg["audio"]["sample_rate"], trimmed)
        print(f"  pauses capped at {max_pause:.2f}s: -{cut:.2f}s")
        voice_file = trimmed
    voice.save_alignment(alignment, d / "alignment.json")

    voice_dur = duration(voice_file)
    words = timing.assign_beats(script, timing.alignment_to_words(alignment))
    print("  audio mix...")
    cues = timing.sfx_cues(script, words)
    music = audio.pick_music(script["music_mood"], slug)
    report = audio.mix(voice_file, cues, cfg, d / "master.wav", music, d)
    total = duration(d / "master.wav")

    timings = timing.beat_timings(script, words, total)
    chunks = timing.caption_chunks(script, words, cfg, voice_dur)
    _save(d / "words.json", words)
    _save(d / "timings.json", timings)
    _save(d / "captions.json", chunks)
    _save(d / "sfx_cues.json", cues)
    _save(d / "mix_report.json", report)

    print("  captions + job card + animatic...")
    captions.build_ass(chunks, cfg, d / "captions.ass")
    shots = jobcard.build_shots(script, timings, chunks)
    labels = [{"start": s["start"], "end": s["end"],
               "text": f"#{s['shot']}  {s['set']} / {s['lighting']}\n{s['camera']}  ·  {s['expression']}\n{s['action']}"}
              for s in shots]
    captions.build_ass(chunks, cfg, d / "animatic.ass", shot_labels=labels)
    jobcard.write_job_card(script, shots, cfg, d, slug, total)
    shotsheet.write(shotsheet.build(shots, cfg), script["title"], d)
    video.build_animatic(d, shots, cfg, "animatic.ass", "master.wav", total)

    print(f"\nDone: {d}")
    wps = len(words) / max(0.1, voice_dur)
    print(f"  duration: {total:.2f}s · {len(shots)} shots · {wps:.2f} words/s · loudness {report['lufs']:.1f} LUFS")
    if not report["music"]:
        print(f"  warning: no music found in assets/music/{script['music_mood']}/ (mixed without music)")
    if report["sfx_missing"]:
        print(f"  warning: missing sound effects {sorted(set(report['sfx_missing']))} (python run.py sfx-pack)")
    for w in warns_now:
        print("  warning:", w)
    print(f"  Animation: open shot_prompts.html, make the images and clips, then: python run.py assemble {slug}")


def cmd_new(args, cfg):
    if args.ideas:
        ideas = _load(Path(args.ideas))["ideas"]
        premise = ideas[args.pick - 1]
        premise_text = premise["premise"]
    elif args.premise:
        premise = premise_text = args.premise
    elif args.mock:
        premise = premise_text = story.MOCK_SCRIPT["premise"]
    else:
        sys.exit("Give --premise \"...\" or --ideas FILE --pick N")
    slug = f"{datetime.now():%Y%m%d}-{slugify(premise_text, 40)}"
    if args.mock:
        slug += "-mock"
    d = project_dir(slug)
    print(f"Project: {slug}")
    script = story.build_script(cfg, premise, d, args.mock)
    v = script["_validation"]
    print(f"  {v['words']} words · {len(script['beats'])} beats · title: {script['title']}")
    if v["errors"]:
        print("  The script still has errors; edit script.json, then: python run.py prep", slug)
        for e in v["errors"]:
            print("   -", e)
        return
    if not args.mock:
        story.add_to_history(script["premise"], slug)
    if args.script_only:
        print(f"Read {d / 'script.md'}; once it is approved: python run.py prep {slug}")
        return
    prep(slug, cfg, args.mock)


def cmd_prep(args, cfg):
    prep(args.slug, cfg, args.mock)


def cmd_shotsheet(args, cfg):
    d = project_dir(args.slug)
    path = shotsheet.write(shotsheet.build(_load(d / "shots.json"), cfg), _load(d / "script.json")["title"], d)
    print(f"Shot sheet: {path}")


def cmd_library(args, cfg):
    path = shotsheet.write_library(shotsheet.build_library(cfg))
    print(f"Prompts for the reference images: {path}")


def cmd_assemble(args, cfg):
    check_tools()
    d = project_dir(args.slug)
    print("  assembling the animation from clips/ and keyframes/...")
    for note in video.assemble(d, _load(d / "shots.json"), cfg):
        print("  ", note)
    print(f"Animation: {d / 'render.mp4'}\nNext step: python run.py final {args.slug}")


def cmd_final(args, cfg):
    check_tools()
    d = project_dir(args.slug)
    script = _load(d / "script.json")
    render = Path(args.render) if args.render else d / "render.mp4"
    if not render.exists():
        sys.exit(f"Can't find the animation: {render}. Run this first: python run.py assemble {args.slug}")
    if render.resolve() != (d / "render.mp4").resolve():
        shutil.copy2(render, d / "render.mp4")
    total = duration(d / "master.wav")
    issues = qa.check_render(d / "render.mp4", total, cfg)
    for i in issues:
        print("  render:", i)

    chunks = _load(d / "captions.json")
    captions.build_ass(chunks, cfg, d / "captions.ass")
    windows = timing.emphasis_windows(chunks)
    print("  assembling the final video...")
    video.build_final(d, "render.mp4", "master.wav", "captions.ass", cfg, total, windows)
    report = qa.check_final(d / "final.mp4", total, script, cfg)
    report["render_issues"] = issues
    _save(d / "qa_report.json", report)
    write_upload_sheet(d, script)
    print(f"\nQA: {'OK' if report['ok'] else 'PROBLEMS'} · {report['duration']}s · {report['lufs']} LUFS")
    for e in report["errors"]:
        print("  ERROR:", e)
    for w in report["warnings"]:
        print("  warning:", w)
    print(f"Video: {d / 'final.mp4'}\nTitle, description, comment: {d / 'upload.txt'}")


def write_upload_sheet(d: Path, script: dict) -> None:
    body = [
        "=== YOUTUBE SHORTS ===",
        f"Title: {script['title']}",
        "Description:",
        script["description"],
        "",
        f"Pinned comment: {script['pinned_comment']}",
        "Settings: Public · Audience (made for kids or not): your call, based on the real audience (see the plan) · "
        "Altered/synthetic content: NO (obviously fictional animation)",
        "",
        "=== TIKTOK ===",
        f"{script['title']} #roblox #animation #story #fyp",
        "",
        "=== INSTAGRAM / FACEBOOK REELS ===",
        f"{script['title']}\n\n{script['pinned_comment']}\n\n#roblox #robloxanimation #animation #story",
    ]
    (d / "upload.txt").write_text("\n".join(body) + "\n", encoding="utf-8")


# ----------------------------------------------------------------- extras
def cmd_voices(args, cfg):
    for v in voice.list_voices():
        print(f"{v['voice_id']}  {v['name']}  {v['labels']}")


def cmd_models(args, cfg):
    for m in voice.list_models():
        if m["tts"]:
            print(f"{m['model_id']}  ({m['name']})")


def cmd_sfx_pack(args, cfg):
    from factory.config import ASSETS
    (ASSETS / "sfx").mkdir(parents=True, exist_ok=True)
    for tag in cfg["library"]["sfx_tags"]:
        if audio.find_sfx(tag):
            continue
        prompt, dur = voice.SFX_PROMPTS.get(tag, (tag.replace("_", " "), 1.5))
        print(f"  generating {tag}...")
        voice.generate_sfx(prompt, ASSETS / "sfx" / f"{tag}.mp3", dur)
    target = cfg["audio"].get("sfx_target_lufs", -16)
    print(f"  levelling the volume to {target} LUFS...")
    for tag in cfg["library"]["sfx_tags"]:
        path = audio.find_sfx(tag)
        try:
            gain = audio.normalize_sfx(path, target) if path else 0.0
        except ValueError as e:
            print(f"    WARNING: {e}. Delete it and run sfx-pack again.")
            continue
        if gain:
            print(f"    {tag}: {gain:+.1f} dB")
    print("The effects are in assets/sfx/. Listen to them and replace any you don't like (then run sfx-pack again).")


def cmd_music_pack(args, cfg):
    from factory.config import ASSETS
    m = cfg["music"]
    for mood, desc in m["moods"].items():
        folder = ASSETS / "music" / mood
        folder.mkdir(parents=True, exist_ok=True)
        if audio.pick_music(mood, mood):
            continue  # this mood already has a track
        prompt = f"{desc} {m['style']}"
        print(f"  generating {mood} music...")
        voice.generate_music(prompt, folder / f"{mood}_01.mp3", m["length_s"])
        (folder / f"{mood}_01.prompt.txt").write_text(prompt, encoding="utf-8")  # proof of what was generated
    print("The music is in assets/music/<mood>/. Listen to it; delete what you don't like and run music-pack again.")


def cmd_selftest(args, cfg):
    """End-to-end test with no API: mock script + mock voice + fake keyframes/clips -> assemble -> final."""
    check_tools()
    print("== selftest: full pipeline with no API ==")
    ns = argparse.Namespace(ideas=None, premise=None, pick=1, mock=True, script_only=False)
    cmd_new(ns, cfg)
    slug = sorted(p.name for p in PROJECTS.iterdir() if p.is_dir() and p.name.endswith("-mock"))[-1]
    d = PROJECTS / slug
    # fake animation: a still for every shot, plus a moving clip for odd shots at 24 fps and 720x1280
    # (wrong on purpose, so the test also proves that assemble fixes size/fps and falls back to stills)
    (d / "keyframes").mkdir(exist_ok=True)
    (d / "clips").mkdir(exist_ok=True)
    for s in _load(d / "shots.json"):
        n = f"shot_{s['shot']:02d}"
        run(["ffmpeg", "-y", "-hide_banner", "-f", "lavfi", "-i", "testsrc2=s=720x1280", "-frames:v", "1",
             f"keyframes/{n}.png"], cwd=d)
        if s["shot"] % 2:
            run(["ffmpeg", "-y", "-hide_banner", "-f", "lavfi", "-i", "testsrc2=s=720x1280:r=24:d=4",
                 "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", f"clips/{n}.mp4"], cwd=d)
    cmd_assemble(argparse.Namespace(slug=slug), cfg)
    cmd_final(argparse.Namespace(slug=slug, render=None), cfg)
    rep = _load(d / "qa_report.json")
    print("\nSELFTEST", "PASSED" if rep["ok"] else "FAILED")
    sys.exit(0 if rep["ok"] else 1)


def main():
    load_env()
    cfg = load_config()
    p = argparse.ArgumentParser(description="Shorts Factory")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("ideas"); s.add_argument("--n", type=int); s.add_argument("--theme")
    s.add_argument("--mock", action="store_true"); s.set_defaults(fn=cmd_ideas)

    s = sub.add_parser("new"); s.add_argument("--premise"); s.add_argument("--ideas")
    s.add_argument("--pick", type=int, default=1); s.add_argument("--mock", action="store_true")
    s.add_argument("--script-only", action="store_true", help="only the script, no voice/animatic")
    s.set_defaults(fn=cmd_new)

    s = sub.add_parser("prep"); s.add_argument("slug"); s.add_argument("--mock", action="store_true")
    s.set_defaults(fn=cmd_prep)

    s = sub.add_parser("final"); s.add_argument("slug"); s.add_argument("--render")
    s.set_defaults(fn=cmd_final)

    s = sub.add_parser("shotsheet"); s.add_argument("slug"); s.set_defaults(fn=cmd_shotsheet)
    s = sub.add_parser("assemble"); s.add_argument("slug"); s.set_defaults(fn=cmd_assemble)

    for name, fn in (("voices", cmd_voices), ("models", cmd_models), ("sfx-pack", cmd_sfx_pack),
                     ("music-pack", cmd_music_pack), ("library", cmd_library), ("selftest", cmd_selftest)):
        sub.add_parser(name).set_defaults(fn=fn)

    args = p.parse_args()
    args.fn(args, cfg)


if __name__ == "__main__":
    main()
