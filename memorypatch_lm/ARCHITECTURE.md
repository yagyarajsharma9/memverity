# Architecture

MemVerity separates language understanding from memory-state mutation.
The package has four cooperating layers.

## 1. Routing and extraction

`LLMAnalyzer` turns free-form text into structured decisions. It supports:

- a local Hugging Face Transformers backend;
- an OpenAI-compatible HTTP backend;
- optional deterministic question, correction, and preference guardrails;
- fixed-schema fact extraction and open-world subject/attribute candidates;
- knowledge-claim extraction for document ingestion.

Rule agents use the regex extractors in `extractors.py`. They are intentionally
narrow baselines and should not be treated as open-world parsers.

## 2. Memory state

`MemoryStore` owns an append-oriented list of `Memory` records. A record has:

- `memory_id`, key, value, and original content;
- source, confidence, type, timestamps, and metadata;
- status: active, archived, rejected, or pending;
- `supersedes` identifiers for update history.

`upsert_fact` archives every active record for the key and appends the new active
record. JSONL persistence stores the complete history.

## 3. Verified patches

`PatchManager` records proposed memory corrections. `PatchVerifier` deep-copies
the store, applies the proposal only to the copy, and checks observable state:

1. the target key returns the proposed value;
2. unrelated keys retain their values;
3. no previously known key disappears;
4. the key is safe and is not a bulk-delete wildcard;
5. the value is non-empty, non-placeholder, and not likely keyboard mash.

Only a passing patch is applied to the real store. Rejected patches leave the
store unchanged. Accepted correction patches can be rolled back by restoring
the old value as a new active record.

## 4. Verified compaction

`Compactor` clusters active memories with token Jaccard overlap. A cluster is
replaced by a summary record only after the compaction verifier confirms:

- every original key still resolves to its exact pre-compaction value;
- no unrelated key changes;
- no archived superseded value appears in the summary.

One physical summary stores an exact `key_values` map in metadata. This gives
covered keys a virtual address without keeping all original records active.
Rollback reactivates the archived members and archives the summary.

## Agent data flow

```text
text
  -> analyzer.route_open_world
  -> RouteDecision(route, optional candidate)
  -> remember: initial append
     update: PatchManager -> clone verification -> archive + append
     reject/clarify/forget: no mutation
     answer: active projection -> lexical retrieval -> model fallback
```

## Knowledge ingestion flow

```text
local folder / web engine
  -> Document
  -> LLMAnalyzer.extract_knowledge_claims
  -> KnowledgeMemoryManager.verify_source
  -> group by canonical key and evidence
  -> active / archived / pending / rejected records
  -> IngestionAudit
```

Knowledge ingestion is source/evidence verified, not routed through the
behavioral single-update patch verifier. This distinction is intentional and
must be preserved in research claims.

## Baselines

- `NoMemoryAgent`: no persistence.
- `FullContextAgent`: reprocesses full history.
- `SimpleMemoryAgent`: append-only and first-value retrieval.
- `VectorMemoryAgent`: append-only bag-of-words cosine retrieval.
- `DCRBaselineAgent`: timestamp-oriented deterministic baseline.
- `MemVerityAgent`: rule extraction with verified corrections.
- `LLMMemVerityAgent`: fixed-schema LLM extraction with verified corrections.
- `OpenWorldMemVerityAgent`: open-world routing and verified corrections.

## Trust boundaries

- Model JSON is untrusted and parsed defensively.
- Patch verification is a consistency layer, not a semantic truth oracle.
- Secret detection and source trust are heuristics.
- The local HTTP server has no authentication or transport encryption.
- Web ingestion processes untrusted content and should be sandboxed in a
  production deployment.

## MCP integration

`memverity-mcp` is a local stdio MCP server. It exposes the deterministic
memory controller directly, so coding agents do not need a second LLM backend.

```text
Codex / Claude Code / OpenCode
  -> MCP stdio
  -> remember / verify / recall / search / history / forget / status / verify_answer
  -> PatchManager and MemoryStore
  -> project-local .memverity/memory.jsonl
```

Writes pass through `PatchManager`; rejected proposals do not change the JSONL
store. Forgetting archives records rather than physically deleting them.
