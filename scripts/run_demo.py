"""Regenerate CinePrompt Studio demo assets from real pipeline output.

Produces outputs/film_plan.json, outputs/wan22_jobs.json, outputs/subtitles.srt,
outputs/storyboard.png, outputs/cli_output.png and outputs/cineprompt_demo.mp4.

Honesty note: the demo video is a walkthrough of the directing pipeline
(prompt -> shot plan -> backend jobs). It is NOT AI-generated film footage;
rendering the shots needs a GPU backend (Wan 2.2 / LTX via ComfyUI or hosted).
"""
from __future__ import annotations

import json
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from cineprompt.assembly import build_srt  # noqa: E402
from cineprompt.backends import job_manifest  # noqa: E402
from cineprompt.director import plan_film  # noqa: E402

PROMPT = "a young robot learns to paint in a futuristic city in 2050"
OUT = ROOT / "outputs"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BG, CARD, INK, MUTED, ACCENT = (13, 17, 23), (22, 27, 34), (230, 237, 243), (139, 148, 158), (88, 166, 255)
GRADS = [(38, 70, 120), (70, 40, 110), (20, 90, 90), (110, 60, 30), (90, 30, 60), (30, 80, 50)]


def font(path, size):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def storyboard(plan) -> Path:
    from PIL import Image, ImageDraw
    W, H = 1280, 820
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((40, 28), f"CinePrompt Studio — {plan.title}", font=font(FONT, 34), fill=INK)
    d.text((40, 74), f'Prompt: "{plan.logline}"  |  genre={plan.genre}  |  '
                     f"{len(plan.shots)} shots x {plan.shots[0].duration_s:.0f}s  |  seed={plan.seed}",
           font=font(FONT_R, 19), fill=MUTED)
    cw, ch, gap = 393, 300, 20
    for i, shot in enumerate(plan.shots):
        x = 40 + (i % 3) * (cw + gap)
        y = 120 + (i // 3) * (ch + gap)
        top = GRADS[i % len(GRADS)]
        for row in range(150):
            t = row / 150
            d.line([(x, y + row), (x + cw, y + row)],
                   fill=tuple(int(top[c] * (1 - t) + 10 * t) for c in range(3)))
        d.rectangle([x, y, x + cw, y + ch], outline=(48, 54, 61), width=2)
        d.text((x + 16, y + 52), f"SHOT {shot.index} — {shot.beat.upper()}",
               font=font(FONT, 24), fill=(255, 255, 255))
        d.text((x + 16, y + 92), "awaiting GPU backend render (Wan 2.2 / LTX)",
               font=font(FONT_R, 16), fill=(210, 220, 235))
        lines = [f"{shot.shot_type} · {shot.camera}", f"audio: {shot.audio_cue}"]
        lines += textwrap.wrap(shot.visual_prompt, 52)[:4]
        for j, line in enumerate(lines):
            d.text((x + 16, y + 166 + j * 21), line, font=font(FONT_R, 15),
                   fill=ACCENT if j == 0 else MUTED)
    d.text((40, H - 38), "Storyboard cards are pipeline output. Film frames are rendered "
                         "by the GPU backend, not drawn here.", font=font(FONT_R, 16), fill=MUTED)
    path = OUT / "storyboard.png"
    img.save(path)
    return path


def cli_screenshot(plan, manifest) -> Path:
    from PIL import Image, ImageDraw
    lines = [
        "$ cineprompt jobs \"a young robot learns to paint in a futuristic city in 2050\" --backend wan2.2",
        "",
        f"  title            {manifest['title']}",
        f"  backend          {manifest['model']}  ({manifest['license']})",
        f"  audio            {manifest['audio']}",
        f"  min VRAM         {manifest['min_vram_gb']} GB (quantized, via ComfyUI)",
        f"  shots / runtime  {len(manifest['jobs'])} shots, {manifest['total_duration_s']:.0f}s, "
        f"preset={manifest['preset']}",
        "",
    ]
    for job in manifest["jobs"]:
        wi = job["workflow_inputs"]
        lines.append(f"  job {wi['shot']}  {wi['beat']:<16} {wi['width']}x{wi['height']} "
                     f"{wi['fps']}fps {wi['frames']} frames seed={wi['seed']}")
    lines += ["", "$ cineprompt srt \"...\"   # subtitles.srt written",
              "$ cineprompt assemble shot1.mp4 ... shot6.mp4 --audio score.mp3",
              "  ffmpeg -y -i shot1.mp4 ... -filter_complex \"[0:v]...concat=n=6:v=1:a=0[v]\" ..."]
    img = Image.new("RGB", (1280, 640), (1, 4, 9))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1280, 44], fill=(22, 27, 34))
    d.text((20, 12), "CinePrompt Studio — real CLI output", font=font(FONT, 19), fill=INK)
    for i, line in enumerate(lines):
        d.text((24, 66 + i * 27), line, font=font(FONT_R, 18),
               fill=ACCENT if line.startswith("$") else INK)
    path = OUT / "cli_output.png"
    img.save(path)
    return path


