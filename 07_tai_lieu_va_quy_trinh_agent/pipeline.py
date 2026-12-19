"""One local writer, atomic outputs and content-based recovery."""

import argparse
import delivery
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from threading import Lock
from capacity import available, budget
import re
import signal
import sqlite3
import subprocess
import sys
from contextlib import ExitStack
from datetime import datetime
from functools import partial
from importlib.metadata import version
import layout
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
sys.path.extend([str(ART), str(CONVERT), str(ROOT / "CONG_CU/13_layers")])
import planes
import images
import resources


def motion_presets():
    return {
        k: Motion.model_validate(v) for k, v in json.loads(PRESETS.read_text()).items()
    }


def brief_path(job):
    trial = ROOT / "DATA/99_thu_nghiem" / job.id
    if trial.is_dir() and (layout.output(job.id)).resolve() == trial / "output":
        return trial / "brief.json"
    return layout.brief(job.id)


def prepare_images(job, state, folder):
    motions = motion_presets()
    briefs = resources.plan(job, folder)
    brief_path(job).parent.mkdir(parents=True, exist_ok=True)
    write(brief_path(job), briefs)
    layout.media(job.id, "voice.wav").parent.mkdir(parents=True, exist_ok=True)
    layers = layout.media(job.id, "layer.png").parent
    pictures = {}
    hashes = []
    for scene in job.scenes:
        state.mark("running", "validate/" + scene.id)
        if scene.motion not in motions:
            raise ValueError(f"Unknown motion: {scene.motion}")
        source = resources.source(scene.image)
        if source:
            target = layout.media(job.id, scene.id + ".jpg")
            target.parent.mkdir(parents=True, exist_ok=True)
            hashes.append(
                state.produce(
                    "image/" + scene.id,
                    [digest(source), digest(CONVERT / "images.py")],
                    target,
                    partial(images.normalize, source),
                )
            )
            pictures[scene.id] = f"asset/{job.id}/{target.name}"

        if scene.direction and scene.direction.layers:
            layers.mkdir(parents=True, exist_ok=True)
            planes.prepare(scene, layers, pictures, hashes, state, resources.source, job.id)
    return motions, pictures, hashes


def prepare_voice(job, state, folder, stack, motions, pictures, hashes):
    count = min(len(job.scenes), budget("voice", available()))
    ports = Queue()
    for p in os.getenv(
        "YT_SLOT_PORTS", ",".join(str(8000 + i) for i in range(count))
    ).split(","):
        ports.put(int(p))
    started = set()
    startup = Lock()

    def speak(scene, tmp):
        port = ports.get()
        try:
            with startup:
                if port not in started:
                    stack.enter_context(local_service(folder / "logs/tts.log", port))
                    started.add(port)
            request_audio(scene.text, scene.voice_id or job.voice_id, tmp, port)
            if scene.speed != 1:
                paced = tmp.with_name(tmp.name + ".paced.wav")
                try:
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp),
                                    "-af", f"atempo={scene.speed}", "-ar", "48000",
                                    str(paced)], check=True)
                    samples(paced)
                    paced.replace(tmp)
                finally:
                    paced.unlink(missing_ok=True)
        finally:
            ports.put(port)

    def build(scene):
        path = layout.media(job.id, scene.id + ".wav")
        return state.produce(
            "audio/" + scene.id,
            [version("vieneu"), scene.text, scene.voice_id or job.voice_id]
            + ([] if scene.speed == 1 else ["atempo", scene.speed]),
            path,
            partial(speak, scene),
        )

    with ThreadPoolExecutor(max_workers=min(ports.qsize(), len(job.scenes))) as pool:
        hashes.extend(pool.map(build, job.scenes))
    shots = []
    for scene in job.scenes:
        path = layout.media(job.id, scene.id + ".wav")
        frames = math.ceil((samples(path) + 48 * scene.pause_ms) / 1600)
        shots.append(
            Shot(
                id=scene.id,
                title=scene.title,
                caption=scene.text,
                frames=frames,
                speech_frames=math.ceil(samples(path) / 1600) if scene.direction else None,
                motion=motions[scene.motion],
                three=scene.three,
                image=pictures.get(scene.id),
                direction=planes.resolve(scene, pictures),
                audio=f"asset/{job.id}/{path.name}",
            )
        )
    if job.target_seconds is not None:
        if job.id == "nguyet-lau":
            raise ValueError("Nguyệt Lâu sử dụng lịch dựng riêng")
        fit_duration(shots, job.target_seconds)
    timeline = Timeline(version=1, scenes=shots)
    write(folder / "timeline.json", timeline.model_dump(by_alias=True))
    return hashes, sum(s.frames for s in shots)


def fit_duration(shots, seconds):
    spare = seconds * 30 - sum(s.frames for s in shots)
    if spare < 0:
        raise ValueError(
            f"Lời và khoảng nghỉ vượt thời lượng {abs(spare) / 30:.2f} giây. Hãy rút ngắn lời."
        )
    extra, remainder = divmod(spare, len(shots))
    for i, shot in enumerate(shots):
        shot.frames += extra + int(i < remainder)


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
    soundtrack = json.loads((folder / "job.json").read_text()).get("soundtrack")
    if soundtrack == "silk":
        common.append(digest(ROOT / "CONG_CU/15_sound/silk.py"))
    elif soundtrack:
        common.extend([soundtrack, digest(Path(__file__).with_name("rain.py"))])
    src = FRONT / "src"
    return fingerprint(
        [
            "MyComp",
            common,
            [
                (str(p.relative_to(src)), digest(p))
                for p in sorted(src.rglob("*"))
                if p.is_file() and p.relative_to(src).as_posix() not in {
                    "remotion/01_VIDEO_CONFIG/active.ts", "remotion/01_VIDEO_CONFIG/catalog.ts"
                }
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
        soundtrack = json.loads((folder / "job.json").read_text()).get("soundtrack")
        if soundtrack == "silk":
            sys.path.insert(0, str(ROOT / "CONG_CU/15_sound"))
            import silk
            state.mark("running", "score")
            silk.mix(temp, folder / "timeline.json", frames, log)
        elif soundtrack == "rain":
            import rain

            state.mark("running", "score")
            rain.mix(temp, frames, log)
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
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--versions", action="store_true")
    parser.add_argument("--restore", metavar="v001")
    args = parser.parse_args()
    if args.versions:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", args.job):
            parser.error("ID không hợp lệ")
        folder = layout.output(args.job)
        if not folder.is_dir():
            parser.error("Không có dự án này")
    else:
        if args.restore:
            parser.error("Dùng ./versions.sh ID --restore v001")
        job = Job.model_validate_json(layout.input_path(args.job).read_bytes())
        folder = layout.output(job.id)
        folder.mkdir(parents=True, exist_ok=True)
    with (FRONT / "output/.pipeline.lock").open("a") as lock:
        delivery.acquire(lock)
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
            if args.preview:
                from studio_preview import activate
                activate(job, folder, run)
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
