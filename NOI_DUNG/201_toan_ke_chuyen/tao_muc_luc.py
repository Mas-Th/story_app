"""Kiểm tra số liệu, tạo trang học ngoại tuyến và lộ trình từng lớp."""
from pathlib import Path
from fractions import Fraction as F
import json, os, hashlib, sys
d=Path(__file__).resolve().parent
root=d.parents[1]
sys.path.insert(0,str(root/'07_tai_lieu_va_quy_trinh_agent'))
import layout
from contracts_v1 import Job
def read(p): return json.loads(p.read_text())
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def close(p,text):
    if not p.exists() or p.read_text()!=text:p.write_text(text)
def formulas():
    assert 2+1==3 and sum([2]*4)==8 and 4*3==12
    assert F(3,4)==F(1,4)*3 and F(25,100)==F(1,4)
    assert -3+5==2 and 2*4==8 and 3**2+4**2==5**2
    assert [(x,y) for x in range(6) for y in range(6) if x+y==5 and 3*x+2*y==12]==[(2,3)]
    # Polynomial coefficients in ascending order.
    assert [4-2**2,2*2,-1]==[0,4,-1]
    def derivative(c):return [i*a for i,a in enumerate(c) if i]
    assert derivative([0,0,1])==[0,2] and 2*2==4 and (3**2-2**2)/(3-2)==5
    assert F(3*6,2)==3**2-0**2==9
    return ['2 + 1 = 3','2 × 4 = 8','4 × 3 = 12','3/4','25% = 1/4','−3 + 5 = 2',
            '2 × 4 = 8','c = √25 = 5','x = 2, y = 3','I(2; 4)','s′(2) = 4','3² − 0² = 9']
answers=[f'{3+2} quả',f'{3*2} quả',f'{5*2} cm²',str(F(8-3,8)),f'{80//4} cây',f'{-4+7} °C',
         f'{F(7,2)*2} km',f'{int((6**2+8**2)**.5)} m',f'{(140-6*20)//10} vé',str(9-(3-3)**2),
         f'{2*3} m/s',f'{4**2} lít']
last=formulas()
lessons=(d/'bai_hoc.txt').read_text().strip().split('\n\n')
plans=(d/'lo_trinh.txt').read_text().strip().split('\n\n')
assert len(plans)==len(lessons)==12
source='https://vmars.net/wp-content/uploads/2025/08/chuong-trinh-giao-duc-pho-thong-mon-toan.pdf'
reference='https://thuvienphapluat.vn/chinh-sach-phap-luat-moi/vn/ho-tro-phap-luat/tu-van-phap-luat/59398/chuong-trinh-giao-duc-pho-thong-2018-mon-toan'
rows=[]
table=[]
for i,plan in enumerate(plans):
    n=i+1
    topic,*tasks,quiz=plan.splitlines()
    question,*choices,index,why=quiz.split('|')
    assert len(tasks)==8 and len(choices)==3 and len(set(choices))==3 and choices[int(index)]==answers[i]
    grade=f'lop_{n:02}'
    folder=d/grade/'bai_01'
    raw=read(folder/'job.json')
    job=Job.model_validate(raw)
    name=lessons[i].splitlines()[0]
    assert job.id==f'toan201-l{n:02}-b01' and len(job.scenes)==4
    for j,sc in enumerate(job.scenes,1):
        assert sc.id==f'{job.id}-s{j}' and sc.direction.heading
        assert [sc.title,sc.direction.heading,sc.text]==lessons[i].splitlines()[j].split('|')
    assert job.scenes[-1].direction.heading==last[i]
    out=layout.output(job.id)
    video=out/'final.mp4'
    seconds=None
    if video.is_file():
        current=read(out/'current.json')
        assert digest(video)==current['sha256'] and read(out/'state.json')['active_version']==current['version']
        assert Job.model_validate(read(out/'job.json'))==job
        shots=read(out/'timeline.json')['scenes']
        assert [s['caption'] for s in shots]==[s.text for s in job.scenes]
        seconds=round(sum(s['frames'] for s in shots)/30)
    elif '--final' in sys.argv:raise FileNotFoundError(video)
    link=os.path.relpath(video,d)
    studio=f'http://127.0.0.1:3000/Bo-201-Lop-{n:02}-Bai-01'
    bullets='\n'.join(f'- [ ] {task}' for task in tasks)
    close(folder.parent/'lo_trinh.md',f'''# Toán lớp {n} · {topic}

[Bài mở đầu · {name}](bai_01/bai_hoc.md) · [Xem MP4](../{link}) · [Studio]({studio})

## Tám mục tiêu để tự kiểm tra

{bullets}

## Tự thử

{question}

<details><summary>Xem lời giải</summary>

**{answers[i]}**. {why}

</details>

Đối chiếu [Chương trình môn Toán]({source}), mục nội dung lớp {n}.
''')
    rows.append(dict(n=n,name=name,topic=topic,goals=tasks,q=question,options=choices,key=int(index),why=why,url=link,seconds=seconds,studio=studio))
    table.append(f'| {n} | [{name}]({link}) | {topic} | {seconds or "…"} | [Mục tiêu]({grade}/lo_trinh.md) · [Lời đọc]({grade}/bai_01/bai_hoc.md) · [Studio]({studio}) |')
