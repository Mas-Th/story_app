"""Single-process FIFO access to a local, CPU-bound engine."""

import asyncio
import time
from collections import deque
from functools import lru_cache

from starlette.concurrency import run_in_threadpool

from app.services.contracts import TTSUnavailableError


class Busy(Exception):
    def __init__(self, code, seconds):
        self.code = code
        self.seconds = seconds


class Scheduler:
    def __init__(self, capacity=5, per_minute=30, pause=0.35, timeout=120):
        self.capacity = capacity
        self.limit = per_minute
        self.pause = pause
        self.timeout = timeout
        self.pending = 0
        self.recent = deque()
        self.lock = asyncio.Lock()
        self.next_start = 0.0

    def admit(self):
        now = time.monotonic()
        while self.recent and now - self.recent[0] >= 60:
            self.recent.popleft()
        if len(self.recent) >= self.limit:
            raise Busy("rate_limit", int(60 - now + self.recent[0]) + 1)
        if self.pending >= self.capacity:
            raise Busy("queue_full", 2)
        self.recent.append(now)
        self.pending += 1

    async def run(self, fn, *args):
        self.admit()
        try:
            try:
                await asyncio.wait_for(self.lock.acquire(), self.timeout)
            except TimeoutError as exc:
                raise Busy("queue_timeout", 3) from exc
            try:
                return await self._execute(fn, args)
            finally:
                self.lock.release()
        finally:
            self.pending -= 1

    async def _execute(self, fn, args):
        await asyncio.sleep(max(0, self.next_start - time.monotonic()))
        try:
            for attempt in range(3):
                try:
                    return await run_in_threadpool(fn, *args)
                except TTSUnavailableError:
                    if attempt == 2:
                        raise
                    await asyncio.sleep(2**attempt)
        finally:
            self.next_start = time.monotonic() + self.pause


@lru_cache(maxsize=1)
def get_scheduler():
    return Scheduler()
