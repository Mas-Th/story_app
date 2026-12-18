import os
import hashlib
import json
import tempfile
from threading import RLock
from pathlib import Path


def digest(path: Path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def commit(temp, path):
    with temp.open("rb") as stream:
        os.fsync(stream.fileno())
    temp.replace(path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    commit(tmp, path)


class Checkpoint:
    def __init__(self, folder):
        self.lock = RLock()
        self.path = folder / "state.json"
        self.data = (
            json.loads(self.path.read_text())
            if self.path.exists()
            else {"version": 1, "steps": {}}
        )
        self.steps = self.data["steps"]

    def mark(self, status, step, error=None):
        with self.lock:
            self.data.update(status=status, current=step, error=error)
            write(self.path, self.data)
        if not step.startswith("validate/"):
            print(status, step, flush=True)

    def produce(self, name, inputs, path, action):
        key = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
        old = self.steps.get(name, {})
        if old.get("key") == key and path.is_file() and old["sha256"] == digest(path):
            if name in ("picture", "mix"):
                print("Dùng lại", name, flush=True)
            return old["sha256"]
        self.mark("running", name)
        with tempfile.TemporaryDirectory(dir=path.parent, prefix=".step-") as work:
            temp = Path(work) / path.name
            import shared_media
            if shared_media.eligible(path, name):
                shared_media.cached(key, temp, action)
            else:
                action(temp)
            checksum = digest(temp)
            commit(temp, path)
        with self.lock:
            self.steps[name] = {"key": key, "sha256": checksum}
            write(self.path, self.data)
        return checksum
