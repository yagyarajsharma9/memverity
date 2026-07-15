# MemVerity

MemVerity is a research prototype for verified persistent memory in small
language-model agents. It separates memory-state control from the language
model: the model proposes what a message means, while deterministic code decides
whether a correction or compaction is safe to apply.

```text
message -> route/extract -> propose change -> simulate on clone
        -> verify invariants -> archive old state -> activate new state
```

The project is inference-only. It does not require fine-tuning or LoRA.

## Research question

Can a small frozen LLM use permanent external memory without silently serving
superseded facts after corrections?

The implementation focuses on:

- behavioral patch verification on a deep copy of the memory store;
- archive-don't-delete updates with explicit supersession history;
- verified compaction that preserves original-key addressability;
- separate guardrails-on and guardrails-off evaluation;
- fixed-key, adversarial, open-world, realistic-style, cross-source, and
  STALE-shaped evaluation harnesses;
- local Transformers and OpenAI-compatible model backends;
- a persistent JSONL store and local HTTP service.

## Honest result summary

The memory controller is stronger than the open-world router. These should not
be confused.

| Evaluation | Route | Memory write | Answer | Outdated leakage |
|---|---:|---:|---:|---:|
| Qwen 1.5B, realistic style, guardrails on | 0.613 | 0.298 | 0.526 | 0 |
| Qwen 1.5B, realistic style, guardrails off | 0.375 | 0.149 | 0.105 | 0 |
| Mythos Nano 3B, realistic style, guardrails off | 0.238 | 0.000 | 0.000 | 0 |
| Hy3 live, MemVerity MCP, fresh sessions | 0.988 | 0.426 | 0.263 | 4 |
| Hy3 live, no memory, fresh sessions | 0.988 | 0.000 | 0.000 | 0 |

On the 50-user templated fixed-key benchmark:

| System | Answer accuracy | Stale key resolutions |
|---|---:|---:|
| Verified MemVerity | 1.000 | 0 |
| Simple append memory | 0.455 | 150 |
| Vector append memory | 0.455 | 100 |

Zero leakage is not sufficient evidence of answer quality: a router that writes
nothing also cannot leak stored stale values. The full evidence ledger, honest
evaluation numbers, and evaluation-integrity rules are provided as a separate research archive (datasets, outputs, figures, and
dev/provenance docs) — not in the product tree.

The live Hy3 result used only `tencent/hy3:free`, verified from every provider
response. MemVerity improved exact cross-session answers from 0/19 to 5/19,
but the absolute result remains weak and four answers leaked a superseded value.
The live evaluation JSON and report are provided as a separate research archive.

## Installation

Python 3.10 or newer is required.

```bash
git clone https://github.com/yagyarajsharma9/memverity.git
cd memverity
python -m venv .venv
```

Activate the environment, then install the package:

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

Local Hugging Face Transformers support is optional:

```bash
python -m pip install -e ".[models]"
```

Optional 4-bit Transformers loading requires a compatible platform and:

```bash
python -m pip install -e ".[quantization]"
```

The recorded experiments used `Qwen/Qwen2.5-1.5B-Instruct`. Model weights are
not included in this repository.

## Quick start

Run the deterministic patch-verification benchmark and the compaction demo (no
model download required):

```bash
python scripts/run_verification_benchmark.py
python scripts/run_compaction_demo.py
```

Start the verified MCP memory server for a coding agent (see the MCP section):

```bash
python -m pip install -e ".[mcp]"
memverity-mcp
```

The dataset-generation and evaluation scripts are research tooling kept in
a separate research archive, not in the product tree.

## HTTP service

Start the rule-based local service:

```bash
memverity-serve --host 127.0.0.1 --port 8765 --system memverity
```

Endpoints:

- `GET /health`
- `GET /memory`
- `POST /route`
- `POST /remember`
- `POST /answer`
- `POST /reset` with `{"confirm": true}`

The server is a local research prototype. It has no production authentication;
do not expose it to an untrusted network.

## Coding-agent MCP server

Install the MCP extra and start the local stdio server:

```bash
python -m pip install -e ".[mcp]"
memverity-mcp
```

The server exposes verified `remember`, `verify`, `recall`, `search`, `history`,
`forget`, `status`, and `verify_answer` tools. `verify_answer` checks a draft
reply for leaked superseded (archived) values and should be run before sending
an answer to the user. It works with MCP clients such as Codex, Claude
Code, and OpenCode without a separate LLM backend or network service. Memory is
stored in `.memverity/memory.jsonl` by default and can be moved with the
`MEMVERITY_STORE` environment variable.

See [MCP.md](MCP.md) for copy-paste client configurations and security notes.

## Validation

Fast checks that require no model download:

```bash
python -m unittest discover -s tests -v
python scripts/run_verification_benchmark.py
python scripts/run_canonicalization_tests.py
python scripts/run_cross_source_benchmark.py
python scripts/run_compaction_demo.py
```

Expected core results:

- regression tests: pass (10 tests; the MCP protocol test is skipped unless the
  `mcp` extra is installed);
- patch verification: 10/10;
- canonicalization: 12/12;
- cross-source crafted metrics: all pass;
- compaction: original keys remain retrievable and stale summaries are rejected.

Complete evaluation commands and artifact provenance are in
a separate research archive.

## Repository map

```text
src/memverity/        package implementation (the verified memory controller)
scripts/              product entry points: serve.py + verification/demo scripts
tests/                fast stdlib regression tests
data/sample_corpus/   text used by the product ingestion demos
.memverity/           runtime JSONL memory store (gitignored)
research artifacts  full research datasets, evidence, figures, dev docs, and scripts are provided separately (not in this repository)
MCP.md                coding-agent MCP installation and configuration
```

Architecture details are in [ARCHITECTURE.md](ARCHITECTURE.md). The full evidence
ledger, honest-evaluation numbers, and maintenance history are provided as a separate research archive — the repository ships the product only, not the research.

## Scope and limitations

- Open-world routing is prompt-fragile on the tested small frozen models.
- The realistic-style set is handcrafted, not real-user data.
- Secret detection and source trust are heuristics, not security boundaries.
- The HTTP service is not hardened for public deployment.
- Cross-source consolidation uses evidence rules; only conversational corrections
  and compactions use the behavioral patch verifier.
- STALE/DCR experiments reproduce the shape of those evaluations, not their
  original datasets.

## Citing and contributing

Citation metadata is in [CITATION.cff](CITATION.cff). Cite the software release
and repository URL.

Contributions are welcome under [CONTRIBUTING.md](CONTRIBUTING.md). Please also
read [SECURITY.md](SECURITY.md) before reporting security-sensitive issues.

## License

Released under the [MIT License](LICENSE).
