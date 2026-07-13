# API Reference

MemoryPatch-LM is a research prototype; interfaces may change before 1.0.

## Python store API

```python
from pathlib import Path
from memorypatch_lm.memory import MemoryStore

store = MemoryStore()
store.upsert_fact("user.current_city", "Kathmandu", "I live in Kathmandu")
print(store.answer_key("user.current_city"))

store.save_jsonl(Path("memory.jsonl"))
restored = MemoryStore.from_jsonl(Path("memory.jsonl"))
```

`upsert_fact` archives all active records for a key and appends a new record.
For behaviorally verified corrections, use `PatchManager` rather than calling
`upsert_fact` directly.

## Verified patch API

```python
from memorypatch_lm.memory import MemoryStore
from memorypatch_lm.patches import PatchManager

store = MemoryStore()
store.upsert_fact("user.current_city", "Pokhara", "I live in Pokhara")
manager = PatchManager(store)

patch = manager.propose_memory_update(
    key="user.current_city",
    new_value="Kathmandu",
    source_event="Actually, I moved to Kathmandu",
    reason="user_correction",
)
patch = manager.verify_and_apply(patch)
print(patch.status, patch.verification)
```

Accepted patches are recorded in `manager.history`. `manager.rollback(patch_id)`
restores a correction's previous value or reactivates compacted members.

## OpenAI-compatible plugin wrapper

The plugin wrapper expects an OpenAI-compatible `/v1/chat/completions` endpoint:

```python
from memorypatch_lm.plugin import MemoryPatchPlugin

plugin = MemoryPatchPlugin(
    base_url="http://127.0.0.1:8080",
    api_key="none",
    model_name="local-model",
    use_guardrails=True,
)

plugin.remember("My preferred editor is Neovim.")
print(plugin.answer("What editor do I prefer?"))
decision = plugin.route("Actually, I now prefer VS Code.")
```

The wrapper stores memory in-process. It does not automatically persist to disk.

## HTTP service

```bash
memorypatch-serve \
  --host 127.0.0.1 \
  --port 8765 \
  --system memorypatch \
  --memory-store data/memory_store.jsonl
```

### `GET /health`

Returns service status, agent type, and model name.

### `GET /memory`

Returns active, archived, and rejected buckets. Pending knowledge memories are
currently not exposed as a separate HTTP bucket.

### `POST /route` and `POST /remember`

Request:

```json
{"text": "Actually, I moved to Kathmandu."}
```

Both endpoints currently invoke the same routing-and-application operation and
return the route, candidate, reason, events, and answer.

### `POST /answer`

Request:

```json
{"question": "Where do I live?"}
```

Returns the answer and current active facts.

### `POST /reset`

Request:

```json
{"confirm": true}
```

Clears the configured JSONL store. This operation is irreversible at the HTTP
layer; back up the store if archival history must be retained.

## Backend selection

Evaluation scripts accept:

- `--backend transformers` for local Hugging Face models;
- `--backend openai --base-url ...` for llama.cpp, vLLM, Ollama, or another
  compatible server;
- `--local-files-only` to prohibit Hugging Face network resolution;
- `--no-guardrails` for the model-only evaluation condition;
- `--load-in-4bit` when `bitsandbytes` and compatible hardware are available.

## Stability and safety

- Public APIs are alpha and not covered by backward-compatibility guarantees.
- The HTTP API has no authentication or TLS.
- A successful structural patch verification does not establish factual truth.
- Use synthetic data when filing public bugs.
