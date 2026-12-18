"""One local writer, atomic outputs and content-based recovery."""

import argparse
import fcntl
import json
import math
import re
import signal
import sqlite3
import subprocess
import sys
from contextlib import ExitStack
from datetime import datetime
from functools import partial
from importlib.metadata import version
from pathlib import Path

import film
from checkpoint import Checkpoint, digest, write
from contracts_v1 import Job, Motion, Shot, Timeline
from releases import Releases, fingerprint
from speech import local_service, request_audio, samples
from video import FRONT, check, render

ROOT = FRONT.parent
ART = ROOT / "04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh"
CONVERT = ROOT / "05_chuyen_doi_hinh_anh_va_kiem_tra"
PRESETS = ROOT / "06_thu_vien_chuyen_dong/presets.json"
sys.path.extend([str(ART), str(CONVERT)])
import images
import resources


def motion_presets():
    return {
        k: Motion.model_validate(v) for k, v in json.loads(PRESETS.read_text()).items()
    }


def prepare_images(job, state, folder):
    motions = motion_presets()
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

    return motions, pictures, hashes


def prepare_voice(job, state, folder, stack, motions, pictures, hashes):
    assets = FRONT / "public/asset" / job.id
    started = False

    def speak(scene, tmp):
        nonlocal started
        if not started:
            stack.enter_context(local_service(folder / "logs/tts.log"))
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


def raw_key(folder, hashes):
    common = [
        digest(folder / "timeline.json"),
        hashes,
        digest(FRONT / "package-lock.json"),
        digest(FRONT / "remotion.config.ts"),
        digest(Path(__file__).with_name("video.py")),
    ]
    if folder.name == "nguyet-lau":
        key = fingerprint(
            [
                "NguyetLau",
                common,
                film.keys(folder, hashes),
                digest(folder / "film.srt"),
                digest(Path(film.__file__)),
                digest(film.PROJECT / "edit.py"),
            ]
        )
        return key
    src = FRONT / "src"
    return fingerprint(
        [
            "MyComp",
            common,
            [
                (str(p.relative_to(src)), digest(p))
                for p in sorted(src.rglob("*"))
                if p.is_file()
            ],
        ]
    )


def render_key(folder, hashes):
    key = raw_key(folder, hashes)
    compat = folder / "encoder-compat.json"
    if compat.is_file():
        return json.loads(compat.read_text()).get(key, key)
    return key


def run(job, folder, prepare_only):
    state = Checkpoint(folder)
    logs = folder / "logs"
    logs.mkdir(exist_ok=True)
    log = logs / datetime.now().strftime("build-%Y%m%d-%H%M%S-%f.log")
    state.data["log"] = str(log.relative_to(folder))
    releases = Releases(folder)
    try:
        state.mark("running", "preflight")
        if releases.final.exists() and not releases.ids():
            print("Sao lưu video cũ trước khi xử lý...", flush=True)
            releases.save(releases.final, None, {"legacy": True})
        special = job.id == "nguyet-lau"
        if special and (len(job.scenes) != 24 or not all(s.image for s in job.scenes)):
            raise ValueError("Nguyệt Lâu cần đúng 24 cảnh có ảnh.")
        write(folder / "job.json", job.model_dump())
        with ExitStack() as stack:
            hashes, frames = prepare_voice(
                job, state, folder, stack, *prepare_images(job, state, folder)
            )
        print(f"Đã chuẩn bị {len(job.scenes)} cảnh.", flush=True)
        if prepare_only:
            state.mark("prepared", "timeline")
            return
        if special:
            state.mark("running", "edit")
            film.edit(folder, log)
        key = render_key(folder, hashes)

        publish(folder, hashes, frames, key, state, log)
    except (Exception, KeyboardInterrupt) as exc:
        status = "cancelled" if isinstance(exc, KeyboardInterrupt) else "failed"
        state.mark(status, state.data["current"], str(exc)[:1200] or "Đã ngắt")
        raise
    finally:
        with log.open("a") as stream:
            print(
                state.data["status"],
                state.data["current"],
                state.data.get("error") or "",
                file=stream,
            )


def publish(folder, hashes, frames, key, state, log):
    special = folder.name == "nguyet-lau"
    releases = Releases(folder)

    def build(temp):
        if special:
            return film.finish(folder, hashes, state, log, temp)
        state.mark("running", "render")
        render(folder / "timeline.json", temp, log)
        state.mark("running", "verify")
        return check(temp, frames)

    record = releases.publish(key, state, build)
    state.mark("done", "render")
    print("Hoàn thành", record["version"], flush=True)
    print(releases.final, flush=True)
    return record


def manage(folder, selected):
    releases = Releases(folder)
    if not selected:
        current = digest(releases.final) if releases.final.is_file() else None
        for r in releases.entries():
            path = releases.file(r)
            ok = path.is_file() and digest(path) == r["sha256"]
            print(
                r["version"],
                r["created"],
                "OK" if ok else "HỎNG",
                "← final" if current == r["sha256"] else "",
            )
        return
    match = next((r for r in releases.entries() if r["version"] == selected), None)
    if not match:
        raise ValueError("Không tìm thấy phiên bản " + selected)
    state = Checkpoint(folder)
    releases.activate(match, state)
    state.mark("restored", "restore")
    print("Đã phục hồi", selected, releases.final)


def stop(*_):
    raise KeyboardInterrupt


def main():
    signal.signal(signal.SIGTERM, stop)
    parser = argparse.ArgumentParser()
    parser.add_argument("job")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--versions", action="store_true")
    parser.add_argument("--restore", metavar="v001")
    args = parser.parse_args()
    if args.versions:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", args.job):
            parser.error("ID không hợp lệ")
        folder = FRONT / "output" / args.job
        if not folder.is_dir():
            parser.error("Không có dự án này")
    else:
        if args.restore:
            parser.error("Dùng ./versions.sh ID --restore v001")
        job = Job.model_validate_json(Path(args.job).read_bytes())
        folder = FRONT / "output" / job.id
        folder.mkdir(parents=True, exist_ok=True)
    with (FRONT / "output/.pipeline.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit("Đang có pipeline chạy. Vui lòng đợi.")
        queue = FRONT / "output/.queue/queue.sqlite"
        if queue.is_file() and (args.restore or not args.versions):
            with sqlite3.connect(f"file:{queue}?mode=ro", uri=True) as db:
                live = db.execute(
                    "SELECT batch FROM jobs WHERE name=? AND stage NOT IN ('queued','done','failed')",
                    (folder.name,),
                ).fetchone()
                if live:
                    sys.exit(f"Job đang trong lô {live[0]}. Kiểm tra ./queue.sh status")
        if args.versions:
            manage(folder, args.restore)
        else:
            run(job, folder, args.prepare_only)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Đã dừng. Không ghép tiếp từ bản hình cũ.", file=sys.stderr)
        sys.exit(130)
    except (
        ValueError,
        RuntimeError,
        OSError,
        KeyError,
        subprocess.SubprocessError,
    ) as error:
        sys.exit(str(error))
