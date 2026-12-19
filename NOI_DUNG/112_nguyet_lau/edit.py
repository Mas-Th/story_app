from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'07_tai_lieu_va_quy_trinh_agent'))
import layout
import json, wave, re, textwrap
ROOT=Path(__file__).resolve().parents[2]
FRONT=ROOT/"02_frontend_remotion"
OUT=layout.output("nguyet-lau")
scenes=json.loads((OUT/"timeline.json").read_text())["scenes"]
def duration(s):
    with wave.open(str(layout.physical(s['audio']))) as w: return w.getnframes()/w.getframerate()
dur=list(map(duration,scenes))
# Camera moves, normalized focal points. Keep the faces clear of the subtitle track.
cuts=[
 (4,1,1.13,.56,.57),(0,1.01,1.12,.49,.24),(0,1.36,1.17,.48,.21),
 (1,1.02,1.17,.46,.26),(1,1.50,1.31,.55,.59),(1,1.29,1.10,.29,.20),
 (2,1.02,1.15,.45,.42),(2,1.46,1.25,.30,.23),(2,1.35,1.45,.5,.6),
 (3,1.18,1,.27,.31),(4,1.48,1.78,.60,.58),(3,1.26,1.47,.23,.2),
 (5,1,1.17,.37,.33),(5,1.52,1.32,.21,.25),(2,1.36,1.16,.42,.35),
 (5,1.25,1.08,.91,.32),(6,1,1.14,.56,.56),(6,1.65,1.42,.58,.48),
 (6,1.48,1.18,.12,.33),(4,1.39,1.01,.89,.54),(7,1.03,1.11,.54,.28),
 (7,1.53,1.26,.18,.36),(7,1.34,1.12,.58,.23),(8,1.14,1,.47,.41)]
weights=[1,1,1.4,1,1.2,1.5,1,1,1.45,1,1,1.35,.85,.9,.7,.75,.75,.6,1,2,1.15,1.5,1.8,1]
gap=(180-4.25-4.3-sum(dur))/sum(weights[:-1])
if gap<0: raise ValueError("Lời đọc quá dài cho bản 180 giây")
t=4.25
shots=[];subs=[]
def stamp(t):
    cs=round(t*1000)
    return f"00:{cs//60000:02}:{cs//1000%60:02},{cs%1000:03}"
for i,(s,d,c) in enumerate(zip(scenes,dur,cuts,strict=True)):
    n,a,b,x,y=c
    start=round((t-.42)*30) if i else 0
    shots.append(dict(at=start,voice=t,duration=d,image=f"asset/nguyet-lau/{s['id']}.jpg",art=n,a=a,b=b,x=x,y=y))
    words=s["caption"].split()
    def weight(w):return 1+.32*(w[-1] in ',.')+.28*(w[-1] in '.?')
    total=sum(map(weight,words))
    pos=0
    while pos<len(words):
        remain=len(words)-pos
        k=min(remain,11)
        if remain>12:
            opts=[j for j in range(5,min(13,remain-3)) if words[pos+j-1][-1] in ',.?']
            k=min(opts,key=lambda j:abs(j-9)) if opts else round(remain/round(remain/10))
        else:k=remain
        line=' '.join(words[pos:pos+k])
        if len(line)>48: line='\n'.join(textwrap.wrap(line,width=max(29,len(line)//2+4),break_long_words=False))
        st=t+sum(map(weight,words[:pos]))/total*d
        pos+=k
        end=t+sum(map(weight,words[:pos]))/total*d
        subs.append(f"{len(subs)+1}\n{stamp(st)} --> {stamp(end)}\n{line}\n")
    t+=d+weights[i]*gap
(OUT/'film.json').write_text(json.dumps({'shots':shots},indent=2))
(OUT/'film.srt').write_text('\n'.join(subs)+'\n')
print(len(subs),'captions. Last speech ends',shots[-1]['voice']+dur[-1])
