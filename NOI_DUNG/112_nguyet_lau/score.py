"""Original pentatonic score, narration bus and scene cues for Nguyet Lau."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'07_tai_lieu_va_quy_trinh_agent'))
import layout
import sys
import numpy as np, soundfile as sf, json
from scipy.signal import butter,sosfilt
root=Path(__file__).resolve().parents[2]/'02_frontend_remotion'
d=layout.output("nguyet-lau")
shots=json.loads((d/'film.json').read_text())['shots']
sr=48000
length=180*sr
voice=np.zeros(length,np.float32)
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
for i,s in enumerate(shots):
    a,rate=sf.read(layout.physical(s['image'].replace('.jpg','.wav')))
    assert rate==sr and abs(len(a)/sr-s['duration'])<.001
    if a.ndim>1:a=a.mean(1)
    a=sosfilt(butter(2,72,btype='highpass',fs=sr,output='sos'),a)
    a*=.126/np.sqrt(np.mean(a*a))
    j=round(s["voice"]*sr)
    voice[j:j+len(a)]=np.tanh(a*1.12)*fade(tm(len(a)/sr+1/sr)[:len(a)],len(a)/sr,.006,.010)
motif=[[69,72,74,76],[79,76,74,72],[69,67,64,67],[69,72,69,64],
       [72,74,76,81],[79,76,72,74],[67,69,72,67],[64,67,69,69]]
for b in range(60):
    at=b*3
    bass=[45,41,36,43,45,41,43,40][b%8]
    if 30<=b<46:bass=[38,38,41,40][b%4]
    if b>=56:bass=[41,43,45,45][b-56]
    note(at,bass,4.5,.018,'pad',-.14)
    note(at,bass+7,4.2,.010,'pad',.28)
    melody=motif[b%8]
    if b==59:melody=[69]
    for k,m in enumerate(melody):
        if b%3==1 and k==2: continue
        note(at+[0,.75,1.125,2.25][k],m-12 if 30<=b<46 else m,2.2,.031 if 16<=b<23 else .021,pan=(-1)**k*.32)
    if b%4 in [0,3] and not 30<=b<46:
        note(at+.18,melody[0],1.55,.015,'flute',.22)
        note(at+1.63,melody[-1],1.52,.014,'flute',.22)
    if 30<=b<46:
        for beat in ([0,1.5,2.25] if b>=37 else [0,1.5]):
            note(at+beat,35,.72,.057 if beat==0 else .029,'drum')
    if b in [0,4,9,16,23,48,56,59]:note(at,81 if b%2==0 else 76,3.6,.019,'bell',-.2)
for b in [0,65,73,116,123,130,135]:
    noise(b,6,160,1650,.004,-.3)
for when in [41.9,42.22,42.54]:note(when,57,.24,.045,'drum')
note(106.65,88,2.2,.056,pan=.18)
noise(111.1,.55,1000,5700,.032,.3)
note(114.8,38,.8,.073,'drum')
note(136.52,52,6.1,.056,'bell',-.26)
note(139.72,52,4,.028,'bell',.22)
for delay,g in [(.177,.15),(.337,.1),(.530,.075)]:
    j=int(delay*sr)
    bed[j:]+=bed[:-j,::-1]*g
level=np.array([np.std(voice[i:i+2400]) for i in range(0,length,2400)])
gain=np.convolve(np.clip(level*22,0,1),np.ones(13)/13,'same')
env=np.interp(np.arange(length),np.arange(len(gain))*2400,1.18-.46*gain)
out=bed*env[:,None]+voice[:,None]*1.06
out*=fade(tm(180),180,.12,2.8)[:,None]
print('peak',abs(out).max(),'rms',np.std(out))
sf.write(sys.argv[1],np.clip(out,-.98,.98),sr,subtype='PCM_24')
