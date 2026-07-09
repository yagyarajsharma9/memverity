# MemoryPatch-LM Environment And Location Map

Last updated: 2026-07-06

This file records exact local paths so another LLM or future session can resume without guessing.

## Project Location

Project root:

```text
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm
```

Source code:

```text
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\src\memorypatch_lm
```

Scripts:

```text
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\scripts
```

Datasets:

```text
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\data
```

Experiment outputs:

```text
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\outputs
```

## Conda Environment

Environment name:

```text
ad_research
```

Environment root:

```text
C:\Users\yagya\.conda\envs\ad_research
```

Python executable:

```text
C:\Users\yagya\.conda\envs\ad_research\python.exe
```

Use this format for commands:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_source_verification_demo.py
```

Do not use a random `python` command unless the environment is activated.

## Python Package Location

Main site-packages folder:

```text
C:\Users\yagya\.conda\envs\ad_research\Lib\site-packages
```

Observed package files:

```text
torch:
C:\Users\yagya\.conda\envs\ad_research\Lib\site-packages\torch\__init__.py

transformers:
C:\Users\yagya\.conda\envs\ad_research\Lib\site-packages\transformers\__init__.py

accelerate:
C:\Users\yagya\.conda\envs\ad_research\Lib\site-packages\accelerate\__init__.py
```

Verified versions:

```text
torch 2.12.0+cu126
transformers 4.46.0
accelerate 1.14.0
CUDA available: True
GPU: NVIDIA GeForce RTX 4050 Laptop GPU
```

Known missing package:

```text
bitsandbytes is not installed.
4-bit mode is not ready until bitsandbytes is installed.
```

## Hugging Face / Qwen Model Location

Model:

```text
Qwen/Qwen2.5-1.5B-Instruct
```

Model status:

```text
Downloaded and cached locally.
Verified with local_files_only=True.
```

Hugging Face cache root:

```text
C:\Users\yagya\.cache\huggingface
```

Hugging Face hub cache:

```text
C:\Users\yagya\.cache\huggingface\hub
```

Qwen model cache folder:

```text
C:\Users\yagya\.cache\huggingface\hub\models--Qwen--Qwen2.5-1.5B-Instruct
```

Qwen snapshot hash:

```text
989aa7980e4cf806f80c7fef2b1adb7bc71aa306
```

Qwen snapshot folder:

```text
C:\Users\yagya\.cache\huggingface\hub\models--Qwen--Qwen2.5-1.5B-Instruct\snapshots\989aa7980e4cf806f80c7fef2b1adb7bc71aa306
```

Qwen refs file:

```text
C:\Users\yagya\.cache\huggingface\hub\models--Qwen--Qwen2.5-1.5B-Instruct\refs\main
```

That refs file contains:

```text
989aa7980e4cf806f80c7fef2b1adb7bc71aa306
```

Use this flag for all Qwen runs:

```text
--local-files-only
```

This prevents unnecessary network checks/download attempts.

## Important Project Docs

Project direction:

```text
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\UPDATED_GOAL.txt
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\PROJECT_SPEC_CORRECTED.txt
```

Handoff:

```text
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\LLM_HANDOFF_README.md
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\TECHNICAL_STATE.md
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\NEXT_STEPS.md
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\ENVIRONMENT_LOCATIONS.md
```

Commands and experiment history:

```text
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\RUN_COMMANDS.md
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm\EXPERIMENT_NOTES.md
```

## Current Main Commands

Compile check:

```powershell
cd C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm

& "C:\Users\yagya\.conda\envs\ad_research\python.exe" -m py_compile `
  scripts\generate_benchmark.py `
  scripts\run_benchmark.py `
  scripts\compare_results.py `
  scripts\run_consolidation_demo.py `
  scripts\run_text_ingestion_demo.py `
  scripts\run_source_verification_demo.py `
  src\memorypatch_lm\__init__.py `
  src\memorypatch_lm\agent.py `
  src\memorypatch_lm\extractors.py `
  src\memorypatch_lm\knowledge.py `
  src\memorypatch_lm\llm_backend.py `
  src\memorypatch_lm\memory.py `
  src\memorypatch_lm\patches.py `
  src\memorypatch_lm\schema.py
```

Qwen cached model check:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" -c "from transformers import AutoTokenizer; model='Qwen/Qwen2.5-1.5B-Instruct'; tok=AutoTokenizer.from_pretrained(model, local_files_only=True, trust_remote_code=True); print('Qwen cached:', model); print('tokenizer vocab:', len(tok))"
```

Expected:

```text
Qwen cached: Qwen/Qwen2.5-1.5B-Instruct
tokenizer vocab: 151665
```

Latest source verification demo:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_source_verification_demo.py
```

Expected:

```text
added=1
updated=1
archived=1
rejected=2
```

## Cleanup Notes

Safe to delete:

```text
__pycache__ folders
```

Do not delete without explicit user request:

```text
data\*.jsonl
outputs\*.json
PROJECT_SPEC_CORRECTED.txt
UPDATED_GOAL.txt
EXPERIMENT_NOTES.md
RUN_COMMANDS.md
LLM_HANDOFF_README.md
TECHNICAL_STATE.md
NEXT_STEPS.md
ENVIRONMENT_LOCATIONS.md
```
