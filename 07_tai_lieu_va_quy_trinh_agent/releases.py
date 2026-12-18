"""Append-only MP4 snapshots. Caller owns the pipeline lock."""

import hashlib
import json
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from checkpoint import commit, digest, write


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def atomic_copy(source, dest, checksum):
    with TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp) / "copy.mp4"
        shutil.copyfile(source, staged)
        if digest(staged) != checksum:
            raise ValueError("Bản sao không khớp SHA-256")
        commit(staged, dest)


class Releases:
    def __init__(self, folder):
        self.folder = folder
        self.archive = folder / "versions"
        self.archive.mkdir(exist_ok=True)
        self.final = folder / "final.mp4"

    def ids(self):
        return sorted(
            {
                int(p.stem[1:])
                for p in self.archive.iterdir()
                if re.fullmatch(r"v[0-9]+", p.stem)
            },
            reverse=True,
        )

    def entries(self):
        for number in self.ids():
            name = f"v{number:03d}"
            path = self.archive / (name + ".json")
            if path.is_file():
                record = json.loads(path.read_text())
                if record["version"] != name:
                    raise ValueError(f"Sai mã bản lưu {name}")
                yield record

    def file(self, record):
        return self.archive / (record["version"] + ".mp4")

    def find(self, key):
        for record in self.entries():
            if record["key"] == key:
                path = self.file(record)
                if path.is_file() and digest(path) == record["sha256"]:
                    return record
                print(f"Bỏ qua bản hỏng {record['version']}", flush=True)
        return None

    def save(self, path, key, details):
        name = f"v{max(self.ids(), default=0) + 1:03d}"
        record = {
            "version": name,
            "key": key,
            "sha256": digest(path),
            "created": datetime.now(UTC).isoformat(),
            "details": details,
        }
        for filename in ("job.json", "timeline.json", "film.json"):
            src = self.folder / filename
            if src.exists():
                record[filename] = json.loads(src.read_text())
        subs = self.folder / "film.srt"
        if subs.exists():
            record["subtitles"] = subs.read_text()
        atomic_copy(path, self.file(record), record["sha256"])
        write(self.archive / (name + ".json"), record)
        print(f"Đã lưu {name}", flush=True)
        return record

    def activate(self, record, state):
        path = self.file(record)
        checksum = record["sha256"]
        if digest(path) != checksum:
            raise ValueError(f"Bản lưu hỏng: {path.name}")
        if not self.final.exists() or digest(self.final) != checksum:
            atomic_copy(path, self.final, checksum)
        state.data["active_version"] = record["version"]
        state.steps["render"] = {k: record[k] for k in ("key", "sha256")}
        if "voice_correlations" in record["details"]:
            write(
                self.folder / "film-state.json",
                dict(
                    record["details"],
                    status="done",
                    sha256=checksum,
                    version=record["version"],
                ),
            )
        write(
            self.folder / "current.json",
            {k: record[k] for k in ("version", "key", "sha256")},
        )

    def publish(self, key, state, build):
        record = self.find(key)
        if record:
            print(f"Không cần dựng lại. Dùng {record['version']}.", flush=True)
        else:
            if self.final.exists() and not self.ids():
                raise RuntimeError(
                    "Cần lưu bản cũ trước khi dựng. Xem hướng dẫn chuyển đổi."
                )
            with TemporaryDirectory(dir=self.folder, prefix=".render-") as tmp:
                candidate = Path(tmp) / "candidate.mp4"
                details = build(candidate)
                record = self.save(candidate, key, details)
        self.activate(record, state)
        return record
