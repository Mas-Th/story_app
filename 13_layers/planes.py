"""Preserve alpha and map declared layers to stable public assets."""
from functools import partial
from pathlib import Path
from PIL import Image, ImageOps
from checkpoint import digest


def normalize(source, out):
    with Image.open(source, formats=["PNG"]) as im:
        if im.is_animated or im.width * im.height > 36_000_000 or min(im.size) < 128:
            raise ValueError(f"Lớp PNG không hợp lệ: {source.name}")
        plane = ImageOps.fit(ImageOps.exif_transpose(im).convert("RGBA"),
                             (1280, 720), method=Image.Resampling.LANCZOS)
        low, high = plane.getchannel("A").getextrema()
        if low == 255 or high == 0:
            raise ValueError(f"Lớp cần vùng trong suốt và vùng hiển thị: {source.name}")
        plane.save(out, "PNG")


def prepare(scene, assets, pictures, hashes, state, source):
    if not scene.direction:
        return
    for i, layer in enumerate(scene.direction.layers):
        key = f"{scene.id}/{i}"
        path = assets / f"{scene.id}_{i}.png"
        original = source(layer.image)
        hashes.append(state.produce("layer/" + key, [digest(original), digest(Path(__file__))],
                                    path, partial(normalize, original)))
        pictures[key] = path.relative_to(assets.parents[1]).as_posix()


def resolve(scene, pictures):
    if not scene.direction:
        return None
    data = scene.direction.model_dump()
    for i, layer in enumerate(data["layers"]):
        layer["image"] = pictures[f"{scene.id}/{i}"]
    return data
