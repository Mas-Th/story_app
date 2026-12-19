import fcntl
from capacity import available, budget
import json
import os
import re
import signal
import subprocess
import layout
from pathlib import Path

FRONT = Path(__file__).resolve().parents[1] / "02_frontend_remotion"


def execute(cmd, log, cwd=FRONT, frames=0):
    """Isolate the process group so a cancelled render cannot advance the pipeline."""
    print(f"Nhật ký: {log}", flush=True)
    with log.open("a") as out, (FRONT / "output/.bundle.lock").open("a") as guard:
        bundling = cmd[0] == "node"
        if bundling:
            fcntl.flock(guard, fcntl.LOCK_EX)
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            text=True,
            errors="replace",
        )
        try:
            last = -1
            for line in proc.stdout:
                if bundling and ("Getting composition" in line or "Rendered " in line):
                    fcntl.flock(guard, fcntl.LOCK_UN)
                    bundling = False
                out.write(line)
                out.flush()
                m = re.search(r"(Rendered|Encoded)\s+(\d+)/(\d+)", line)
                if m:
                    pct = int(m[2]) * 100 // max(1, int(m[3]))
                elif frames and line.startswith("frame="):
                    pct = int(line.split("=")[1]) * 100 // frames
                else:
                    continue
                if pct > last:
                    eta = (
                        line.split("time remaining:")[-1].strip()
                        if "time remaining:" in line
                        else ""
                    )
                    print(
                        f"  {pct}%" + (f" · còn khoảng {eta}" if eta else ""),
                        flush=True,
                    )
                    last = pct
            code = proc.wait()
            if code:
                raise RuntimeError(f"Lệnh kết thúc mã {code}. Xem {log}")
        except BaseException:
            if proc.poll() is None:
                for sig in (signal.SIGTERM, signal.SIGKILL):
                    try:
                        os.killpg(proc.pid, sig)
                    except ProcessLookupError:
                        break
                    try:
                        proc.wait(timeout=4)
                        break
                    except subprocess.TimeoutExpired:
                        continue
            raise
        finally:
            proc.stdout.close()


def render(props, path, log, film=False):
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(dir=props.parent) as work:
        staged = Path(work) / props.name
        staged.write_text(json.dumps(layout.render_props(json.loads(props.read_bytes()))))
        _render(staged, path, log, film)


def _render(props, path, log, film):
    entry, comp = (
        ("films/NguyetLau.tsx", "NguyetLau") if film else ("src/index.ts", "MyComp")
    )
    tabs = int(os.getenv("YT_SLOT_TABS", budget("render", available())))
    flags = (
        [f"--concurrency={tabs}", "--muted", "--crf=17", "--jpeg-quality=96"]
        if film
        else [f"--concurrency={tabs}", "--audio-codec=aac"]
    )
    execute(
        [
            "node",
            "node_modules/@remotion/cli/remotion-cli.js",
            "render",
            entry,
            comp,
            str(path),
            "--props=" + str(props),
            "--gl=swangle",
            "--codec=h264",
            "--overwrite",
            *flags,
        ],
        log,
    )


def check(path, frames, muted=False):
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )["streams"]
    v = next(s for s in streams if s["codec_type"] == "video")
    if (
        v["width"],
        v["height"],
        v["codec_name"],
        int(v["nb_frames"]),
        v["r_frame_rate"],
    ) != (1280, 720, "h264", frames, "30/1"):
        raise ValueError("Sai định dạng hoặc thiếu khung hình")
    if not muted:
        audio = next((s for s in streams if s["codec_type"] == "audio"), {})
        if (
            audio.get("codec_name") != "aac"
            or abs(float(audio["duration"]) - frames / 30) > 0.15
        ):
            raise ValueError("Thiếu AAC hoặc thời lượng âm thanh không khớp")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"],
        check=True,
    )
    return dict(frames=frames, duration=frames / 30)
