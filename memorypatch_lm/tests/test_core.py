from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SRC))

from memorypatch_lm.agent import MemoryPatchAgent, VectorMemoryAgent
from memorypatch_lm.compaction import Compactor
from memorypatch_lm.memory import MemoryStore
from memorypatch_lm.patches import PatchManager
from memorypatch_lm.schema import MemoryStatus, PatchStatus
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
        result = run_scenario(MemoryPatchAgent(), scenario)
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


if __name__ == "__main__":
    unittest.main()
