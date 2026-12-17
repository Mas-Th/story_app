"""One local writer, atomic outputs and content-based recovery."""

import argparse
import fcntl
import json
import math
import sys
from contextlib import ExitStack
from functools import partial
from importlib.metadata import version
from pathlib import Path

from checkpoint import Checkpoint, digest, write
from contracts_v1 import Job, Motion, Shot, Timeline
from speech import local_service, request_audio, samples
from video import FRONT, render

ROOT = FRONT.parent
ART = ROOT / "04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh"
CONVERT = ROOT / "05_chuyen_doi_hinh_anh_va_kiem_tra"
PRESETS = ROOT / "06_thu_vien_chuyen_dong/presets.json"
sys.path.extend([str(ART), str(CONVERT)])
import images
import resources


def prepare(job, state, folder, stack):
    motions = {
        k: Motion.model_validate(v) for k, v in json.loads(PRESETS.read_text()).items()
    }
    briefs = resources.plan(job, folder)
    write(ART / "briefs" / (job.id + ".json"), briefs)
    assets = FRONT / "public/asset" / job.id
    assets.mkdir(parents=True, exist_ok=True)
    pictures = {}
    hashes = []
    for scene in job.scenes:
        state.mark("running", "validate/" + scene.id)
        if scene.motion not in motions:
            raise ValueError(f"Unknown motion: {scene.motion}")
        source = resources.source(scene.image)
        if source:
            target = assets / (scene.id + ".jpg")
            hashes.append(
                state.produce(
                    "image/" + scene.id,
                    [digest(source), digest(CONVERT / "images.py")],
                    target,
                    partial(images.normalize, source),
                )
            )
            pictures[scene.id] = target.relative_to(FRONT / "public").as_posix()

    started = False

    def speak(scene, tmp):
        nonlocal started
        if not started:
            stack.enter_context(local_service(folder / "tts.log"))
            started = True
        request_audio(scene.text, job.voice_id, tmp)

    shots = []
    for scene in job.scenes:
        path = assets / (scene.id + ".wav")
        hashes.append(
            state.produce(
                "audio/" + scene.id,
                [version("vieneu"), scene.text, job.voice_id],
                path,
                partial(speak, scene),
            )
        )
        frames = math.ceil((samples(path) + 48 * scene.pause_ms) / 1600)
        shots.append(
            Shot(
                id=scene.id,
                title=scene.title,
                caption=scene.text,
                frames=frames,
                motion=motions[scene.motion],
                three=scene.three,
                image=pictures.get(scene.id),
                audio=path.relative_to(FRONT / "public").as_posix(),
            )
        )
    timeline = Timeline(version=1, scenes=shots)
    write(folder / "timeline.json", timeline.model_dump(by_alias=True))
    return hashes, sum(s.frames for s in shots)


def run(job, folder, prepare_only):
    state = Checkpoint(folder)
    try:
        state.mark("running", "preflight")
        write(folder / "job.json", job.model_dump())
        with ExitStack() as stack:
            hashes, frames = prepare(job, state, folder, stack)
        if prepare_only:
            state.mark("prepared", "timeline")
            return
        props = folder / "timeline.json"
        sources = sorted(p for p in (FRONT / "src").rglob("*") if p.is_file())
        sources += [
            FRONT / "package-lock.json",
            FRONT / "remotion.config.ts",
            Path(__file__).with_name("video.py"),
        ]
        inputs = [digest(props), hashes, [digest(p) for p in sources]]
        state.produce(
            "render",
            inputs,
            folder / "final.mp4",
            lambda tmp: render(props, tmp, frames),
        )
        state.mark("done", "render")
        print(folder / "final.mp4")
    except (Exception, KeyboardInterrupt) as exc:
        state.mark("failed", state.data["current"], str(exc)[:1200] or "Interrupted")
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("job", type=Path)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    job = Job.model_validate_json(args.job.read_bytes())
    folder = FRONT / "output" / job.id
    folder.mkdir(parents=True, exist_ok=True)
    with (FRONT / "output/.pipeline.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit("Another pipeline is running. Try again later.")
        run(job, folder, args.prepare_only)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, KeyError) as error:
        sys.exit(str(error))
