"""Studio-only composition data, rebuilt from approved sources under pipeline lock."""
import json
import hashlib
import shared_media
import re
import shutil
import sys
import layout
from pathlib import Path
from tempfile import TemporaryDirectory

from checkpoint import commit, digest
from contracts_v1 import Job, Timeline
from video import FRONT

PUBLIC = FRONT / "public"
ROOT = FRONT.parent


def soundtrack(job, source, frames):
    assets = layout.media(job.id, "studio-track.wav").parent
    assets.mkdir(parents=True, exist_ok=True)
    if job.soundtrack == "silk":
        sys.path.insert(0, str(ROOT / "CONG_CU/15_sound"))
        import silk
        cues = [(s["frames"], s.get("speech_frames"), (s.get("direction") or {}).get("cue"))
                for s in json.loads(source.read_bytes())["scenes"]]
        inputs = ["silk", digest(Path(silk.__file__)), frames, cues]
        def build(wav):
            silk.music_track(wav, source, frames)
    else:
        import rain
        inputs = ["rain", digest(Path(rain.__file__))]
        def build(wav):
            rain.music_track(wav, frames)
    key = hashlib.sha256(json.dumps(inputs).encode()).hexdigest()
    with TemporaryDirectory(dir=assets) as tmp:
        wav = Path(tmp) / "music.wav"
        shared_media.cached(key, wav, build)
        track = assets / ("studio-" + digest(wav)[:16] + ".wav")
        shared_media.attach(wav, track)
        return track.relative_to(PUBLIC).as_posix()


def moon(folder):
    source = folder / "mix.wav"
    target = layout.media("nguyet-lau", "film-" + digest(source)[:16] + ".wav")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        with TemporaryDirectory(dir=target.parent) as tmp:
            staged = Path(tmp) / "mix.wav"
            shutil.copyfile(source, staged)
            commit(staged, target)

    def frame(stamp):
        h, m, s, ms = map(int, re.split("[:,]", stamp))
        return round(((60*h+m)*60+s+ms/1000)*30)

    captions = []
    for block in (folder / "film.srt").read_text().strip().split("\n\n"):
        _, times, text = block.split("\n", 2)
        start, end = map(frame, times.split(" --> "))
        captions.append(dict(start=start, end=end, text=text))
    return dict(shots=json.loads((folder / "film.json").read_text())["shots"],
                captions=captions, mix=target.relative_to(PUBLIC).as_posix())


def load(job, inventory):
    folder = layout.output(job.id)
    state = json.loads((folder / "state.json").read_bytes())
    if state["status"] not in ("done", "prepared"):
        raise ValueError("Chưa chuẩn bị xong")
    if Job.model_validate_json((folder / "job.json").read_bytes()) != job:
        raise ValueError("Đã đổi kịch bản")
    inventory.register(job, folder)
    if job.id == "nguyet-lau":
        film = moon(folder)
        film["mix"] = inventory.add(job.id, film["mix"], "mix")
        for shot in film["shots"]:
            shot["image"] = inventory.paths[shot["image"]]
        return {"film": film}
    source = folder / "timeline.json"
    timeline = Timeline.model_validate_json(source.read_bytes())
    props = timeline.model_dump(by_alias=True)
    for scene, original in zip(timeline.scenes, job.scenes, strict=True):
        if (scene.id, scene.caption) != (original.id, original.text):
            raise ValueError("Timeline khác kịch bản")
        paths = [scene.audio, scene.image]
        if scene.direction:
            paths.extend(layer.image for layer in scene.direction.layers)
        for path in filter(None, paths):
            if not path.startswith(f"asset/{job.id}/") or not layout.physical(path).is_file():
                raise ValueError(f"Thiếu hoặc sai tài nguyên {path}")
    if job.soundtrack:
        music = soundtrack(job, source, sum(s.frames for s in timeline.scenes))
        props["music"] = inventory.add(job.id, music, "music/" + job.soundtrack)
    for scene in props["scenes"]:
        for key in ("audio", "image"):
            if scene[key]:
                scene[key] = inventory.paths[scene[key]]
        for layer in (scene.get("direction") or {}).get("layers", []):
            layer["image"] = inventory.paths[layer["image"]]
    return {"timeline": props}


def graphic_labels(src):
    """Load optional, series-specific Studio text without embedding it in the renderer."""
    path = src / "graphic-labels.json"
    if not path.is_file():
        return {}
    labels = json.loads(path.read_bytes())
    if not isinstance(labels, dict) or any(
        key not in {"map", "notebook", "token", "verdict"}
        or not isinstance(lines, list) or not 1 <= len(lines) <= 2
        or not all(isinstance(line, str) and 0 < len(line) <= 42 for line in lines)
        for key, lines in labels.items()
    ):
        raise ValueError(f"Nhãn đồ họa không hợp lệ: {path}")
    return labels


