import asyncio
import unittest
from unittest.mock import Mock, patch

from app.services.contracts import TTSUnavailableError, UnknownVoiceError
from app.services.scheduler import Busy, Scheduler


class Scheduling(unittest.IsolatedAsyncioTestCase):
    async def test_order_and_full(self):
        q = Scheduler(capacity=2, pause=0)
        calls = []
        await q.lock.acquire()
        tasks = [asyncio.create_task(q.run(calls.append, i)) for i in range(2)]
        await asyncio.sleep(0)
        with self.assertRaises(Busy) as result:
            await q.run(calls.append, 3)
        self.assertEqual(result.exception.code, "queue_full")
        q.lock.release()
        await asyncio.gather(*tasks)
        self.assertEqual(calls, [0, 1])
        self.assertEqual(q.pending, 0)

    async def test_retry_and_invalid(self):
        q = Scheduler(pause=0)
        fake = Mock(side_effect=[TTSUnavailableError(), TTSUnavailableError(), "ok"])
        with patch("app.services.scheduler.asyncio.sleep") as sleep:
            self.assertEqual(await q.run(fake), "ok")
            self.assertEqual([c.args[0] for c in sleep.await_args_list][-2:], [1, 2])
        invalid = Mock(side_effect=UnknownVoiceError())
        with self.assertRaises(UnknownVoiceError):
            await q.run(invalid)
        invalid.assert_called_once()

    async def test_rate(self):
        q = Scheduler(per_minute=1)
        await q.run(str, 1)
        with self.assertRaises(Busy) as result:
            await q.run(str, 2)
        self.assertEqual(result.exception.code, "rate_limit")

    async def test_timeout(self):
        q = Scheduler(timeout=0.01)
        await q.lock.acquire()
        with self.assertRaises(Busy) as result:
            await q.run(str, 1)
        self.assertEqual(result.exception.code, "queue_timeout")
        self.assertEqual(q.pending, 0)
