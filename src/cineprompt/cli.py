"""CinePrompt Studio CLI: plan a film, emit backend jobs, subtitles, assembly."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .assembly import build_srt, ffmpeg_command
from .backends import BACKENDS, job_manifest
from .director import EXPORT_PRESETS, plan_film


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="cineprompt",
                                description="Prompt-to-movie pipeline for open video models")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_plan_args(sp):
        sp.add_argument("prompt")
        sp.add_argument("--shots", type=int, default=6)
        sp.add_argument("--shot-seconds", type=float, default=5.0)
        sp.add_argument("--preset", default="youtube", choices=sorted(EXPORT_PRESETS))
        sp.add_argument("--character", default="", help="character consistency bible")
        sp.add_argument("--out", default="", help="write JSON to this file")

    add_plan_args(sub.add_parser("plan", help="prompt -> structured film plan (JSON)"))
    sp = sub.add_parser("jobs", help="prompt -> backend render-job manifest (JSON)")
    add_plan_args(sp)
    sp.add_argument("--backend", default="wan2.2", choices=sorted(BACKENDS))
    sp = sub.add_parser("srt", help="prompt -> subtitle file (SRT)")
    add_plan_args(sp)
    sp = sub.add_parser("assemble", help="print ffmpeg final-cut command for rendered clips")
    sp.add_argument("clips", nargs="+")
    sp.add_argument("--output", default="final_movie.mp4")
    sp.add_argument("--audio", default="")
    sp.add_argument("--subtitles", default="")
    sub.add_parser("backends", help="list supported generation backends")

    args = p.parse_args(argv)
    if args.cmd == "backends":
        print(json.dumps(BACKENDS, indent=2))
        return 0
    if args.cmd == "assemble":
        print(" ".join(ffmpeg_command(args.clips, args.output, args.audio, args.subtitles)))
        return 0
    plan = plan_film(args.prompt, args.shots, args.shot_seconds, args.preset, args.character)
    if args.cmd == "plan":
        text = json.dumps(plan.to_dict(), indent=2)
    elif args.cmd == "jobs":
        text = json.dumps(job_manifest(plan, args.backend), indent=2)
    else:
        text = build_srt(plan)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Wrote {args.out}  ({plan.title!r}, {len(plan.shots)} shots, "
              f"{plan.total_duration_s}s, genre={plan.genre})")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
