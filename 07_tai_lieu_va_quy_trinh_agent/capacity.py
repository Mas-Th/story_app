"""Local CPU and RAM budgets shared by CLI and n8n."""

import os
from pathlib import Path


def available():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1048576
    return 0


def budget(name, memory):
    threads = len(os.sched_getaffinity(0))
    render = name == "render"
    ceiling = int(
        os.getenv(
            "YT_RENDER_TABS" if render else "YT_TTS_SERVERS", "8" if render else "4"
        )
    )
    return max(
        1,
        min(
            ceiling,
            threads // (2 if render else 4),
            (memory - 4) // (2 if render else 4),
        ),
    )


def split(total, jobs):
    count = max(1, min(jobs, total))
    return [range(i, total, count) for i in range(count)]
