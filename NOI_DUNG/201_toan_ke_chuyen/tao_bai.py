"""Tạo job lần đầu, giữ nguyên mọi bản đã tạo nếu lời đọc thay đổi."""
from pathlib import Path
import json,sys
base = Path(__file__).resolve().parent
sys.path.insert(0,str(base.parents[1]/'07_tai_lieu_va_quy_trinh_agent'))
from contracts_v1 import Job
template=json.loads((base.parents[1]/'07_tai_lieu_va_quy_trinh_agent/examples/demo.json').read_text())
blocks=(base/'bai_hoc.txt').read_text().strip().split('\n\n')
assert len(blocks)==12
for n,block in enumerate(blocks,1):
    name,*lines=block.splitlines()
    assert len(lines)==4
    key=f'toan201-l{n:02}-b01'
    scenes=[]
    for step,line in enumerate(lines,1):
        lead,formula,text=line.split('|')
        scenes.append(dict(id=f'{key}-s{step}',title=lead,text=text,motion='still',
            pause_ms=[600,700,3000,1400][step-1],speed=[1.0,1.07,1.12][0 if n<4 else 1 if n<9 else 2],
            direction=dict(mode='2d',titles='clean',heading=formula)))
    job=dict(template,id=key,scenes=scenes,voice_id='Quỳnh Anh')
    Job.model_validate(job)
    folder=base/f'lop_{n:02}/bai_01'
    folder.mkdir(parents=True,exist_ok=True)
    for filename,body in [('job.json',json.dumps(job,ensure_ascii=False,indent=2)+'\n'),
                          ('bai_hoc.md',f'# Lớp {n} · {name}\n\n'+'\n\n'.join(f"## {s['title']}\n\n**{s['direction']['heading']}**\n\n{s['text']}" for s in scenes)+'\n')]:
        path=folder/filename
        if not path.exists():
            path.write_text(body)
        elif path.read_text()!=body:
            raise ValueError(f'Đã có bản khác ở {path}')
print('12 bài, 48 cảnh')
