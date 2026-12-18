"""A local, deterministic pentatonic theme with filtered rainfall."""

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt
from video import execute


def music_track(wav, frames):
    sr = 48000
    dur = frames / 30
    # A one-minute loop, independent of job length.
    rng = np.random.default_rng(1218)
    t = np.arange(60 * sr) / sr
    music = np.zeros_like(t)

    def tone(at, n, d, g, pluck=False):
        a = int(at * sr)
        ts = t[: min(round(sr * d), len(t) - a)]
        f = 440 * 2 ** ((n - 69) / 12)
        z = 2 * np.pi * f * ts
        env = np.minimum(1, ts / (0.005 if pluck else 0.38)) * np.clip(
            (d - ts) / 0.5, 0, 1
        )
        if pluck:
            env *= np.exp(-2.2 * ts)
        music[a : a + len(ts)] += (
            g * env * (np.sin(z) + 0.31 * np.sin(z * 2.002) + 0.12 * np.sin(z * 3.002))
        )

    scale = [[74, 76, 79, 81], [83, 81, 79, 76], [74, 71, 69, 67], [69, 71, 74, 76]]
    for b in range(15):
        base = [43, 40, 36, 38, 43][b % 5]
        tone(4 * b, base, 4.6, 0.011)
        tone(4 * b, base + 7, 4.2, 0.006)
        for j, n in enumerate(scale[b % 4]):
            tone(4 * b + [0, 0.75, 1.5, 2.75][j], n if b < 14 else 67, 1.8, 0.021, True)
        if b % 2 == 1:
            tone(4 * b + 0.25, scale[b % 4][0] - 12, 2.6, 0.009)
    rain = sosfilt(
        butter(2, [360, 4900], fs=sr, btype="bandpass", output="sos"),
        rng.normal(size=t.shape),
    )
    music += rain * 0.009 * (1 - t / 60) ** 2
    music *= np.minimum(t * 2, 1) * np.clip((60 - t) / 2, 0, 1)
    sf.write(wav, music, sr)



def mix(path, frames, log):
    dur = frames / 30
    wav = path.with_name("music.wav")
    music_track(wav, frames)
    dest = path.with_name("scored.mp4")
    execute(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(path),
            "-stream_loop",
            "-1",
            "-i",
            str(wav),
            "-filter_complex",
            f"[1:a]afade=t=out:st={max(0, dur - 2)}:d=2[bg];[0:a][bg]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=0:latency=1[a]",
            "-map",
            "0:v",
            "-map",
            "[a]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-t",
            str(dur),
            "-movflags",
            "+faststart",
            str(dest),
        ],
        log,
    )
    dest.replace(path)
