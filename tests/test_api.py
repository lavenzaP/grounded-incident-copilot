import asyncio
import os
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEST_DB = ROOT / ".tmp" / "test-incidents.db"
TEST_DB.parent.mkdir(exist_ok=True)
TEST_DB.unlink(missing_ok=True)
os.environ["DATABASE_PATH"] = str(TEST_DB)

import httpx

from app.main import app


class ApiTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        TEST_DB.unlink(missing_ok=True)

    def test_health_and_analysis_contract(self):
        async def check_api():
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                health = await client.get("/api/health")
                self.assertEqual(200, health.status_code)
                self.assertEqual("ok", health.json()["status"])

                response = await client.post(
                    "/api/analyze",
                    json={
                        "title": "Worker killed during image processing",
                        "logs": "pod=worker-7 reason=OOMKilled memory limit exceeded",
                        "question": "What should the on-call engineer check first?",
                    },
                )
                self.assertEqual(200, response.status_code)
                payload = response.json()
                self.assertEqual("P2", payload["severity"])
                self.assertEqual(
                    "memory-pressure.md", payload["citations"][0]["source"].split("/")[-1]
                )
                self.assertEqual(
                    ["redact", "retrieve", "analyze", "persist"],
                    [step["name"] for step in payload["trace"]],
                )

        asyncio.run(check_api())


if __name__ == "__main__":
    unittest.main()
