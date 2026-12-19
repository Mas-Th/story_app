"""Dedicated 180s film profile. The archive and lock are shared with all jobs."""

import json
import subprocess
import sys

from checkpoint import digest
from video import FRONT, check, execute, render

PROJECT = FRONT.parent / "NOI_DUNG/112_nguyet_lau"
STYLE = "Fontname=Noto Sans,Fontsize=15,PrimaryColour=&H00FAF9FF,OutlineColour=&H680C0807,BorderStyle=1,Outline=1.1,Shadow=0.5,MarginV=17,Alignment=2"


def verify(path):
    meta = check(path, 5400)
    result = subprocess.check_output(
        [sys.executable, str(PROJECT / "verify.py"), str(path)], text=True
    )
    meta.update(json.loads(result))
    return meta


def edit(folder, log):
    execute([sys.executable, str(PROJECT / "edit.py")], log)
    print("Đã căn phụ đề và lời đọc.", flush=True)


def keys(folder, hashes):
    visual = [
        digest(folder / "film.json"),
        hashes[:24],
        digest(FRONT / "films/NguyetLau.tsx"),
        digest(FRONT / "films/MoonFilm.tsx"),
        digest(FRONT / "package-lock.json"),
        digest(FRONT / "remotion.config.ts"),
    ]
    mix = [digest(folder / "film.json"), hashes[24:], digest(PROJECT / "score.py")]
    return visual, mix


def media(folder, hashes, state, log):
    visual, mix = keys(folder, hashes)

    def picture(temp):
        print("Đang dựng hình bằng Remotion...", flush=True)
        render(folder / "film.json", temp, log, True)
        check(temp, 5400, muted=True)

    def score(temp):
        print("Đang phối nhạc và lời đọc...", flush=True)
        execute([sys.executable, str(PROJECT / "score.py"), str(temp)], log)

    state.produce("picture", visual, folder / "picture.mp4", picture)
    state.produce("mix", mix, folder / "mix.wav", score)


def encode(folder, log, path, hardware):
    filters = f"subtitles=film.srt:force_style='{STYLE}'"
    cmd = ["ffmpeg", "-v", "error", "-progress", "pipe:1", "-nostats", "-y"]
    if hardware:
        cmd += ["-vaapi_device", "/dev/dri/renderD128"]
        filters += ",format=nv12,hwupload"
        codec = ["-c:v", "h264_vaapi", "-qp", "24"]
    else:
        codec = [
            "-c:v",
            "libx264",
            "-threads",
            "8",
            "-preset",
            "veryfast",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
        ]
    cmd += [
        "-i",
        "picture.mp4",
        "-i",
        "mix.wav",
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-vf",
        filters,
        *codec,
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-t",
        "180",
        "-movflags",
        "+faststart",
        str(path),
    ]
    execute(cmd, log, cwd=folder, frames=5400)


def finish(folder, hashes, state, log, path):
    media(folder, hashes, state, log)
    for hardware in (True, False):
        encoder = "h264_vaapi" if hardware else "libx264"
        state.mark("running", "mux/" + encoder)
        try:
            encode(folder, log, path, hardware)
            state.mark("running", "verify")
            return {**verify(path), "encoder": encoder}
        except (RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
            if not hardware:
                raise
            print(f"VAAPI không đạt, chuyển sang CPU: {exc}", flush=True)
