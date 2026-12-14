"""Director engine: turn one prompt into a structured multi-shot film plan.

Rule-based and fully offline. It detects genre/style cues, builds a character
consistency bible, and expands the idea into shots with camera, lighting and
per-shot generation prompts that a text-to-video backend (Wan 2.2, LTX,
ComfyUI, hosted API) can render. It does NOT generate video itself.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field

GENRE_CUES = {
    "sci-fi": ["robot", "spaceship", "future", "2050", "cyber", "alien", "ai "],
    "horror": ["horror", "haunted", "ghost", "dark house", "scary", "monster"],
    "romance": ["love", "wedding", "couple", "romantic"],
    "action": ["chase", "explosion", "fight", "race", "heist"],
    "drama": ["rejected", "struggle", "family", "dream", "success", "poor"],
    "nature": ["forest", "ocean", "mountain", "river", "wildlife"],
}
GENRE_STYLE = {
    "sci-fi": ("neon teal and amber, volumetric haze", "anamorphic lens, shallow depth of field"),
    "horror": ("low-key chiaroscuro, cold blue shadows", "slow push-in, unsettling stillness"),
    "romance": ("golden-hour warmth, soft diffusion", "gentle tracking shot, 85mm portrait lens"),
    "action": ("high-contrast daylight, saturated colour", "dynamic handheld, whip pans"),
    "drama": ("natural window light, muted earthy palette", "steady tripod, intimate close-ups"),
    "nature": ("crisp natural light, rich greens", "aerial drone glide, wide establishing shots"),
    "cinematic": ("balanced cinematic grade, soft shadows", "smooth dolly movement, 35mm lens"),
}
SHOT_BEATS = [
    ("Establishing", "wide shot", "slow aerial dolly-in"),
    ("Introduction", "medium shot", "gentle tracking shot"),
    ("Inciting moment", "close-up", "slow push-in"),
    ("Escalation", "medium close-up", "handheld follow"),
    ("Climax", "dynamic wide shot", "crane rise"),
    ("Resolution", "wide shot", "slow pull-back"),
]
EXPORT_PRESETS = {
    "youtube": {"width": 1920, "height": 1080, "fps": 24, "aspect": "16:9"},
    "reels": {"width": 1080, "height": 1920, "fps": 30, "aspect": "9:16"},
    "linkedin": {"width": 1920, "height": 1080, "fps": 24, "aspect": "16:9"},
    "square": {"width": 1080, "height": 1080, "fps": 24, "aspect": "1:1"},
}
NEGATIVE_PROMPT = ("blurry, deformed hands, extra fingers, watermark, text overlay, "
                   "low quality, distorted face, morphing, flicker")


@dataclass
class Shot:
    index: int
    beat: str
    shot_type: str
    camera: str
    duration_s: float
    visual_prompt: str
    dialogue: str = ""
    audio_cue: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FilmPlan:
    title: str
    logline: str
    genre: str
    style: str
    lens_language: str
    character_bible: str
    seed: int
    preset: str
    shots: list = field(default_factory=list)

    @property
    def total_duration_s(self) -> float:
        return round(sum(s.duration_s for s in self.shots), 1)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["total_duration_s"] = self.total_duration_s
        d["export"] = EXPORT_PRESETS[self.preset]
        d["negative_prompt"] = NEGATIVE_PROMPT
        return d


def detect_genre(prompt: str) -> str:
    text = f" {prompt.lower()} "
    best, best_hits = "cinematic", 0
    for genre, cues in GENRE_CUES.items():
        hits = sum(1 for c in cues if c in text)
        if hits > best_hits:
            best, best_hits = genre, hits
    return best


def make_title(prompt: str) -> str:
    words = re.findall(r"[A-Za-z0-9']+", prompt)
    stop = {"a", "an", "the", "in", "on", "of", "to", "and", "with", "who", "that"}
    picked = [w for w in words if w.lower() not in stop][:5]
    return " ".join(w.capitalize() for w in picked) or "Untitled Film"


def plan_film(prompt: str, num_shots: int = 6, shot_seconds: float = 5.0,
              preset: str = "youtube", character: str = "") -> FilmPlan:
    if not prompt.strip():
        raise ValueError("prompt must not be empty")
    if preset not in EXPORT_PRESETS:
        raise ValueError(f"unknown preset {preset!r}; choose from {sorted(EXPORT_PRESETS)}")
    if not 1 <= num_shots <= 24:
        raise ValueError("num_shots must be between 1 and 24")
    genre = detect_genre(prompt)
    style, lens = GENRE_STYLE[genre]
    bible = character.strip() or (
        "Same lead character in every shot: consistent face, hairstyle, outfit "
        "and colour palette; do not redesign the character between shots.")
    seed = int(hashlib.sha256(prompt.encode()).hexdigest()[:8], 16) % 2_147_483_647
    shots = []
    for i in range(num_shots):
        beat, shot_type, camera = SHOT_BEATS[i % len(SHOT_BEATS)]
        visual = (f"{shot_type} of {prompt.strip()}, {beat.lower()} beat, {camera}, "
                  f"{style}, {lens}, photorealistic, cinematic motion, "
                  f"character consistency: {bible}")
        shots.append(Shot(index=i + 1, beat=beat, shot_type=shot_type, camera=camera,
                          duration_s=float(shot_seconds), visual_prompt=visual,
                          audio_cue=f"{genre} score swell" if beat in ("Climax", "Resolution")
                          else "ambient sound design"))
    return FilmPlan(title=make_title(prompt), logline=prompt.strip(), genre=genre,
                    style=style, lens_language=lens, character_bible=bible,
                    seed=seed, preset=preset, shots=shots)
