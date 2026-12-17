import json
import subprocess
from pathlib import Path

FRONT = Path(__file__).resolve().parents[1] / "02_frontend_remotion"


def render(props, path, frames):
    cmd = [
        "node",
        "node_modules/@remotion/cli/remotion-cli.js",
        "render",
        "src/index.ts",
        "MyComp",
        str(path),
        "--props=" + str(props),
        "--concurrency=1",
        "--gl=swangle",
        "--codec=h264",
        "--audio-codec=aac",
        "--overwrite",
    ]
    log = props.with_name("render.log")
    with log.open("ab") as out:
        result = subprocess.run(
            cmd, check=False, cwd=FRONT, stdout=out, stderr=subprocess.STDOUT
        )
    if result.returncode:
        raise RuntimeError(f"Remotion failed. See {log}")
    probe = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
    )
    streams = {s["codec_type"]: s for s in json.loads(probe)["streams"]}
    v = streams["video"]
    if (
        v["width"],
        v["height"],
        v["codec_name"],
        int(v["nb_frames"]),
        v["r_frame_rate"],
        streams["audio"]["codec_name"],
    ) != (1280, 720, "h264", frames, "30/1", "aac"):
        raise ValueError("MP4 does not meet timeline contract")
