"""Compare decoded narration with the WAV of each current directed shot."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import correlate

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "07_tai_lieu_va_quy_trinh_agent"))
from checkpoint import digest
from contracts_v1 import Job, Timeline
from video import FRONT, check
import layout


def review(source):
    job = Job.model_validate_json(source.read_bytes())
    folder = layout.output(job.id)
    state = json.loads((folder / "state.json").read_bytes())
    current = json.loads((folder / "current.json").read_bytes())
    movie = folder / "final.mp4"
    if (state["status"] != "done" or state["active_version"] != current["version"]
            or digest(movie) != current["sha256"]):
        raise ValueError("Chưa có bản phát khớp trạng thái")
    record = json.loads((folder / "versions" / (current["version"] + ".json")).read_bytes())
    if Job.model_validate(record["job.json"]) != job or record["sha256"] != current["sha256"]:
        raise ValueError("Job khác phiên bản đang phát")
    timeline = Timeline.model_validate(record["timeline.json"])
    frames = sum(s.frames for s in timeline.scenes)
    result = check(movie, frames)
    if frames > 300 * 30 or job.id == "nguyet-lau":
        raise ValueError("Đối chiếu giọng áp dụng cho timeline thường tối đa 300 giây")
    decoded = np.frombuffer(subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", movie, "-ac", "1", "-ar", "48000",
        "-f", "f32le", "-"]), dtype="<f4")
    start = 0
    scores = {}
    for scene in timeline.scenes:
        if not scene.direction or scene.direction.voice_gain > 0:
            raw, rate = sf.read(layout.physical(scene.audio), always_2d=True)
            if rate != 48000:
                raise ValueError("WAV phải là 48 kHz")
            voice = raw.mean(axis=1)
            first = max(0, start - 4800)
            window = decoded[first:start + len(voice) + 4800]
            offset = int(np.argmax(correlate(window, voice, mode="valid", method="fft")))
            score = np.corrcoef(voice, window[offset:offset + len(voice)])[0, 1]
            if not np.isfinite(score) or score < .65:
                raise ValueError(f"Kiểm tra lại giọng cảnh {scene.id}: {score}")
            scores[scene.id] = round(float(score), 3)
        start += scene.frames * 1600
    print(json.dumps(dict(**result, version=current["version"], voices=scores)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    review(parser.parse_args().source)
