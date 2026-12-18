"""Check every declared input before saving a directed job."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import resources
import images
import planes
from checkpoint import digest
from contracts_v1 import Motion

ROOT = Path(__file__).resolve().parents[1]


def inspect_job(job):
    presets = json.loads((ROOT / "06_thu_vien_chuyen_dong/presets.json").read_text())
    sources = {}
    with TemporaryDirectory() as temp:
        for scene in job.scenes:
            if scene.motion not in presets:
                raise ValueError(f"{scene.id}: thiếu camera {scene.motion}")
            Motion.model_validate(presets[scene.motion])
            names = [(scene.image, images.normalize)] if scene.image else []
            if scene.direction:
                names.extend((p.image, planes.normalize) for p in scene.direction.layers)
            for name, normalize in names:
                if (name, normalize) not in sources:
                    source = resources.source(name)
                    normalize(source, Path(temp) / "check")
                    sources[name, normalize] = digest(source)
    return {name: sha for (name, _), sha in sources.items()}
