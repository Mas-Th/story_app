"""Expose shared artwork, camera moves and available scores in Studio."""
import json
import sys
import os
import wave

from contracts_v1 import Motion
from shared_media import LIB, ROOT, PUBLIC


def shortcuts(cards, tracks):
    """Manage only the generated links to the derived collection."""
    links = {f"tranh/{c['key']}-{c['image'].split('/')[-1][:8]}.jpg": c["image"]
             for c in cards}
    links.update({f"nhac/{name}-{job}-{path.split('/')[-1][:8]}.wav": path for job, (name, path) in tracks.items()})
    for name, path in links.items():
        dest = LIB / name
        if dest.parent.is_symlink():
            raise ValueError("Thư mục liên kết không hợp lệ")
        dest.parent.mkdir(exist_ok=True)
        target = PUBLIC / path
        if dest.is_symlink() and dest.resolve() == target:
            continue
        if not dest.exists() and not dest.is_symlink():
            dest.symlink_to(os.path.relpath(target, dest.parent))


def gallery(inventory):
    sys.path.insert(0, str(ROOT / "CONG_CU/10_director"))
    from direct import Presets
    presets = Presets.model_validate_json((LIB / "presets.json").read_bytes())
    motions = json.loads((ROOT / "06_thu_vien_chuyen_dong/presets.json").read_bytes())
    images, tracks = {}, {}
    for entry in inventory.files.values():
        for use in entry["uses"]:
            if use["step"].startswith("image/"):
                images.setdefault(use["source"], {}).setdefault(entry["path"], set()).add(use["job"])
            if use["step"].startswith("music/"):
                tracks[use["job"]] = (use["step"].split("/")[1], entry["path"])
    labels = {loc.image: (key, loc.description) for key,loc in presets.locations.items() if loc.image}
    cards = []
    for name, variants in sorted(images.items()):
        key, title = labels.get(name, (name, name))
        for path, jobs in variants.items():
            cards.append(dict(key=key, title=title, image=path, jobs=sorted(jobs)))
    shortcuts(cards, tracks)
    items = []
    if cards:
        items.append(dict(id="Kho-Tranh", title="Tranh dùng chung", cards=cards))

    def shot(key, camera, image, text, frames):
        motion = camera.motion or "still"
        return dict(id=key, frames=frames, title=key, caption=text, image=image, audio=None,
                    three=False, motion=Motion.model_validate(motions[motion]).model_dump(by_alias=True),
                    direction=dict(mode="2.5d", grade=camera.grade, titles="subtitle",
                                   travel=camera.travel or 0, art="coast", layers=[], voice_gain=1,
                                   embers=True, heading=key))

    scenes = [shot(key, cam, None, f"{cam.motion}  ·  {cam.grade}  ·  {cam.travel or 0}%", 120)
              for key, cam in presets.cameras.items()]
    if scenes:
        items.append(dict(id="Kho-Camera", title="Máy quay", timeline=dict(version=1, scenes=scenes)))
    for job, (name, path) in sorted(tracks.items()):
        with wave.open(str(PUBLIC / path)) as wav:
            frames = max(1, round(30 * wav.getnframes() / wav.getframerate()))
        from framing import Camera
        scene = shot(name, Camera(motion="still"), None, job, frames)
        items.append(dict(id="Kho-Nhac-" + job.replace("_", "-"), title=name,
                          timeline=dict(version=1, scenes=[scene], music=path)))
    return dict(name="00-Kho-tai-nguyen", items=items)
