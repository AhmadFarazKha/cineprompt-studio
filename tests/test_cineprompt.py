import json

import pytest

from cineprompt.assembly import build_srt, ffmpeg_command
from cineprompt.backends import job_manifest, shot_payload
from cineprompt.cli import main
from cineprompt.director import detect_genre, plan_film

PROMPT = "a young robot learns to paint in a futuristic city in 2050"


def test_genre_detection():
    assert detect_genre(PROMPT) == "sci-fi"
    assert detect_genre("a haunted dark house with a ghost") == "horror"
    assert detect_genre("a quiet walk") == "cinematic"


def test_plan_structure():
    plan = plan_film(PROMPT, num_shots=6, shot_seconds=5)
    assert len(plan.shots) == 6
    assert plan.total_duration_s == 30.0
    assert plan.shots[0].beat == "Establishing"
    assert all("character consistency" in s.visual_prompt for s in plan.shots)
    assert plan.to_dict()["export"]["aspect"] == "16:9"


def test_plan_is_deterministic():
    assert plan_film(PROMPT).seed == plan_film(PROMPT).seed


def test_plan_rejects_bad_input():
    with pytest.raises(ValueError):
        plan_film("   ")
    with pytest.raises(ValueError):
        plan_film(PROMPT, preset="imax")
    with pytest.raises(ValueError):
        plan_film(PROMPT, num_shots=99)


def test_reels_preset_is_vertical():
    plan = plan_film(PROMPT, preset="reels")
    exp = plan.to_dict()["export"]
    assert exp["height"] > exp["width"] and exp["aspect"] == "9:16"


def test_wan_payload_shape():
    plan = plan_film(PROMPT)
    payload = shot_payload(plan, plan.shots[0], "wan2.2")
    wi = payload["workflow_inputs"]
    assert payload["route"] == "comfyui"
    assert wi["frames"] == 24 * 5 and wi["seed"] == plan.seed + 1
    assert "watermark" in wi["negative_prompt"]


def test_hosted_payload_shape():
    plan = plan_film(PROMPT, preset="reels")
    payload = shot_payload(plan, plan.shots[0], "hosted")
    assert payload["request_body"]["aspect_ratio"] == "9:16"
    assert payload["request_body"]["generate_audio"] is True


def test_job_manifest_covers_every_shot():
    plan = plan_film(PROMPT, num_shots=4)
    manifest = job_manifest(plan, "ltx")
    assert len(manifest["jobs"]) == 4
    assert manifest["min_vram_gb"] == 16
    json.dumps(manifest)  # must be JSON-serialisable


def test_unknown_backend_rejected():
    with pytest.raises(ValueError):
        job_manifest(plan_film(PROMPT), "magic")


def test_srt_timing():
    plan = plan_film(PROMPT, num_shots=2, shot_seconds=5)
    plan.shots[0].dialogue = "I want to paint the sky."
    srt = build_srt(plan)
    assert "00:00:00,000 --> 00:00:05,000" in srt
    assert "00:00:05,000 --> 00:00:10,000" in srt
    assert "I want to paint the sky." in srt


def test_ffmpeg_command():
    cmd = ffmpeg_command(["a.mp4", "b.mp4"], "out.mp4", "music.mp3", "subs.srt")
    joined = " ".join(cmd)
    assert "concat=n=2" in joined and "subtitles=subs.srt" in joined
    assert cmd[-1] == "out.mp4"
    with pytest.raises(ValueError):
        ffmpeg_command([])


def test_cli_plan_and_jobs(capsys):
    assert main(["plan", PROMPT, "--shots", "3"]) == 0
    plan = json.loads(capsys.readouterr().out)
    assert len(plan["shots"]) == 3
    assert main(["jobs", PROMPT, "--backend", "wan2.2"]) == 0
    assert json.loads(capsys.readouterr().out)["backend"] == "wan2.2"
    assert main(["backends"]) == 0
