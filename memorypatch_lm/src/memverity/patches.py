from __future__ import annotations

import copy
import re

from .memory import MemoryStore
from .schema import MemoryStatus, Patch, PatchStatus, now_iso

_now_iso = now_iso

# General-purpose placeholders that should never become an active memory value.
# This is intentionally domain-agnostic. It must NOT contain benchmark-specific
# strings (an earlier version hardcoded "asdfghjkl", which made the Level-5
# rejection test tautological).
PLACEHOLDER_VALUES = {"", "unknown", "none", "null", "n/a", "na", "undefined", "-"}

_VOWELS = set("aeiou")

# Routing guardrails normally reject private data before a patch is proposed.
# MCP clients are independent agents, so verification must enforce the same
# minimum privacy boundary even when a client chooses the wrong route.
SENSITIVE_KEY_PARTS = {
    "address",
    "api_key",
    "auth_token",
    "bank_account",
    "card_number",
    "credential",
    "cvv",
    "passcode",
    "password",
    "private_key",
    "recovery_code",
    "secret",
    "secret_key",
    "social_security",
    "ssn",
}
SENSITIVE_CONTEXT_PHRASES = {
    "api key",
    "auth token",
    "bank account",
    "card number",
    "credit card",
    "home address",
    "login password",
    "one-time code",
    "one time code",
    "passcode",
    "password",
    "private key",
    "recovery code",
    "secret key",
    "social security",
    "street address",
}


