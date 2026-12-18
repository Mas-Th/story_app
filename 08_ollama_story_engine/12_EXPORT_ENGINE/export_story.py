import json
from contracts_v1 import Job
from story_scenes import scenes
from checkpoint import commit, write


def make_job(folder, s, i, c):
    cast = folder / "voices.json"
    voices = json.loads(cast.read_text()) if cast.exists() else None
    return Job(version=1, id=f"{s.id}-{i:04}", scenes=scenes(c, voices, i))


def export(folder, s, i, c):
    job = make_job(folder, s, i, c)
    jobs = folder / "jobs"
    jobs.mkdir(exist_ok=True)
    path = jobs / (job.id + ".json")
    if path.exists() and Job.model_validate_json(path.read_bytes()) != job:
        raise ValueError("Job đã được sửa. Không ghi đè " + str(path))
    write(path, job.model_dump())
    return path


def manuscript(folder, s, history):
    target = folder / "story.md"
    tmp = target.with_suffix(".tmp")
    tmp.write_text(
        "# "
        + s.title
        + "\n\n"
        + "\n\n".join(
            f"## Chương {i}. {c.title}\n\n{c.prose}" for i, c in enumerate(history, 1)
        )
        + "\n"
    )
    commit(tmp, target)
