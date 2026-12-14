# CinePrompt Studio — Prompt-to-Movie Pipeline for Open Video Models

**One prompt in. A director's shot plan out** — multi-shot film structure,
character consistency, camera and lighting language, ready-to-render jobs for
open text-to-video models (**Wan 2.2**, **LTX** via **ComfyUI**, or a hosted
API), subtitles, and the ffmpeg final-cut command.

Built by **Ahmad Faraz Khan** (AI Engineer — Generative AI, Computer Vision,
Machine Learning). This is the flagship of a daily build-in-public series of
AI video-generation tools.

![Storyboard output](outputs/storyboard.png)

## Why this exists

Text-to-video models render one clip at a time. A *film* needs more: a beat
structure, the same character in every shot, consistent style and lens
language, per-shot seeds, export presets (YouTube 16:9, Reels/TikTok 9:16),
dialogue timing, and assembly. CinePrompt Studio is that directing layer. It
is deliberately honest about the split:

- **This repo** does the directing/orchestration in pure Python (zero
  dependencies, runs anywhere, fully tested).
- **A GPU backend** renders the actual frames: Wan 2.2 (Apache-2.0, silent,
  ~8 GB VRAM quantized) or LTX (synchronized audio + video, ~16 GB+ VRAM)
  through ComfyUI, or any hosted text-to-video API. No moving stills are
  passed off as generated video — the demo below is labeled a pipeline
  walkthrough, and storyboard cards say "awaiting GPU backend render".

## Demo (real pipeline output)

Prompt: `"a young robot learns to paint in a futuristic city in 2050"`

- Genre detected: `sci-fi` → neon teal/amber grade, anamorphic lens language
- 6 shots × 5 s = 30 s film, deterministic seed `800630221`
- Beats: Establishing → Introduction → Inciting moment → Escalation → Climax → Resolution
- Outputs: [`outputs/film_plan.json`](outputs/film_plan.json),
  [`outputs/wan22_jobs.json`](outputs/wan22_jobs.json) (1920×1080, 24 fps,
  120 frames/shot), [`outputs/subtitles.srt`](outputs/subtitles.srt)

![CLI output](outputs/cli_output.png)

Demo video (12 s pipeline walkthrough): [`outputs/cineprompt_demo.mp4`](outputs/cineprompt_demo.mp4)

## Architecture

```mermaid
flowchart LR
    A[Prompt] --> B[Director engine<br/>genre, style, character bible]
    B --> C[Shot plan<br/>beats, camera, lighting, seeds]
    C --> D[Backend jobs<br/>Wan 2.2 / LTX / ComfyUI / hosted]
    D --> E[GPU rendering<br/>your GPU or hosted API]
    C --> F[Subtitles SRT]
    E --> G[ffmpeg final cut<br/>concat + audio + subtitles]
    F --> G
```

## Quick start

### Windows (PowerShell)

```powershell
git clone https://github.com/AhmadFarazKha/cineprompt-studio.git
cd cineprompt-studio
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
cineprompt plan "a young robot learns to paint in a futuristic city in 2050"
cineprompt jobs "a young robot learns to paint in a futuristic city in 2050" --backend wan2.2 --out jobs.json
cineprompt srt "a young robot learns to paint in a futuristic city in 2050" --out subtitles.srt
```

### Linux / macOS

```bash
git clone https://github.com/AhmadFarazKha/cineprompt-studio.git
cd cineprompt-studio
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cineprompt plan "a haunted dark house where the lights whisper" --preset reels
cineprompt backends
python scripts/run_demo.py   # regenerates outputs/ (needs Pillow + ffmpeg)
```

No install? `PYTHONPATH=src python -m cineprompt plan "..."` works too —
the core is standard-library only.

## Usage

| Command | What it does |
|---|---|
| `cineprompt plan "<prompt>" [--shots 6] [--preset youtube\|reels\|linkedin\|square] [--character "..."]` | Structured film plan as JSON |
| `cineprompt jobs "<prompt>" --backend wan2.2\|ltx\|comfyui\|hosted` | Render-job manifest for the backend |
| `cineprompt srt "<prompt>"` | Subtitle file timed to the shots |
| `cineprompt assemble shot1.mp4 ... --audio score.mp3 --subtitles subs.srt` | Prints the ffmpeg final-cut command |
| `cineprompt backends` | Backend models, licenses, VRAM, audio support |

Rendering: submit each job in `wan22_jobs.json` to your ComfyUI Wan 2.2 /
LTX workflow (prompt, negative prompt, seed, resolution, frames, cfg, steps
are all in `workflow_inputs`), save clips as `shot1.mp4` … `shot6.mp4`, then
run the printed ffmpeg command.

## Tests

```bash
pip install pytest
python -m pytest tests -q   # 12 passed
```

Coverage: genre detection, plan structure/determinism, preset geometry,
Wan/LTX/hosted payload shapes, SRT timing, ffmpeg command, CLI end-to-end.

## Limitations (honest)

- CinePrompt Studio does not render video itself; without a GPU backend or
  hosted API you get plans and jobs, not footage. That is the design, stated
  plainly rather than hidden behind a slideshow.
- The director engine is rule-based (offline, deterministic). An LLM
  screenwriter module is on the roadmap; rules keep v0.1 free and testable.
- Character consistency is enforced via prompt bible + per-shot seeds;
  true identity locking needs backend features (reference image / LoRA).
- Wan 2.2 is silent — dialogue/music are added at assembly. LTX generates
  synchronized audio but needs more VRAM.

## Roadmap

- ComfyUI API client: submit jobs and poll renders directly
- LLM screenwriter (local Ollama / hosted) for dialogue-rich scripts
- Reference-image character locking, voiceover + music generation hooks
- Web UI with job queue and gallery; vertical-first export presets

## Credits & licenses

- This code: MIT (see `LICENSE`), © 2026 Ahmad Faraz Khan.
- Wan 2.2 © Alibaba, Apache-2.0. LTX © Lightricks, LTX license (free under
  $10M annual revenue). ComfyUI © its contributors, GPL-3.0. Model weights
  are never committed to this repo; download them from their official sources
  and follow their licenses.
- Keywords: Generative AI, Text-to-Video, Diffusion Models, Wan 2.2, LTX,
  ComfyUI, Prompt Engineering, Python, AI Video Generation, Filmmaking AI.