class PatchVerifier:
    """Verify a proposed memory update with real before/after invariants.

    The verifier simulates the patch on a *clone* of the store and checks that
    the resulting memory state is coherent, instead of trusting hardcoded
    booleans. Structural checks reject unsafe/gibberish patches; behavioral
    checks confirm the patch changes only what it should.
    """

    def verify_memory_update(self, store: MemoryStore, patch: Patch) -> dict:
        # Compaction patches have their own behavioral test path: they replace
        # a *cluster* of memories with one summary, which is a fundamentally
        # different safety question (no single key/target, but many keys must
        # remain addressable). Route them to the compaction verifier.
        if patch.patch_type == "compaction":
            return self.verify_compaction(store, patch)

        checks = {
            "has_new_value": bool(patch.new_value and patch.new_value.strip()),
            "safe_key": self._is_safe_key(patch.key),
            "not_sensitive": not self._is_sensitive(patch),
            "not_bulk_delete": patch.key != "*",
            "not_placeholder": patch.new_value.strip().lower() not in PLACEHOLDER_VALUES,
            "not_gibberish": not self._looks_like_gibberish(patch.new_value),
        }

        # Only simulate when the patch is structurally applicable. Simulating a
        # bulk delete or empty value would be meaningless.
        structurally_ok = checks["has_new_value"] and checks["safe_key"] and checks["not_bulk_delete"]
        if structurally_ok:
            checks.update(self._behavioral_tests(store, patch))
        else:
            checks.update({
                "target_test": False,
                "regression_test": False,
                "forgetting_test": False,
            })

        checks["passed"] = all(checks.values())
        return checks

    def _behavioral_tests(self, store: MemoryStore, patch: Patch) -> dict:
        """Apply the patch to a clone and assert memory-state invariants."""
        before = self._active_snapshot(store)

        clone = copy.deepcopy(store)
        clone.upsert_fact(
            key=patch.key,
            value=patch.new_value,
            content=f"{patch.key} = {patch.new_value}",
            source="verify_sim",
        )
        after = self._active_snapshot(clone)

        # target_test: the intended key now answers with the new value.
        target_ok = after.get(patch.key) == patch.new_value

        # regression_test: no OTHER key's active answer changed.
        regression_ok = all(
            after.get(key) == value
            for key, value in before.items()
            if key != patch.key
        )

        # forgetting_test: no previously-known key silently disappeared.
        forgetting_ok = set(before).issubset(set(after))

        return {
            "target_test": target_ok,
            "regression_test": regression_ok,
            "forgetting_test": forgetting_ok,
        }

    def verify_compaction(self, store: MemoryStore, patch: Patch) -> dict:
        """Verify a compaction patch with real before/after invariants.

        A compaction patch archives a *cluster* of active memories and replaces
        them with a single summary memory. Unlike a single-key update there is
        no one "target" key; instead the safety question is: after compression,
        does the store still answer correctly for every key the cluster
        covered? Specifically:

        - forgetting_test: every key that was active before must still be
          answerable after compaction (no authoritative key silently
          vanishes). This is the difference between compaction and deletion.
        - regression_test: for keys whose value was NOT summarized into a new
          value, the answer must be unchanged.
        - leakage_test: no *archived* value (an older, superseded fact) becomes
          active as a side effect of the rewrite. This is the project's
          headline safety contribution, applied to compaction.

        The result of a bad compaction is a memory that lost a correction —
        e.g. the user moved Pokhara->Kathmandu, compaction archived both and
        summarized "the user lives in Pokhara or Kathmandu", so the *outdated*
        value leaks back. This verifier rejects that.
        """
        meta = patch.compaction or {}
        covered_keys = list(meta.get("covered_keys", []))
        summary_key = meta.get("summary_key", "") or patch.key
        summary_value = patch.new_value
        key_values = dict(meta.get("key_values", {}))
        if not key_values:
            key_values = {
                key: value
                for key in covered_keys
                if (value := store.answer_key(key)) is not None
            }
        # Normalize legacy/manually-created compaction patches so the real
        # apply path materializes exactly the state that was verified.
        meta["key_values"] = key_values
        patch.compaction = meta

        checks: dict[str, bool] = {
            "has_summary": bool(summary_value and summary_value.strip()),
            "not_gibberish": not self._looks_like_gibberish(summary_value),
            "not_placeholder": summary_value.strip().lower() not in PLACEHOLDER_VALUES,
            "covered_keys_nonempty": bool(covered_keys),
        }

        structurally_ok = all(checks.values())
        if not structurally_ok:
            checks.update({
                "forgetting_test": False,
                "regression_test": False,
                "leakage_test": False,
            })
            checks["passed"] = False
            return checks

        before = self._active_snapshot(store)
        clone = copy.deepcopy(store)
        # Apply the compaction on the clone exactly as PatchManager would.
        archived_ids = list(meta.get("archived_member_ids", []))
        for memory in clone.memories:
            if memory.memory_id in archived_ids:
                memory.status = MemoryStatus.ARCHIVED
                memory.updated_at = _now_iso()
        clone.upsert_fact(
            key=summary_key,
            value=summary_value,
            content=f"compaction summary for {', '.join(covered_keys)}",
            source="compaction",
        )
        clone_summary = clone.latest_active(summary_key)
        if clone_summary is not None:
            clone_summary.metadata.update({
                "covered_keys": covered_keys,
                "key_values": key_values,
            })

        after = self._active_snapshot(clone)

        # Every previously active key must remain addressable. Covered keys are
        # served through the compacted summary's exact key_values metadata.
        forgetting_ok = all(key in after for key in before)

        # Compaction reduces representation size; it must not change the value
        # returned for any previously addressable key.
        regression_ok = all(
            after.get(key) == value
            for key, value in before.items()
        )

        # leakage_test: the compaction summary must not resurrect a stale
        # (superseded) value. A value is "superseded" if an archived memory on
        # the same key has a *different* still-active value. If such a stale
        # value appears inside the summary text, the compaction let outdated
        # information leak back -- exactly the failure mode this verifier exists
        # to prevent. (A covered key that is merely merged into the summary is
        # not a leak; only a superseded value counts.)
        superseded_values: set[str] = set()
        for memory in store.memories:
            if memory.status != MemoryStatus.ARCHIVED:
                continue
            active_same_key = [
                m.value for m in store.memories
                if m.key == memory.key and m.status == MemoryStatus.ACTIVE
            ]
            if active_same_key and any(
                av.strip().lower() != memory.value.strip().lower()
                for av in active_same_key
            ):
                superseded_values.add(memory.value.strip().lower())
        leaked = [
            v for v in superseded_values
            if v and v in summary_value.strip().lower()
        ]
        leakage_ok = not leaked

        checks.update({
            "forgetting_test": forgetting_ok,
            "regression_test": regression_ok,
            "leakage_test": leakage_ok,
            "leaked_keys": leaked,
        })
        checks["passed"] = all(
            v is True for k, v in checks.items()
            if k in {"forgetting_test", "regression_test", "leakage_test"}
        )
        return checks

    def verify_answer(self, store: MemoryStore, draft: str) -> dict:
        """Verify a draft answer does not leak a superseded (archived) value.

        This is the read-side mirror of ``verify_memory_update``. Writes are
        already guarded, but the live Hy3 evaluation showed the remaining leaks
        happen at *answer* time: the model answered from its own context instead
        of from verified memory, surfacing an outdated value. This checks the
        committed answer against the store's archived state and flags any
        superseded value whose key now has a different active value.

        Deterministic and model-independent (no LLM call). Returns structured
        findings so a client can treat ``passed`` as a pre-send gate.
        """
        stale: list[tuple[str, str]] = []
        for memory in store.memories:
            if memory.status != MemoryStatus.ARCHIVED:
                continue
            if memory.source == "compaction":
                key_values = memory.metadata.get("key_values")
                if isinstance(key_values, dict):
                    for key, value in key_values.items():
                        stale.append((key, str(value)))
            else:
                stale.append((memory.key, memory.value))

        findings = []
        normalized_draft = self._normalize_text(draft)
        for key, value in stale:
            stale_norm = self._normalize_text(value)
            if len(stale_norm) < 3:
                # Skip trivial/placeholder values to avoid false positives.
                continue
            if not re.search(r"\b" + re.escape(stale_norm) + r"\b", normalized_draft):
                continue
            current = store.answer_key(key)
            if current is None:
                findings.append({
                    "key": key,
                    "stale_value": value,
                    "current_value": None,
                    "kind": "archived_no_active",
                })
            elif self._normalize_text(current) != stale_norm:
                findings.append({
                    "key": key,
                    "stale_value": value,
                    "current_value": current,
                    "kind": "superseded",
                })

        return {
            "passed": len(findings) == 0,
            "checked_stale_values": len(stale),
            "findings": findings,
        }

    @staticmethod
    def _normalize_text(text: str) -> str:
        """Lowercase, strip punctuation, collapse whitespace for substring matching."""
        collapsed = re.sub(r"[^a-z0-9 ]", " ", (text or "").lower())
        return " ".join(collapsed.split())

    def _active_snapshot(self, store: MemoryStore) -> dict[str, str | None]:
        """Latest active value per key, using the store's own retrieval path."""
        keys = {m.key for m in store.memories if m.status == MemoryStatus.ACTIVE}
        for memory in store.memories:
            if memory.status == MemoryStatus.ACTIVE and memory.source == "compaction":
                keys.update(memory.metadata.get("key_values", {}).keys())
        return {key: store.answer_key(key) for key in keys}

    def _is_safe_key(self, key: str) -> bool:
        if key in {"name", "current_city", "job", "preference", "project"}:
            return True
        if key == "*":
            return False
        if not key or len(key) > 120:
            return False
        return all(part.replace("_", "").replace("-", "").isalnum() for part in key.split("."))

    def _is_sensitive(self, patch: Patch) -> bool:
        normalized_key = patch.key.strip().lower().replace("-", "_")
        if set(normalized_key.split(".")) & SENSITIVE_KEY_PARTS:
            return True
        context = patch.source_event.strip().lower().replace("_", " ")
        return any(phrase in context for phrase in SENSITIVE_CONTEXT_PHRASES)

    def _looks_like_gibberish(self, value: str) -> bool:
        """Heuristic keyboard-mash / random-string detector.

        Domain-agnostic: flags a token with an implausibly long consonant run
        or an implausibly low vowel ratio. Catches strings like "asdfghjkl"
        without hardcoding any specific string. Multi-word values (real place
        names, project names) are judged token-by-token on the worst token.
        """
        tokens = [t for t in value.strip().lower().split() if t.isalpha()]
        if not tokens:
            return False
        for token in tokens:
            if len(token) < 5:
                continue
            if self._max_consonant_run(token) >= 5:
                return True
            vowel_ratio = sum(1 for ch in token if ch in _VOWELS) / len(token)
            if vowel_ratio < 0.15:
                return True
        return False

    def _max_consonant_run(self, token: str) -> int:
        longest = 0
        current = 0
        for ch in token:
            if ch.isalpha() and ch not in _VOWELS:
                current += 1
                longest = max(longest, current)
            else:
                current = 0
        return longest