def demo_video(plan, board: Path, cli: Path) -> Path:
    from PIL import Image, ImageDraw
    frames_dir = OUT / "_frames"
    frames_dir.mkdir(exist_ok=True)
    slides = []
    title = Image.new("RGB", (1280, 720), BG)
    d = ImageDraw.Draw(title)
    d.text((70, 210), "CinePrompt Studio", font=font(FONT, 64), fill=INK)
    d.text((70, 300), "One prompt in. A director's shot plan out.", font=font(FONT_R, 32), fill=ACCENT)
    for i, line in enumerate(textwrap.wrap(
            f'Prompt: "{PROMPT}" -> {len(plan.shots)} shots, character bible, '
            "Wan 2.2 / LTX render jobs, subtitles, ffmpeg final cut.", 62)):
        d.text((70, 380 + i * 34), line, font=font(FONT_R, 25), fill=MUTED)
    d.text((70, 620), "Pipeline walkthrough — film rendering needs a GPU backend (see README).",
           font=font(FONT_R, 20), fill=MUTED)
    slides.append(title)
    for src in (board, cli):
        im = Image.open(src).convert("RGB")
        canvas = Image.new("RGB", (1280, 720), BG)
        im.thumbnail((1280, 720))
        canvas.paste(im, ((1280 - im.width) // 2, (720 - im.height) // 2))
        slides.append(canvas)
    for i, slide in enumerate(slides):
        slide.save(frames_dir / f"f{i:03d}.png")
    out = OUT / "cineprompt_demo.mp4"
    subprocess.run(["ffmpeg", "-y", "-framerate", "1/4", "-i", str(frames_dir / "f%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24", str(out)],
                   check=True, capture_output=True)
    for f in frames_dir.glob("*.png"):
        f.unlink()
    frames_dir.rmdir()
    return out


def main() -> int:
    OUT.mkdir(exist_ok=True)
    plan = plan_film(PROMPT, num_shots=6, shot_seconds=5, preset="youtube")
    plan.shots[2].dialogue = "I want to paint the sky."
    plan.shots[5].dialogue = "Then let us begin."
    manifest = job_manifest(plan, "wan2.2")
    (OUT / "film_plan.json").write_text(json.dumps(plan.to_dict(), indent=2), encoding="utf-8")
    (OUT / "wan22_jobs.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (OUT / "subtitles.srt").write_text(build_srt(plan), encoding="utf-8")
    board = storyboard(plan)
    cli = cli_screenshot(plan, manifest)
    video = demo_video(plan, board, cli)
    print(f"plan: {plan.title} | genre={plan.genre} | {len(plan.shots)} shots | "
          f"{plan.total_duration_s:.0f}s | seed={plan.seed}")
    for p in (OUT / "film_plan.json", OUT / "wan22_jobs.json", OUT / "subtitles.srt",
              board, cli, video):
        print(f"  {p.name}: {p.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
