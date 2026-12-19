"""One job, one stage. No shell strings from the job cross this boundary."""

import json
import os
import signal
import sys
from contextlib import ExitStack
from datetime import datetime
import layout
from pathlib import Path

import film
import delivery
import pipeline as api
from checkpoint import Checkpoint, digest, write
from contracts_v1 import Job
from releases import Releases, fingerprint
from video import FRONT


def sources(job):
    hashes = []
    for s in job.scenes:
        hashes.append(digest(api.resources.source(s.image)) if s.image else None)
        if s.direction:
            hashes.extend(digest(api.resources.source(x.image)) for x in s.direction.layers)
    return hashes


def work(job, step, folder, state, log):
    token = folder / "batch.json"
    if step == "script":
        if job.id == "nguyet-lau" and (
            len(job.scenes) != 24 or not all(s.image for s in job.scenes)
        ):
            raise ValueError("Nguyệt Lâu cần 24 cảnh có ảnh")
        if (folder / "final.mp4").exists() and not Releases(folder).ids():
            raise ValueError("Cần lưu phiên bản video cũ trước khi chạy")
        write(folder / "job.json", job.model_dump())
        write(token, {"job": fingerprint(job.model_dump())})
        return "ok"
    ctx = json.loads(token.read_text())
    if (
        ctx["job"] != fingerprint(job.model_dump())
        or json.loads((folder / "job.json").read_text()) != job.model_dump()
    ):
        raise ValueError("Job đã thay đổi. Chạy lại từ đầu")
    if step == "brief":
        api.brief_path(job).parent.mkdir(parents=True, exist_ok=True)
        write(api.brief_path(job), api.resources.plan(job, folder))
        ctx["sources"] = sources(job)
        write(token, ctx)
        return "ok"
    if ctx["sources"] != sources(job):
        raise ValueError("Ảnh nguồn thay đổi giữa hai bước")
    if step == "images":
        _, pictures, hashes = api.prepare_images(job, state, folder)
        ctx.update(pictures=pictures, images=hashes)
        write(token, ctx)
        return "ok"
    hashes = [digest(layout.physical(name)) for name in ctx["pictures"].values()]
    if hashes != ctx["images"]:
        raise ValueError("Ảnh đầu ra đã thay đổi")
    if step == "voice":
        with ExitStack() as stack:
            hashes, frames = api.prepare_voice(
                job, state, folder, stack, api.motion_presets(), ctx["pictures"], hashes
            )
        if job.id == "nguyet-lau":
            film.edit(folder, log)
        ctx.update(key=api.render_key(folder, hashes), frames=frames)
        write(token, ctx)
        return "ok"
    hashes.extend(
        digest(layout.media(job.id, s.id + ".wav")) for s in job.scenes
    )
    key = api.render_key(folder, hashes)
    if key != ctx["key"]:
        raise ValueError("Dữ liệu hoặc mã dựng đã thay đổi sau khi tạo timeline")
    releases = Releases(folder)
    if step == "cache":
        return "cached" if releases.find(key) else "new"
    if step == "render":
        api.publish(folder, hashes, ctx["frames"], key, state, log)
        return "ok"
    if step == "review":
        record = releases.find(key)
        if not record or record["sha256"] != digest(releases.final):
            raise ValueError("Sai SHA bản phát hoặc chưa có phiên bản")
        state.mark("done", "render")
        return record["version"]
    raise ValueError(step)


def main():
    signal.signal(signal.SIGTERM, api.stop)
    step, path = sys.argv[1:]
    raw = Path(path).read_text()
    if delivery.checksum(raw) != os.environ["YT_INPUT_SHA"]:
        raise ValueError("Gói giao cho worker đã thay đổi")
    job = Job.model_validate_json(raw)
    folder = layout.output(job.id)
    (folder / "logs").mkdir(exist_ok=True, parents=True)
    state = Checkpoint(folder)
    log = (
        folder / "logs" / (datetime.now().strftime("%Y%m%d-%H%M%S-%f-") + step + ".log")
    )
    state.data["log"] = str(log.relative_to(folder))
    with log.open("a") as stream:
        from contextlib import redirect_stdout

        with redirect_stdout(stream):
            try:
                state.mark("running", step)
                result = work(job, step, folder, state, log)
                if step not in ("review", "render"):
                    state.mark("prepared", step)
            except (Exception, KeyboardInterrupt) as exc:
                state.mark(
                    "cancelled" if isinstance(exc, KeyboardInterrupt) else "failed",
                    step,
                    str(exc)[:600],
                )
                raise
    if Path(path).read_text() != raw:
        raise delivery.TemporaryFailure("Gói thay đổi khi đang xử lý")
    delivery.confirm(Path(path), step, result)
    print(result)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        if delivery.temporary(exc):
            print(str(exc), file=sys.stderr)
            sys.exit(75)
        raise
