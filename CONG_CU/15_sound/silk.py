"""Nguyệt Lâu instruments, arranged against the actual chapter timeline."""
import json
import math

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt
from video import execute


def music_track(wav, timeline, frames):
    scenes = json.loads(timeline.read_text())["scenes"]
    sr = 48000
    length = frames * 1600
    seconds = frames / 30
    bed=np.zeros((length,2),np.float32)
    rng=np.random.default_rng(580)
    def fade(t,d,attack,release):
        return np.minimum(1,t/attack)*np.clip((d-t)/release,0,1)
    def mix(start,x,pan=0):
        i=round(start*sr); n=min(len(x),length-i)
        if n>0:
            bed[i:i+n,0]+=x[:n]*np.sqrt(1-pan)
            bed[i:i+n,1]+=x[:n]*np.sqrt(1+pan)
    def tm(dur): return np.arange(int(dur*sr))/sr
    def note(at,m,dur,amp,kind='silk',pan=0):
        t=tm(dur)
        f=440*2**((m-69)/12)
        z=2*np.pi*f*t
        if kind=='silk':
            x=(np.sin(z)+.44*np.sin(2.001*z+.4)+.22*np.sin(3.005*z)+.1*np.sin(4.01*z))*np.exp(-3.2*t)*fade(t,dur,.004,.25)
        elif kind=='flute':
            v=z+.14*np.sin(31*t)*np.minimum(t*3,1)-.8*np.exp(-27*t)
            x=(np.sin(v)+.13*np.sin(2*v)+.04*np.sin(3*v))*fade(t,dur,.14,.28)
        elif kind=='bell':
            x=sum(a*np.sin(r*z)*np.exp(-t*b) for a,r,b in [(1,1,.85),(.55,2.01,1),(.22,2.71,1.8),(.25,4.16,2.1)])*fade(t,dur,.007,.6)
        elif kind=='drum':
            x=np.sin(z-4.3*np.exp(-41*t))*np.exp(-9*t)*fade(t,dur,.004,.2)
        else:
            x=(np.sin(z)+.4*np.sin(1.003*z)+.14*np.sin(2*z))*fade(t,dur,.8,1.5)
        mix(at,x*amp,pan)
    def noise(at,duration,lo,hi,amp,pan):
        t=tm(duration)
        x=sosfilt(butter(2,[lo,hi],btype="bandpass",output='sos',fs=sr),rng.normal(size=len(t)))
        mix(at,x/x.std()*amp*fade(t,duration,duration*.37,duration*.58),pan)
    motif=[[69,72,74,76],[79,76,74,72],[69,67,64,67],[69,72,69,64],
           [72,74,76,81],[79,76,72,74],[67,69,72,67],[64,67,69,69]]
    bars = math.ceil(seconds / 3)
    for b in range(bars):
        at = b * 3
        tension = .46 < at / seconds < .71
        bass = [38, 38, 41, 40][b % 4] if tension else [45, 41, 36, 43][b % 4]
        note(at, bass, 4.5, .021, "pad", -.14)
        note(at, bass + 7, 4.2, .012, "pad", .28)
        melody = motif[b % 8] if b < bars - 1 else [69]
        for k, m in enumerate(melody):
            note(at + [0,.75,1.125,2.25][k], m - 12 if tension else m, 2.2, .029, pan=(-1)**k * .32)
        if tension:
            for beat in (0, .75, 1.5, 2.25):
                note(at + beat, 35, .72, .064 if beat == 0 else .035, "drum")
        elif b % 4 in (0, 3):
            note(at + .18, melody[0], 1.55, .018, "flute", .22)
            note(at + 1.63, melody[-1], 1.52, .016, "flute", .22)
    pos = 0
    for scene in scenes:
        at = pos / 30
        pos += scene["frames"]
        cue = (scene.get("direction") or {}).get("cue")
        if cue == "bell":
            note(at, 64, 4, .054, "bell", -.25)
        elif cue == "arrow":
            when = at + scene["speech_frames"] / 30 - .25
            noise(when, .55, 1000, 5700, .042, .3)
            note(when + .45, 38, .8, .085, "drum")
        elif cue == "drum":
            note(at, 38, .75, .084, "drum")
        elif cue == "silence":
            start = int(at * sr)
            segment = bed[start:start + 3 * sr]
            segment *= (1 - fade(np.arange(len(segment))/sr, 3, .12, .65))[:,None]
            note(at, 88, 1, .063)
    for delay, g in [(.177,.15),(.337,.1),(.530,.075)]:
        j = int(delay * sr)
        bed[j:] += bed[:-j, ::-1] * g
    bed *= fade(np.arange(length)/sr, seconds, .08, 2.5)[:,None]
    sf.write(wav, bed, sr, subtype="PCM_24")



def mix(path, timeline, frames, log):
    seconds = frames / 30
    wav = path.with_name("silk.wav")
    music_track(wav, timeline, frames)
    dest = path.with_name("scored.mp4")
    execute(["ffmpeg","-v","error","-y","-i",str(path),"-i",str(wav),
             "-filter_complex","[0:a]apad=pad_dur=0.5,asplit=2[voice][key];[1:a][key]sidechaincompress=threshold=0.04:ratio=2:attack=30:release=380[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=0:latency=1[a]",
             "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-t",str(seconds),"-movflags","+faststart",str(dest)],log)
    dest.replace(path)
