import unittest

import httpx
from app.main import app
from app.services.contracts import UnknownVoiceError
from app.services.dependencies import get_tts_engine
from app.services.scheduler import Scheduler, get_scheduler


class Fake:
    name = "fake"
    is_loaded = True

    def synthesize(self, *args):
        raise UnknownVoiceError()


class Api(unittest.IsolatedAsyncioTestCase):
    async def test_errors(self):
        queue = Scheduler(per_minute=1)
        app.dependency_overrides[get_scheduler] = lambda: queue
        app.dependency_overrides[get_tts_engine] = Fake
        self.addCleanup(app.dependency_overrides.clear)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            for text, status, code in [
                (" ", 422, "invalid_input"),
                ("a", 422, "unknown_voice"),
                ("b", 429, "rate_limit"),
                ("c" * 131073, 413, "too_large"),
            ]:
                response = await client.post(
                    "/api/v1/tts/generate", json={"text": text}
                )
                self.assertEqual(response.status_code, status)
                body = response.json()
                self.assertEqual(body["error"]["code"], code)
                self.assertEqual(body["request_id"], response.headers["x-request-id"])
                if status == 429:
                    self.assertGreater(int(response.headers["retry-after"]), 0)

    async def test_contract(self):
        schema = app.openapi()
        responses = schema["paths"]["/api/v1/tts/generate"]["post"]["responses"]
        self.assertIn("audio/wav", responses["200"]["content"])
        for code in ("411", "413", "422", "429", "500", "503"):
            self.assertTrue(
                responses[code]["content"]["application/json"]["schema"][
                    "$ref"
                ].endswith("/Problem")
            )
