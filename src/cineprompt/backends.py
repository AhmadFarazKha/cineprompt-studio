"""Backend payload builders for open text-to-video models.

CinePrompt Studio is the directing/orchestration layer. Actual frame
generation happens in a GPU backend: Wan 2.2 or LTX through ComfyUI, or any
hosted text-to-video REST API. These builders emit the exact payloads those
backends consume, so a plan can be rendered without rewriting prompts.
"""
from __future__ import annotations

from .director import EXPORT_PRESETS, NEGATIVE_PROMPT, FilmPlan

BACKENDS = {
    "wan2.2": {"name": "Wan 2.2 (Alibaba)", "license": "Apache-2.0",
               "audio": "silent — add dialogue/music in assembly",
               "min_vram_gb": 8, "route": "ComfyUI"},
    "ltx": {"name": "LTX (Lightricks)", "license": "LTX license (free under $10M revenue)",
            "audio": "synchronized audio + video in one pass",
            "min_vram_gb": 16, "route": "ComfyUI"},
    "comfyui": {"name": "Generic ComfyUI workflow", "license": "depends on model",
                "audio": "depends on model", "min_vram_gb": 8, "route": "ComfyUI"},
    "hosted": {"name": "Hosted text-to-video API", "license": "provider terms",
               "audio": "provider dependent", "min_vram_gb": 0, "route": "REST"},
}


def backend_info(backend: str) -> dict:
    if backend not in BACKENDS:
        raise ValueError(f"unknown backend {backend!r}; choose from {sorted(BACKENDS)}")
    return BACKENDS[backend]


def shot_payload(plan: FilmPlan, shot, backend: str) -> dict:
    """One render job for one shot, in the backend's expected shape."""
    info = backend_info(backend)
    exp = EXPORT_PRESETS[plan.preset]
    base = {"prompt": shot.visual_prompt, "negative_prompt": NEGATIVE_PROMPT,
            "seed": plan.seed + shot.index, "width": exp["width"],
            "height": exp["height"], "fps": exp["fps"],
            "duration_s": shot.duration_s, "shot": shot.index, "beat": shot.beat}
    if backend in ("wan2.2", "ltx", "comfyui"):
        return {"backend": backend, "route": "comfyui", "model": info["name"],
                "workflow_inputs": {**base,
                                    "frames": int(exp["fps"] * shot.duration_s),
                                    "cfg": 6.0, "steps": 30,
                                    "sampler": "euler", "scheduler": "simple"}}
    return {"backend": backend, "route": "rest", "model": info["name"],
            "request_body": {**base, "aspect_ratio": exp["aspect"],
                             "generate_audio": True}}


def job_manifest(plan: FilmPlan, backend: str) -> dict:
    """Full render queue for a film plan, ready to submit shot by shot."""
    info = backend_info(backend)
    return {"title": plan.title, "backend": backend, "model": info["name"],
            "license": info["license"], "audio": info["audio"],
            "min_vram_gb": info["min_vram_gb"], "preset": plan.preset,
            "total_duration_s": plan.total_duration_s,
            "jobs": [shot_payload(plan, s, backend) for s in plan.shots]}
