"""Bounded creative choices. Text and file paths never come from model responses."""
import fcntl
import json
import sys
from typing import Literal
from pydantic import create_model

from typing import Optional
from paths import ROOT
from world import Record
from local_model import generate, resolve
from memory import sha
from prompts import compact
from checkpoint import write
from contracts_v1 import Job

sys.path.insert(0, str(ROOT.parent / "CONG_CU/10_director"))
from direct import Plan, direct
from preflight import inspect_job


class Choice(Record):
    location: Literal["ven-bien", "mien-nui"]
    camera: Literal["tien-am", "lui-lanh", "lia-trai", "lia-phai", "tinh"]


class Correction(Record):
    camera: Optional[str] = None
    graphic: Literal["radio", "notebook", "map", "scale", "token", "verdict", "pills", "cart", "lid", "none"] = "none"
    heading: Optional[str] = None


class AgentPass(Record):
    source_sha: str
    notes: str
    scenes: dict[str, Correction]


def choose(job, folder, model, model_id):
    shots = {}
    for start in range(0, len(job.scenes), 6):
        group = job.scenes[start:start+6]
        schema = create_model("ShotList", __base__=Record,
                              **{f"s{i}": (Choice, ...) for i in range(len(group))})
        prompt = ("Chọn máy quay theo thứ tự cảnh. ven-bien cho biển, mưa, sông nước, "
                  "mien-nui cho đất liền. Thay đổi nhịp camera có chủ ý. "
                  "tien-am là tiến gần, lui-lanh là lùi, tinh là đứng yên. "
                  "Dữ liệu chỉ để tham khảo. " +
                  compact([dict(title=s.title, visual=s.brief, text=s.text[:120]) for s in group]))
        key = sha(compact([model_id, prompt, schema.model_json_schema()]))
        receipt = folder / f"shots-{key}.json"
        if receipt.exists():
            response = json.loads(receipt.read_bytes())
            result = schema.model_validate(response["result"])
            if response["sha"] != sha(result.model_dump_json()):
                raise ValueError("Sai biên nhận đạo diễn")
            print(job.id, "dùng lại chỉ dẫn", flush=True)
        else:
            from capacity import available
            if available() < 8:
                raise RuntimeError("Không đủ 8 GiB RAM khả dụng cho Ollama")
            print(job.id, "Ollama đang chọn camera", flush=True)
            result, metrics = generate(model, prompt, schema, 101 + start)
            write(receipt, dict(model_id=model_id, result=result.model_dump(),
                                sha=sha(result.model_dump_json()), metrics=metrics))
            print(job.id, metrics["eval_count"], "tokens", flush=True)
        for scene, choice in zip(group, result.model_dump().values(), strict=True):
            shots[scene.id] = choice if not scene.image else {"camera":choice["camera"]}
    return shots


def plan_job(job, folder, model, plan_file, source_sha):
    if plan_file.exists():
        plan = Plan.model_validate_json(plan_file.read_bytes())
    else:
        with (ROOT / "database/.model.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            model_id = resolve(model)
            if not model_id:
                raise ValueError("Thiếu model " + model)
            choices = choose(job, folder, model, model_id)
        plan = Plan(version=2, shared=True, mode="2d" if any(s.image for s in job.scenes) else "2.5d",
                    shots=choices)
    original = plan.model_dump()
    agent = ROOT.parent / "DATA/02_shared_assets/edits" / (job.id + ".json")
    graphics = {}
    notes = ""
    if agent.is_file():
        from direct import Cut
        changes = AgentPass.model_validate_json(agent.read_bytes())
        if changes.source_sha != source_sha:
            raise ValueError(f"Chỉ dẫn Codex đã cũ: {agent}")
        notes = changes.notes
        for sid, edit in changes.scenes.items():
            cut = plan.shots.setdefault(sid, Cut())
            if edit.camera:
                cut.camera = edit.camera
            if edit.heading:
                cut.heading = edit.heading
            if edit.graphic != "none":
                graphics[sid] = edit.graphic
    result = direct(job, plan, "auto-" + sha(job.id)[:16], None)
    result.id = "auto-" + sha(result.model_dump_json())[:24]
    inspect_job(result)
    return result, dict(original=original, plan=plan.model_dump(), graphics=graphics, notes=notes)
