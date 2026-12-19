"""Publish Studio props under the existing pipeline lock. Never encode video."""
import hashlib
import json
import layout
from pathlib import Path

import resources
import images
import planes
import sys

from checkpoint import commit, digest
from contracts_v1 import Job, Timeline
from video import FRONT


def ready(job, folder):
    try:
        state = json.loads((folder / "state.json").read_bytes())
        if state["status"] != "done":
            return False
        if Job.model_validate_json((folder / "job.json").read_bytes()) != job:
            return False
        record = folder / "versions" / (state["active_version"] + ".json")
        if json.loads(record.read_bytes())["timeline.json"] != json.loads((folder / "timeline.json").read_bytes()):
            return False
        for scene in job.scenes:
            inputs = [(scene.image, "image/" + scene.id, scene.id + ".jpg")] if scene.image else []
            if scene.direction:
                inputs.extend((layer.image, f"layer/{scene.id}/{i}", f"{scene.id}_{i}.png")
                              for i, layer in enumerate(scene.direction.layers))
            for source, step, name in inputs:
                module = planes if step.startswith("layer/") else images
                key = [digest(resources.source(source)), digest(Path(module.__file__))]
                if hashlib.sha256(json.dumps(key).encode()).hexdigest() != state["steps"][step]["key"]:
                    return False
            for step, name in [(k,n) for _,k,n in inputs] + [("audio/" + scene.id, scene.id + ".wav")]:
                if digest(layout.media(job.id, name)) != state["steps"][step]["sha256"]:
                    return False
        return True
    except (OSError, KeyError, ValueError):
        return False


def activate(job, folder, run):
    if not ready(job, folder):
        run(job, folder, True)
    source = folder / "timeline.json"
    timeline = Timeline.model_validate_json(source.read_bytes())
    props = layout.render_props(timeline.model_dump(by_alias=True))
    frames = sum(s.frames for s in timeline.scenes)
    if job.soundtrack:
        from studio_catalog import soundtrack
        props["music"] = soundtrack(job, source, frames)
    dest = FRONT / "src/remotion/01_VIDEO_CONFIG/active.ts"
    temp = dest.with_suffix(".tmp")
    temp.write_text('import type { TimelineProps } from "./index";\n'
                    + f'// Studio preview: {job.id}\nexport const active: TimelineProps = '
                    + json.dumps(props, ensure_ascii=False, indent=2) + ';\n')
    commit(temp, dest)
    import library
    try:
        from studio_catalog import publish
        publish(library.index())
        library.current(job.id)
    except (OSError, ValueError, KeyError) as exc:
        print(f"Studio đã nạp, cần kiểm tra lại danh mục DATA: {exc}", file=sys.stderr)
    print(f"{job.id} · {len(timeline.scenes)} cảnh · {frames} frames · http://127.0.0.1:3000/MyComp")
