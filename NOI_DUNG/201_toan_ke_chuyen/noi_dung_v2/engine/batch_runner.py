"""Generate reviewable lesson sources and isolated Job v1 previews. Never enqueue."""
import argparse
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[2]

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def write(path, value):
    body = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != body:
            raise ValueError(f"Refusing to overwrite edited file: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")

def kind(title):
    if any(x in title.lower() for x in ("tam giác", "hình", "góc", "đường tròn", "vuông góc", "song song")):
        return "geometry"
    if any(x in title.lower() for x in ("hàm số", "tiệm cận", "đơn điệu", "cực trị")):
        return "graph"
    if "trục" in title.lower():
        return "diagram"
    return "formula"

def generate(g, item):
    n = item["lesson"]
    title, definition, example, visual = (item[k] for k in ("title", "definition", "example", "visual"))
    k = kind(title)
    def scene(role, heading, narration, label, description, pause):
        return dict(role=role,title=heading,narration=narration,heading=label,pause_ms=pause,
                    visual=dict(kind=k,description=description,labels=[label],reveal="sequential"))
    hook = (f"Mi và Mít cùng khám phá {title.lower()} nhé!" if g <= 5 else
            f"Hôm nay chúng ta tìm hiểu {title.lower()} qua một ví dụ trực quan.")
    return dict(version=1,id=f"toan201-l{g:02}-b{n:02}",grade=g,lesson=n,title=title,
                objective=f"Giải thích kiến thức trọng tâm về {title.lower()} và nhận biết ví dụ.",
                definition=definition,conditions=[],
                scenes=[
                    scene("hook","Khám phá",hook,title,"Giới thiệu chủ đề, chưa hiện đáp án.",600),
                    scene("definition","Kiến thức trọng tâm",definition,title,visual,900),
                    scene("quiz","Thử sức","Quan sát hình minh họa. Em hãy thử giải thích bằng kiến thức vừa học.","Em thử nhé!",visual+" Chưa hiện kết quả.",4000),
                    scene("answer","Đối chiếu ví dụ","Hãy đối chiếu kết quả trên màn hình và giải thích vì sao phù hợp với kiến thức vừa học.",example,visual,1800),
                    scene("summary","Ghi nhớ",definition,title,visual,800)],
                review=dict(math="pending",curriculum="pending",visual="pending"))

def validate(lesson, schema):
    import jsonschema
    jsonschema.validate(lesson, schema)
    roles = [s["role"] for s in lesson["scenes"]]
    if "quiz" in roles and ("answer" not in roles or roles.index("quiz") >= roles.index("answer")):
        raise ValueError("Quiz must precede answer")
    if lesson["id"] != f"toan201-l{lesson['grade']:02}-b{lesson['lesson']:02}":
        raise ValueError("ID mismatch")

def job_for(lesson):
    sys.path.insert(0, str(ROOT / "07_tai_lieu_va_quy_trinh_agent"))
    from contracts_v1 import Job
    template = read(ROOT / "07_tai_lieu_va_quy_trinh_agent/examples/demo.json")
    scenes = [dict(id=f"{lesson['id']}-s{i}",title=s["title"],text=s["narration"],
                   motion="still",pause_ms=s["pause_ms"],speed=1.0,
                   direction=dict(mode="2d",titles="clean",heading=s["heading"] if len(s["heading"]) <= 42 else s["title"]))
              for i,s in enumerate(lesson["scenes"],1)]
    job = dict(version=template["version"],id=lesson["id"],voice_id="Quỳnh Anh",scenes=scenes)
    Job.model_validate(job)
    return job

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--grade", type=int, choices=range(1,13))
    p.add_argument("--all", action="store_true")
    p.add_argument("--validate", action="store_true")
    p.add_argument("--export", action="store_true", help="Export approved jobs only")
    p.add_argument("--preview", action="store_true", help="Export unapproved jobs outside production folders")
    a = p.parse_args()
    schema = read(BASE/"lesson.schema.json")
    rows = []
    seen = set()
    for group in read(BASE/"knowledge.json")["grades"]:
        g = group["grade"]
        if a.grade and g != a.grade:
            continue
        for item in group["lessons"]:
            n = item["lesson"]
            path = BASE/"lessons"/f"lop_{g:02}"/f"bai_{n:02}.json"
            if path.exists():
                lesson = read(path)
            elif a.validate or a.export or a.preview:
                raise FileNotFoundError(path)
            else:
                lesson = generate(g,item)
                validate(lesson,schema)
                write(path,lesson)
            validate(lesson,schema)
            if (lesson["grade"], lesson["lesson"]) != (g,n):
                raise ValueError(f"Source location mismatch: {path}")
            job_for(lesson)
            if lesson["id"] in seen:
                raise ValueError("Duplicate ID")
            seen.add(lesson["id"])
            approved = all(v == "approved" for v in lesson["review"].values())
            row = dict(id=lesson["id"],structure="valid",review=lesson["review"],exported=False)
            if a.preview or (a.export and approved):
                dest = (BASE/"preview_jobs"/lesson["id"]/"job.json" if a.preview else
                        BASE.parent/f"lop_{g:02}"/f"bai_{n:02}"/"job.json")
                write(dest,job_for(lesson))
                row["exported"] = True
            rows.append(row)
    expected = 9 if a.grade else 108
    if len(rows) != expected:
        raise ValueError(f"Expected {expected}, got {len(rows)}")
    print(json.dumps(dict(total=len(rows),approved=sum(all(v=="approved" for v in r["review"].values()) for r in rows),
                          exported=sum(r["exported"] for r in rows),lessons=rows),ensure_ascii=False,indent=2))
    if a.export and not all(r["exported"] for r in rows):
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
