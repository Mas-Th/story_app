"""Validate the film separately from the base preparation checkpoint."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'07_tai_lieu_va_quy_trinh_agent'))
import layout
import json,subprocess,sys
import numpy as np,soundfile as sf
root=Path(__file__).resolve().parents[2]/'02_frontend_remotion'
out=layout.output("nguyet-lau")
movie=Path(sys.argv[1]) if len(sys.argv)>1 else out/'final.mp4'
streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',movie]))['streams']
assert [s['codec_name'] for s in streams]==['h264','aac']
assert all(float(s['duration'])==180 for s in streams)
assert int(streams[0]['nb_frames'])==5400
wave=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',movie,'-ac','1','-ar','48000','-f','f32le','-']),dtype='<f4')
corr=[]
for shot in json.loads((out/'film.json').read_text())['shots']:
    start=round(shot['voice']*48000)
    audio,rate=sf.read(root/'public'/shot['image'].replace('.jpg','.wav'))
    corr.append(round(float(np.corrcoef(audio,wave[start:start+len(audio)])[0,1]),4))
if len(corr)!=24 or not all(np.isfinite(c) and c>.65 for c in corr):
    raise ValueError("Không khớp đủ 24 đoạn lời đọc")
print(json.dumps(dict(voice_correlations=corr)))