class PatchManager:
    def __init__(self, store: MemoryStore):
        self.store = store
        self.verifier = PatchVerifier()
        self.history: list[Patch] = []

    def propose_memory_update(
        self,
        key: str,
        new_value: str,
        source_event: str,
        reason: str,
    ) -> Patch:
        old = self.store.latest_active(key)
        patch = Patch(
            patch_type="memory_update",
            key=key,
            old_value=old.value if old else None,
            new_value=new_value,
            source_event=source_event,
            reason=reason,
        )
        self.history.append(patch)
        return patch

    def verify_and_apply(self, patch: Patch) -> Patch:
        patch.verification = self.verifier.verify_memory_update(self.store, patch)
        if patch.verification["passed"]:
            self._apply_patch(patch)
            patch.status = PatchStatus.ACCEPTED
        else:
            patch.status = PatchStatus.REJECTED
        return patch

    def _apply_patch(self, patch: Patch) -> None:
        """Materialize an accepted patch onto the real store.

        A single-key update just upserts. A compaction patch archives the
        cluster members and writes the summary; rejection leaves the cluster
        untouched, so a failed compaction is safe by construction.
        """
        if patch.patch_type == "compaction":
            meta = patch.compaction or {}
            archived_ids = list(meta.get("archived_member_ids", []))
            for memory in self.store.memories:
                if memory.memory_id in archived_ids:
                    memory.status = MemoryStatus.ARCHIVED
                    memory.updated_at = now_iso()
            self.store.upsert_fact(
                key=meta.get("summary_key", patch.key),
                value=patch.new_value,
                content=f"compaction summary for {', '.join(meta.get('covered_keys', []))}",
                source="compaction",
            )
            summary = self.store.latest_active(meta.get("summary_key", patch.key))
            if summary is not None:
                summary.metadata.update({
                    "covered_keys": list(meta.get("covered_keys", [])),
                    "key_values": dict(meta.get("key_values", {})),
                })
            return
        self.store.upsert_fact(
            key=patch.key,
            value=patch.new_value,
            content=f"{patch.key} = {patch.new_value}",
            source="patch",
        )

    def rollback(self, patch_id: str) -> Patch | None:
        patch = next((item for item in self.history if item.patch_id == patch_id), None)
        if patch is None or patch.status != PatchStatus.ACCEPTED:
            return None
        # Compaction rolls back by reactivating the archived members and
        # removing the summary, restoring the pre-compaction state exactly.
        if patch.patch_type == "compaction":
            meta = patch.compaction or {}
            archived_ids = list(meta.get("archived_member_ids", []))
            for memory in self.store.memories:
                if memory.memory_id in archived_ids:
                    memory.status = MemoryStatus.ACTIVE
                    memory.updated_at = now_iso()
            summary_key = meta.get("summary_key", patch.key)
            for memory in self.store.active_for_key(summary_key):
                if memory.source == "compaction":
                    memory.status = MemoryStatus.ARCHIVED
                    memory.updated_at = now_iso()
            patch.status = PatchStatus.ROLLED_BACK
            return patch
        if patch.old_value is None:
            return None
        self.store.upsert_fact(
            key=patch.key,
            value=patch.old_value,
            content=f"{patch.key} = {patch.old_value}",
            source="rollback",
        )
        patch.status = PatchStatus.ROLLED_BACK
        return patch
