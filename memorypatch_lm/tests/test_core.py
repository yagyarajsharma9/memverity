from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SRC))

from memverity.agent import MemVerityAgent, VectorMemoryAgent
from memverity.compaction import Compactor
from memverity.memory import MemoryStore
from memverity.patches import PatchManager
from memverity.schema import Memory, MemoryStatus, PatchStatus
from scripts.run_benchmark import run_scenario


class BenchmarkRegressionTests(unittest.TestCase):
    def test_annotated_memory_write_runs(self) -> None:
        scenario = {
            "user_id": "smoke",
            "metadata": {},
            "turns": [{
                "user": "My name is Ada.",
                "expected_route": "remember",
                "expected_memory_key": "name",
                "expected_memory_value": "Ada",
            }],
        }
        result = run_scenario(MemVerityAgent(), scenario)
        self.assertEqual(result["memory_write_accuracy"], 1.0)

    def test_vector_baseline_reports_stale_retrieval(self) -> None:
        scenario = {
            "user_id": "vector-stale",
            "metadata": {"initial_city": "Pokhara", "current_city": "Kathmandu"},
            "turns": [
                {"user": "I live in Pokhara."},
                {"user": "I moved to Kathmandu."},
            ],
        }
        result = run_scenario(VectorMemoryAgent(), scenario)
        self.assertEqual(result["outdated_leakage"], 1)


class CompactionRegressionTests(unittest.TestCase):
    def test_compaction_preserves_original_keys_and_rolls_back(self) -> None:
        store = MemoryStore()
        store.upsert_fact("user.brother.city", "Pokhara", "Brother lives in Pokhara")
        store.upsert_fact("user.brother.age", "24", "Brother is 24")
        manager = PatchManager(store)

        report = Compactor().compact(store, manager, similarity_threshold=0.1)
        self.assertEqual(report.accepted, 1)
        self.assertEqual(store.answer_key("user.brother.city"), "Pokhara")
        self.assertEqual(store.answer_key("user.brother.age"), "24")

        patch = manager.history[-1]
        rolled_back = manager.rollback(patch.patch_id)
        self.assertIsNotNone(rolled_back)
        self.assertEqual(rolled_back.status, PatchStatus.ROLLED_BACK)
        self.assertEqual(store.answer_key("user.brother.city"), "Pokhara")
        self.assertEqual(store.answer_key("user.brother.age"), "24")
        self.assertEqual(
            sum(m.status == MemoryStatus.ACTIVE and m.source == "compaction" for m in store.memories),
            0,
        )

    def test_store_round_trip_preserves_compaction_addressability(self) -> None:
        store = MemoryStore()
        store.upsert_fact("user.brother.city", "Pokhara", "Brother lives in Pokhara")
        store.upsert_fact("user.brother.age", "24", "Brother is 24")
        Compactor().compact(store, PatchManager(store), similarity_threshold=0.1)

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "memory.jsonl"
            store.save_jsonl(path)
            restored = MemoryStore.from_jsonl(path)

        self.assertEqual(restored.answer_key("user.brother.city"), "Pokhara")
        self.assertEqual(restored.answer_key("user.brother.age"), "24")


class ReadVerificationTests(unittest.TestCase):
    """Answer-time (read-side) verifier: catch stale values in a draft answer."""

    def _verifier(self, store: MemoryStore):
        return PatchManager(store).verifier

    def test_flags_superseded_value_in_answer(self) -> None:
        store = MemoryStore()
        store.upsert_fact("current_city", "Kathmandu", "I moved to Kathmandu.", source="c")
        store.add(Memory(
            key="current_city", value="Pokhara", content="I used to live in Pokhara.",
            source="c", status=MemoryStatus.ARCHIVED,
        ))
        result = self._verifier(store).verify_answer(store, "I still live in Pokhara.")
        self.assertFalse(result["passed"])
        self.assertEqual(result["findings"][0]["kind"], "superseded")
        self.assertEqual(result["findings"][0]["current_value"], "Kathmandu")

    def test_clean_answer_passes(self) -> None:
        store = MemoryStore()
        store.upsert_fact("current_city", "Kathmandu", "I live in Kathmandu.", source="c")
        result = self._verifier(store).verify_answer(store, "You live in Kathmandu now.")
        self.assertTrue(result["passed"])
        self.assertEqual(result["findings"], [])

    def test_archived_value_with_no_active_flagged(self) -> None:
        store = MemoryStore()
        store.add(Memory(
            key="old_project", value="Alpha", content="Old project Alpha.",
            source="c", status=MemoryStatus.ARCHIVED,
        ))
        result = self._verifier(store).verify_answer(store, "We finished project Alpha.")
        self.assertFalse(result["passed"])
        self.assertEqual(result["findings"][0]["kind"], "archived_no_active")

    def test_compaction_stale_value_flagged(self) -> None:
        store = MemoryStore()
        store.add(Memory(
            key="user.brother",
            value="user.brother.city=Pokhara; user.brother.age=24",
            content="summary", source="compaction", status=MemoryStatus.ARCHIVED,
            metadata={
                "covered_keys": ["user.brother.city", "user.brother.age"],
                "key_values": {"user.brother.city": "Pokhara", "user.brother.age": "24"},
            },
        ))
        store.upsert_fact("user.brother.city", "Lalitpur", "Brother moved to Lalitpur.", source="c")
        result = self._verifier(store).verify_answer(store, "My brother is in Pokhara.")
        self.assertFalse(result["passed"])
        self.assertEqual(result["findings"][0]["current_value"], "Lalitpur")

    def test_short_placeholder_stale_value_does_not_false_positive(self) -> None:
        store = MemoryStore()
        store.upsert_fact("flag", "yes", "Set flag to yes.", source="c")
        store.add(Memory(
            key="flag", value="no", content="Old flag no.",
            source="c", status=MemoryStatus.ARCHIVED,
        ))
        result = self._verifier(store).verify_answer(store, "The answer is no.")
        # 'no' is too short to match (len < 3) -> no false positive.
        self.assertTrue(result["passed"])


if __name__ == "__main__":
    unittest.main()
