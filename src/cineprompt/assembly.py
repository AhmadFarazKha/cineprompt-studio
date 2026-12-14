"""Assembly helpers: subtitles (SRT) and the ffmpeg final-cut command."""
from __future__ import annotations

from .director import FilmPlan


def _ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(plan: FilmPlan) -> str:
    """SRT subtitles from shot dialogue (falls back to beat titles)."""
    blocks, t = [], 0.0
    for i, shot in enumerate(plan.shots, 1):
        text = shot.dialogue.strip() or f"[{shot.beat}]"
        blocks.append(f"{i}\n{_ts(t)} --> {_ts(t + shot.duration_s)}\n{text}\n")
        t += shot.duration_s
    return "\n".join(blocks)


def ffmpeg_command(clip_files: list, output: str = "final_movie.mp4",
                   audio_file: str = "", subtitle_file: str = "") -> list:
    """ffmpeg argv that concatenates rendered shot clips into the final cut.

    Clips must share codec/resolution/fps (the export preset guarantees this
    when every shot was rendered with the same preset).
    """
    if not clip_files:
        raise ValueError("at least one clip is required")
    cmd = ["ffmpeg", "-y"]
    for clip in clip_files:
        cmd += ["-i", clip]
    n = len(clip_files)
    filt = "".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]"
    if subtitle_file:
        filt += f";[v]subtitles={subtitle_file}[vout]"
        vlabel = "[vout]"
    else:
        vlabel = "[v]"
    cmd += ["-filter_complex", filt, "-map", vlabel]
    if audio_file:
        cmd += ["-i", audio_file, "-map", f"{n}:a", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", output]
    return cmd
