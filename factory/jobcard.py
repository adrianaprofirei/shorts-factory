"""Job card for the animator: everything needed to animate without asking questions."""
from __future__ import annotations

import csv
import json
from pathlib import Path


def build_shots(script: dict, timings: list[dict], chunks: list[dict]) -> list[dict]:
    shots = []
    for t in timings:
        b = script["beats"][t["beat"]]
        emph_times = [ch["start"] for ch in chunks if ch["beat"] == t["beat"]
                      and any(w["emphasis"] for w in ch["words"])]
        shots.append({
            "shot": t["beat"] + 1,
            "start": t["start"],
            "end": t["end"],
            "duration": t["duration"],
            "role": b["role"],
            "narration": b["narration"],
            "set": b["shot"]["set"],
            "lighting": b["shot"]["lighting"],
            "cast": b["shot"]["cast"],
            "expression": b["shot"]["expression"],
            "camera": b["shot"]["camera"],
            "action": b["shot"]["action"],
            "vfx": b["shot"]["vfx"],
            "emphasis_at": round(emph_times[0], 2) if emph_times else None,
        })
    return shots


def fmt_time(t: float) -> str:
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:05.2f}"


def write_job_card(script: dict, shots: list[dict], cfg: dict, out_dir: Path, slug: str,
                   audio_duration: float) -> Path:
    v = cfg["video"]
    sets = sorted({s["set"] for s in shots})
    cast = sorted({c for s in shots for c in s["cast"]})
    lines = [
        f"# Job: {script['title']}",
        "",
        f"- Job code: `{slug}`",
        f"- Exact duration: **{audio_duration:.2f} s** (equal to master.wav)",
        f"- Shots: {len(shots)}",
        f"- Sets: {', '.join(sets)}",
        f"- Characters: {', '.join(cast)}",
        "",
        "## Files you receive",
        "- `master.wav`: the final audio (voice + music + effects). You animate exactly to it.",
        "- `animatic.mp4`: the timing reference: every shot, with its text on screen.",
        "- `shots.csv`: the same shot list, for importing into a spreadsheet.",
        "",
        "## What you deliver",
        f"- A single video file, **{v['width']}x{v['height']}** (vertical), **{v['fps']} fps**, "
        "H.264 or ProRes, high bitrate (at least 20 Mbps).",
        f"- Exactly {audio_duration:.2f} s long, the first frame in sync with the start of master.wav.",
        "- NO captions, text, logo, watermark or music: we add those automatically.",
        "- You can deliver with or without sound; we use master.wav.",
        "- No black frames at the start or at the end.",
        "",
        "## Picture rules",
        "- Faces and the important action in the middle of the screen, between 15% and 75% of the height.",
        "- The band from 25% to 40% of the height (from the top) holds the captions: don't put details that must be read there.",
        "- The bottom (last 20%) and the right edge (last 12%) are covered by the app's buttons.",
        "- Change the angle on every shot; move the camera slightly in every shot (push-in, pan, tracking).",
        "- Words marked in red (the 'Red at' column) get a clear visual moment at exactly that time.",
        "",
        "## Shot list",
        "",
        "| # | Time | Duration | Narration | Set / lighting | Camera | Characters (hero's expression) | Action | VFX | Red at |",
        "|---|------|----------|-----------|----------------|--------|--------------------------------|--------|-----|--------|",
    ]
    for s in shots:
        emph = fmt_time(s["emphasis_at"]) if s["emphasis_at"] is not None else ""
        lines.append(
            f"| {s['shot']} | {fmt_time(s['start'])}-{fmt_time(s['end'])} | {s['duration']:.2f}s | "
            f"{s['narration']} | {s['set']} / {s['lighting']} | {s['camera']} | "
            f"{', '.join(s['cast'])} ({s['expression']}) | {s['action']} | {s['vfx']} | {emph} |"
        )
    lines += ["", "## Full narration", "", " ".join(b["narration"] for b in script["beats"]), ""]
    path = out_dir / "job_card.md"
    path.write_text("\n".join(lines), encoding="utf-8")

    with open(out_dir / "shots.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(shots[0].keys()))
        w.writeheader()
        for s in shots:
            w.writerow({**s, "cast": ", ".join(s["cast"])})
    (out_dir / "shots.json").write_text(json.dumps(shots, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