def ai_items(src, number, inventory):
    dest = ROOT / "DATA/01_bo" / src.name / "10_preview_ai"
    manifest = dest / "manifest.json"
    if not manifest.is_file():
        return []
    results = []
    data = json.loads(manifest.read_bytes())
    series = json.loads((src / "series.json").read_bytes())
    if data["series"] != series["id"]:
        raise ValueError("Sai mã bộ trong danh sách AI")
    labels = graphic_labels(src)
    for item in data["items"]:
        n = int(item["chapter"])
        if not 1 <= n <= series["chapters"] or not re.fullmatch("auto-[0-9a-f]{24}", item["job"]):
            raise ValueError("Mã bản xem AI không hợp lệ")
        original = src / ("approved/jobs" if item["origin"] == "approved" else "jobs")
        source = original / f"{series['id']}-{n:04}.json"
        path = dest / f"chuong_{n:02}" / (item["job"] + ".json")
        if not source.is_file() or not path.is_file() or digest(source) != item["source_sha"] or digest(path) != item["job_sha"]:
            print(f"Bỏ qua bản AI cũ của {src.name} chương {n}", file=sys.stderr)
            continue
        job = Job.model_validate_json(path.read_bytes())
        base = Job.model_validate_json(source.read_bytes())
        if job.id != path.stem or [(s.id,s.text) for s in job.scenes] != [(s.id,s.text) for s in base.scenes]:
            raise ValueError("Bản AI khác lời gốc")
        entry = load(job, inventory)
        for scene in entry["timeline"]["scenes"]:
            graphic = item.get("graphics", {}).get(scene["id"])
            if graphic in ("radio", "map", "notebook", "scale", "token", "verdict", "pills", "cart", "lid"):
                scene["graphic"] = graphic
                if graphic in labels:
                    scene["graphicLabels"] = labels[graphic]
        entry.update(id=f"Bo-{number}-AI-{n:02}", title=job.scenes[0].title)
        results.append(entry)
    config = src / "episodes.json"
    if config.is_file():
        size = json.loads(config.read_text())["chaptersPerEpisode"]
        if type(size) is not int or not 2 <= size <= series["chapters"]:
            raise ValueError("Số chương mỗi tập không hợp lệ")
        available = {item["id"] for item in results}
        for first in range(1, series["chapters"] + 1, size):
            end = min(first + size, series["chapters"] + 1)
            parts = [f"Bo-{number}-AI-{n:02}" for n in range(first, end)]
            if all(part in available for part in parts):
                episode = 1 + (first - 1) // size
                results.append(dict(id=f"Bo-{number}-Tap-{episode:02}",
                                    title=f"Tập {episode}", parts=parts))
    return results


def publish(entries):
    groups = []
    inventory = shared_media.Inventory()
    for name, keys in entries.items():
        number, title = name.split("_", 1)
        group = {"name": number + "-" + title.replace("_", "-").title(), "items": []}
        groups.append(group)
        src = layout.SERIES / name
        for file in layout.lessons(src):
            grade = file.parent.parent.name[-2:]
            lesson = file.parent.name[-2:]
            job = Job.model_validate_json(file.read_bytes())
            item = dict(id=f"Bo-{number}-Lop-{grade}-Bai-{lesson}", title=job.scenes[0].title)
            try:
                item.update(load(job, inventory))
            except (OSError, ValueError, KeyError) as exc:
                item["message"] = f"Chưa có bản xem. Dùng ./produce.sh {file.relative_to(ROOT)} --prepare-only"
                print(f"{job.id}: {exc}", file=sys.stderr)
            group["items"].append(item)
        for key in keys:
            single = src / "job.json"
            movie = single.exists() and json.loads(single.read_bytes())["id"] == key
            file = single if movie else src / "approved/jobs" / (key + ".json")
            job = Job.model_validate_json(file.read_bytes())
            chapter = key.rsplit("-", 1)[-1]
            label = "Phim" if movie else "Chuong-" + str(int(chapter)).zfill(2)
            item = {"id": f"Bo-{number}-{label}", "title": job.scenes[0].title}
            try:
                item.update(load(job, inventory))
                if not movie:
                    for scene in item["timeline"]["scenes"]:
                        scene["chapterLabel"] = f"CHƯƠNG {int(chapter):02}  ·  CẢNH"
            except (OSError, ValueError, KeyError) as exc:
                print(f"{key}: {exc}", file=sys.stderr)
                item["message"] = f"Chưa có bản xem phù hợp. Chạy ./preview.sh {number}" + ("" if movie else f" {int(chapter)}")
            group["items"].append(item)
        try:
            group["items"].extend(ai_items(src, number, inventory))
        except (OSError, ValueError, KeyError) as error:
            print(f"Không nạp được bản AI của {name}: {error}", file=sys.stderr)
        if not group["items"]:
            group["items"].append(dict(id=f"Bo-{number}-Chua-co-chuong", title=group["name"],
                                        message="Bộ này chưa có chương đã duyệt."))
    from studio_assets import gallery
    groups.insert(0, gallery(inventory))
    inventory.save()
    dest = FRONT / "src/remotion/01_VIDEO_CONFIG/catalog.ts"
    data = ('import type { StudioGroup } from "./studio-types";\n'
            'export const catalog: StudioGroup[] = ' + json.dumps(groups, ensure_ascii=False, indent=2) + ';\n')
    if not dest.exists() or dest.read_text() != data:
        temp = dest.with_suffix(".tmp")
        temp.write_text(data)
        commit(temp, dest)

    # Ancillary file browser, kept outside the Studio bundle.
    from organize import build
    build(ROOT, entries, groups)
