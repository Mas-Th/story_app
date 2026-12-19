"""Compile a sidecar production plan into a normal, self-contained Job v1."""
import argparse
import json
import sys
from pathlib import Path
from typing import Literal

from pydantic import Field

ROOT = Path(__file__).resolve().parents[2]
for module in ("04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh",
               "05_chuyen_doi_hinh_anh_va_kiem_tra", "07_tai_lieu_va_quy_trinh_agent",
               "09_knowledge", "11_characters", "12_environments", "13_layers",
               "14_camera", "15_sound", "16_quality"):
    sys.path.append(str((ROOT if module[:2] in ("04", "05", "07") else ROOT / "CONG_CU") / module))

from contracts_v1 import Focus, Id, Job, Plane, Strict
from intake import read_job
from visual_notes import Note, relevant
from cast_profiles import Character, cast
from locations import Location, locate
from framing import Camera, framing
from sound_plan import Sound
from preflight import inspect_job


class Presets(Strict):
    version: Literal[1]
    cast: dict[Id, Character]
    locations: dict[Id, Location]
    cameras: dict[Id, Camera]
    sounds: dict[Id, Sound]


def resolve(value, table):
    if not isinstance(value, str):
        return value
    if value not in table:
        raise ValueError(f"Không có preset {value}")
    return table[value]


class Cut(Strict):
    mode: Literal["2d", "2.5d"] | None = None
    location: Id | None = None
    characters: list[Id] = []
    layers: list[Plane] = []
    camera: Camera | Id | None = None
    focus: Focus | None = None
    embers: bool = False
    heading: str | None = Field(default=None, min_length=1, max_length=42)
    cue: Literal["bell", "drum", "arrow", "silence"] | None = None


class Plan(Strict):
    version: Literal[2]
    shared: bool = False
    target_seconds: int | None = Field(default=None, ge=1, le=3600)
    mode: Literal["2d", "2.5d"] = "2d"
    location: Id | None = None
    notes: list[Note] = []
    cast: dict[Id, Character] = {}
    locations: dict[Id, Location] = {}
    camera: Camera | Id = Camera()
    sound: Sound | Id = Sound()
    shots: dict[Id, Cut] = {}


def direct(job, plan, new_id, override):
    if new_id in (job.id, "nguyet-lau"):
        raise ValueError("Chọn id sản xuất riêng")
    unknown = set(plan.shots) - {s.id for s in job.scenes}
    if unknown:
        raise ValueError(f"Cảnh không tồn tại: {sorted(unknown)}")
    presets = Presets(version=1, cast={}, locations={}, cameras={}, sounds={})
    if plan.shared:
        presets = Presets.model_validate_json((ROOT / "DATA/02_shared_assets/presets.json").read_bytes())
    sound = resolve(plan.sound, presets.sounds)
    data = job.model_dump()
    data["target_seconds"] = plan.target_seconds or job.target_seconds
    data.update(id=new_id, soundtrack=sound.soundtrack(job))
    for i, (s, row) in enumerate(zip(job.scenes, data["scenes"], strict=True)):
        if s.three or s.direction:
            raise ValueError(f"{s.id}: dùng kịch bản gốc chưa có direction hoặc three")
        cut = plan.shots.get(s.id, Cut())
        loc = locate(cut.location or plan.location, presets.locations | plan.locations)
        actors = cast(cut.characters, presets.cast | plan.cast)
        layers = loc.layers + [a.plane for a in actors if a.plane] + cut.layers
        notes = [s.brief, loc.description, *(a.appearance for a in actors), *relevant(s, plan.notes)]
        row["brief"] = " · ".join(filter(None, notes))
        row["image"] = loc.image or s.image
        row["motion"], framing_data = framing(resolve(cut.camera or plan.camera, presets.cameras), i, s.motion)
        row["direction"] = dict(mode=override or cut.mode or plan.mode,
                                art=loc.art, layers=sorted(layers, key=lambda p:p.depth),
                                voice_gain=sound.voice_gain, focus=cut.focus,
                                embers=cut.embers, heading=cut.heading, cue=cut.cue, **framing_data)
    return Job.model_validate(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--id")
    parser.add_argument("--mode", choices=["2d", "2.5d"])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    job = read_job(args.source)
    if args.plan:
        if not args.id:
            parser.error("Cần --id khi biên dịch")
        job = direct(job, Plan.model_validate_json(args.plan.read_bytes()), args.id, args.mode)
    elif args.id or args.mode or args.out:
        parser.error("Cần --plan để tạo bản mới")
    assets = inspect_job(job)
    if args.out:
        if args.out.suffix != ".json":
            parser.error("Đầu ra cần đuôi .json")
        with args.out.open("x", encoding="utf8") as dest:
            dest.write(job.model_dump_json(indent=2) + "\n")
    print(json.dumps(dict(id=job.id, scenes=len(job.scenes), sources=assets,
                          output=str(args.out) if args.out else None), ensure_ascii=False))


if __name__ == "__main__":
    main()