close(d/'README.md',f'''# 201 · Toán kể chuyện cùng Mi và Mít

[Mở trình xem và tự luyện](xem_bai.html) · [Nguồn bài học](bai_hoc.txt) · [Mục tiêu và câu hỏi](lo_trinh.txt)

Mỗi lớp có một bài mở đầu. Mi và mèo Mít gặp một tình huống, khám phá cách tính, đợi người xem trả lời rồi kiểm tra kết quả. Dừng video tại phần Thử sức nếu cần thêm thời gian. Bài tự luyện dùng số liệu khác để kiểm tra cách hiểu.

| Lớp | Video | Chủ đề | Giây | Tài liệu |
|---|---|---|---:|---|
{chr(10).join(table)}

## Phạm vi và nguồn

Lộ trình gồm 96 mục tiêu học tập do người biên tập nhóm lại theo [Chương trình GDPT môn Toán 2018]({source}) ban hành kèm [Thông tư 32/2018/TT-BGDĐT]({reference}). Đây là gợi ý ôn tập, chưa bao gồm mọi yêu cầu cần đạt hay chuyên đề tự chọn. Tình huống, số liệu và hình vẽ được soạn riêng. Các hình minh họa có ghi số đo, không dùng thước đo trực tiếp trên màn hình.

## Duy trì

- Mỗi lớp có một thư mục, mỗi bài có một job. Vào [mã minh họa Remotion](../../02_frontend_remotion/src/remotion/04_ELEMENT_ENGINE/MathStory.tsx) để chỉnh hình vẽ. Mã cảnh xác định lớp và bước. Một bài khác cần hình và mã cảnh riêng.
- Chạy `01_backend_tts/.venv/bin/python NOI_DUNG/201_toan_ke_chuyen/tao_bai.py` từ gốc để đối chiếu lời với job. Lệnh giữ nguyên tệp đã tồn tại.
- Chạy `01_backend_tts/.venv/bin/python NOI_DUNG/201_toan_ke_chuyen/tao_muc_luc.py --final` để kiểm tra đáp án, đối chiếu video và cập nhật trang xem. Dùng `./data.sh` để cập nhật Studio.
- Video nằm trong `02_frontend_remotion/output/201_toan_ke_chuyen/lop_XX/bai_01/<id>/`. Trang HTML dùng đường dẫn tương đối và mở tại máy này. Nếu cần gửi một video, lấy đúng tệp final.mp4 trong thư mục của bài.
''')
close(d/'xem_bai.html',(d/'trinh_xem.html.in').read_text().replace('LESSONS_JSON',json.dumps(rows,ensure_ascii=False).replace('<',r'\u003c')))
print('12 bài, 96 mục tiêu, 12 câu tự luyện,',sum(r['seconds'] or 0 for r in rows),'giây (làm tròn từng tập)')
