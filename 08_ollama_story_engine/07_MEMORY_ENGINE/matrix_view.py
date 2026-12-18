"""Portable chapter-by-chapter state matrix, rebuilt from accepted changes."""

import csv
from checkpoint import commit


def safe(value):
    text = str(value)
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def matrix_csv(folder, events):
    keys = list(dict.fromkeys(key for event in events for key in event["changes"]))
    path = folder / "matrix.csv"
    tmp = folder / "matrix.csv.tmp"
    state = {}
    threads = {}
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Chương",
                *map(safe, keys),
                "Đang mở",
                "Khép lại",
                "Tóm tắt",
                "Biên tập",
                "SHA-256",
            ]
        )
        for e in events:
            state.update(e["changes"])
            threads.update(e["opened"])
            for key in e["closed"]:
                threads.pop(key)
            writer.writerow(
                list(
                    map(
                        safe,
                        [
                            e["number"],
                            *(state.get(k, "") for k in keys),
                            "; ".join(threads.values()),
                            ", ".join(e["closed"]),
                            e["summary"],
                            e["notes"],
                            e["hash"],
                        ],
                    )
                )
            )
    commit(tmp, path)
