"""One local run from series data to Studio. No render or queue submission."""
import argparse
import fcntl
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from paths import ROOT
import layout
from capacity import available, budget
from checkpoint import digest, write
from contracts_v1 import Job, Timeline
from local_direction import plan_job
from world import Series

BASE = ROOT.parent
FRONT = BASE / "02_frontend_remotion"


def command(*args, capture=False):
    result = subprocess.run([str(BASE / args[0]), *map(str, args[1:])], cwd=BASE,
                            check=True, text=True, stdout=subprocess.PIPE if capture else None)
    return result.stdout


def resources():
    cpus = os.sched_getaffinity(0)
    cores = set()
    for cpu in cpus:
        path = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology")
        if (path / "core_id").exists():
            cores.add(((path / "physical_package_id").read_text(), (path / "core_id").read_text()))
    threads = min(len(cpus), max(1, int(os.getenv("YT_OLLAMA_THREADS", len(cores) or 8))))
    os.environ["YT_OLLAMA_THREADS"] = str(threads)
    slots = min(4, budget("voice", available()))
    os.environ["YT_TTS_SERVERS"] = str(slots)
    return dict(cpu=len(cpus), ollama_threads=threads, ram_available_gib=available(),
                tts_limit=slots, disk_free_gib=shutil.disk_usage(BASE).free // 2**30)


def prepare(job, path, source, chapter, plan, origin, source_sha):
    if path.exists() and Job.model_validate_json(path.read_bytes()) != job:
        raise ValueError(f"Job đã được sửa, giữ nguyên {path}")
    if not path.exists():
        write(path, job.model_dump())
    command("produce.sh", path, "--prepare-only")
    out = layout.output(job.id)
    if json.loads((out / "state.json").read_bytes())["status"] != "prepared":
        raise ValueError(f"Chưa chuẩn bị xong {job.id}")
    timeline = Timeline.model_validate_json((out / "timeline.json").read_bytes())
    for shot, scene in zip(timeline.scenes, job.scenes, strict=True):
        if (shot.id, shot.caption) != (scene.id, scene.text):
            raise ValueError("Sai thứ tự hoặc lời đọc")
    if digest(source) != source_sha:
        raise ValueError("Nguồn thay đổi trong lúc chuẩn bị")
    return dict(chapter=chapter, job=job.id, source=source.stem, origin=origin,
                source_sha=source_sha, job_sha=digest(path), **plan,
                frames=sum(s.frames for s in timeline.scenes))


def run(src, dest, limit, status):
    def mark(stage, **details):
        status.update(stage=stage, **details)
        write(dest / "status.json", status)
        print(stage, details, flush=True)

    if not (src / "series.json").exists():
        if not (src / "job.json").exists():
            raise ValueError("Thiếu series.json hoặc job.json")
        command("preview.sh", src / "job.json")
        mark("ready", url=f"http://127.0.0.1:3000/Bo-{src.name.split('_')[0]}-Phim")
        return
    series = Series.model_validate_json((src / "series.json").read_bytes())
    stop = series.chapters if limit is None else limit
    if not 1 <= stop <= series.chapters:
        raise ValueError("Mốc chương không hợp lệ")
    def story(action, *args):
        return command("story.sh", action, src.name, *args, capture=action == "status")

    prior = json.loads(story("status"))
    approved = (src / "approved").exists()
    origin = "approved" if approved else "working"
    if not approved and any(f"{n:04}-final" not in prior["steps"] for n in range(1, stop+1)):
        mark("writing", previous=prior["state"])
        story("write", "--auto-editor", "--until", stop)
        state = json.loads(story("status"))["state"]
        if state[1] != "done":
            raise ValueError(f"Cần biên tập viên: {state}")
    mark("checking", origin=origin)
    story("check", "--until", stop)
    jobs = src / "approved/jobs" if approved else src / "jobs"
    items = []
    pending = None
    with ThreadPoolExecutor(max_workers=1) as pool:
        for n in range(1, stop+1):
            source = jobs / f"{series.id}-{n:04}.json"
            source_sha = digest(source)
            job = Job.model_validate_json(source.read_bytes())
            if job.id != source.stem:
                raise ValueError("Sai ID chương")
            mark("directing", chapter=n)
            part = dest / f"chuong_{n:02}"
            part.mkdir(exist_ok=True)
            cache = dest / "cache_camera"
            cache.mkdir(exist_ok=True)
            directed, plan = plan_job(job, cache, series.model, part / (job.id + ".plan.json"), source_sha)
            if pending:
                items.append(pending.result())
            mark("preparing", chapter=n)
            pending = pool.submit(prepare, directed, part / (directed.id + ".json"),
                                  source, n, plan, origin, source_sha)
            if available() < 15 or status["resources"]["cpu"] < 8:
                items.append(pending.result())
                pending = None
        if pending:
            items.append(pending.result())
    mark("syncing")
    manifest = dest / "manifest.json"
    if manifest.exists():
        old = json.loads(manifest.read_bytes())["items"]
        items.extend(i for i in old if stop < i["chapter"] <= series.chapters and i["origin"] == origin)
    write(manifest, dict(series=series.id, items=items))
    command("data.sh")
    prefix = "Bo-" + src.name.split("_")[0] + "-AI-"
    generated = (FRONT / "src/remotion/01_VIDEO_CONFIG/catalog.ts").read_text()
    catalog = json.loads(generated.split(" = ", 1)[1].strip().rstrip(";"))
    ids = {i["id"] for g in catalog for i in g["items"] if "timeline" in i}
    if any(f"{prefix}{n:02}" not in ids for n in range(1, stop+1)):
        raise ValueError("Chưa đồng bộ đủ chương lên Studio")
    mark("ready", chapters=stop, url=f"http://127.0.0.1:3000/{prefix}01")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("number", type=int)
    parser.add_argument("--until", type=int)
    args = parser.parse_args()
    paths = list(layout.SERIES.glob(f"{args.number}_*"))
    if args.number < 111 or len(paths) != 1 or paths[0].is_symlink():
        parser.error("Chọn số bộ hiện có từ 111")
    src = paths[0]
    dest = BASE / "DATA/01_bo" / src.name / "10_preview_ai"
    dest.mkdir(parents=True, exist_ok=True)
    with (ROOT / "database/.auto.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        status = dict(series=src.name, resources=resources())
        print(status, flush=True)
        try:
            if status["resources"]["disk_free_gib"] < 2:
                raise RuntimeError("Cần 2 GiB đĩa trống")
            run(src, dest, args.until, status)
        except (Exception, KeyboardInterrupt) as exc:
            write(dest / "status.json", dict(status, failed_stage=status.get("stage"),
                  stage="paused", error=str(exc) or "Đã ngắt"))
            sys.exit(str(exc) or "Đã ngắt")


if __name__ == "__main__":
    main()
