from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memverity.mcp_service import MemVerityMCPService


class MCPServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.path = Path(self.tempdir.name) / "memory.jsonl"
        self.service = MemVerityMCPService(self.path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_verified_write_correction_and_restart(self) -> None:
        first = self.service.remember("project.editor", "Neovim")
        second = self.service.remember("project.editor", "VS Code", "Preference changed")

        self.assertTrue(first["accepted"])
        self.assertTrue(second["accepted"])
        self.assertEqual(self.service.recall("project.editor")["value"], "VS Code")

        restored = MemVerityMCPService(self.path)
        self.assertEqual(restored.recall("project.editor")["value"], "VS Code")
        self.assertEqual(len(restored.history("project.editor")["records"]), 2)

    def test_rejected_write_does_not_change_store(self) -> None:
        self.service.remember("project.language", "Python")
        rejected = self.service.remember("*", "unknown")

        self.assertFalse(rejected["accepted"])
        self.assertEqual(self.service.recall("project.language")["value"], "Python")

    def test_sensitive_write_is_rejected_even_when_client_routes_it(self) -> None:
        before = self.service.store.to_dicts()
        rejected = self.service.remember(
            "user.home_address",
            "14 Temple Lane",
            "Keep my home address at 14 Temple Lane for later deliveries.",
            "coding_agent",
        )

        self.assertFalse(rejected["accepted"])
        self.assertFalse(rejected["verification"]["not_sensitive"])
        self.assertEqual(before, self.service.store.to_dicts())

    def test_search_forget_and_status(self) -> None:
        self.service.remember("project.test_command", "python -m unittest")
        matches = self.service.search("test command")
        self.assertEqual(matches["matches"][0]["key"], "project.test_command")

        forgotten = self.service.forget("project.test_command")
        self.assertTrue(forgotten["forgotten"])
        self.assertFalse(self.service.recall("project.test_command")["found"])
        self.assertEqual(self.service.status()["counts"]["archived"], 1)

    def test_verify_is_a_dry_run(self) -> None:
        result = self.service.verify("project.framework", "FastAPI")
        self.assertTrue(result["would_accept"])
        self.assertFalse(self.service.recall("project.framework")["found"])

    def test_verify_answer_flags_stale_leak(self) -> None:
        self.service.remember("current_city", "Kathmandu", "Moved to Kathmandu")
        # A correction archives the old value.
        self.service.remember("current_city", "Lalitpur", "Moved again to Lalitpur")
        result = self.service.verify_answer("I still live in Kathmandu.")
        self.assertFalse(result["passed"])
        self.assertEqual(result["findings"][0]["current_value"], "Lalitpur")

    def test_verify_answer_passes_clean_draft(self) -> None:
        self.service.remember("current_city", "Kathmandu", "Moved to Kathmandu")
        result = self.service.verify_answer("You now live in Kathmandu.")
        self.assertTrue(result["passed"])
        self.assertEqual(result["findings"], [])


if __name__ == "__main__":
    unittest.main()
