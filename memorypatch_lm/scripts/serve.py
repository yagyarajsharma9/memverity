from __future__ import annotations

import argparse
import json
import re
import sys
import threading
from dataclasses import asdict, dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SRC))

from memorypatch_lm.extractors import extract_fact
from memorypatch_lm.schema import MemoryStatus
from scripts.run_benchmark import build_agent, build_llm_analyzer


@dataclass
class MemoryService:
    agent: Any
    system: str
    model: str
    store_path: Path

    def __post_init__(self) -> None:
        self.store = self.agent.store
        self.store.load_jsonl(self.store_path)
        self.lock = threading.RLock()

    def route(self, text: str) -> dict:
        with self.lock:
            result = self.agent.respond(text)
            if self.system == "memorypatch":
                handled_keys = {
                    event.get("key")
                    for event in result.get("events", [])
                    if event.get("type") == "memory_added"
                }
                handled_keys.update(
                    event.get("patch", {}).get("key")
                    for event in result.get("events", [])
                    if event.get("type") == "patch"
                )
                for sentence in re.split(r"(?<=[.!?])\s+", text):
                    fact = extract_fact(sentence)
                    if fact is None or fact[0] in handled_keys:
                        continue
                    extra = self.agent.respond(sentence)
                    result.setdefault("events", []).extend(extra.get("events", []))
                    handled_keys.add(fact[0])
            self.store.save_jsonl(self.store_path)
            return self._route_response(result)

    def answer(self, question: str) -> dict:
        with self.lock:
            result = self.agent.respond(question)
            return {
                "answer": result["answer"],
                "facts": self._active_facts(),
            }

    def memory(self) -> dict:
        with self.lock:
            buckets = {"active": [], "archived": [], "rejected": []}
            for memory in self.store.memories:
                status = memory.status.value
                if status in buckets:
                    buckets[status].append(asdict(memory))
            return buckets

    def reset(self) -> dict:
        with self.lock:
            self.store.memories.clear()
            self.store.save_jsonl(self.store_path)
            return {"status": "cleared"}

    def health(self) -> dict:
        return {"status": "ok", "agent": self.system, "model": self.model}

    def _active_facts(self) -> dict[str, str]:
        return {
            memory.key: memory.value
            for memory in self.store.memories
            if memory.status == MemoryStatus.ACTIVE
        }

    def _route_response(self, result: dict) -> dict:
        events = result.get("events", [])
        route = "answer_only"
        candidate = None
        reason = "no_memory_action"

        for event in events:
            if event.get("type") == "route":
                route = event.get("route", route)
                candidate = event.get("candidate")
                reason = event.get("reason", reason)
                break

        if route == "answer_only":
            for event in events:
                if event.get("type") == "memory_added":
                    route = "remember"
                    candidate = {
                        "key": event.get("key"),
                        "value": event.get("value"),
                    }
                    reason = "new_fact"
                    break
                if event.get("type") == "patch":
                    patch = event.get("patch", {})
                    route = "update" if patch.get("status") == "accepted" else "reject"
                    candidate = patch
                    reason = patch.get("reason", "verified_patch")
                    break

        return {
            "route": route,
            "candidate": candidate,
            "reason": reason,
            "events": events,
            "answer": result.get("answer", ""),
        }


class MemoryPatchHandler(BaseHTTPRequestHandler):
    service: MemoryService

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        try:
            if path == "/health":
                self._send_json(200, self.service.health())
            elif path == "/memory":
                self._send_json(200, self.service.memory())
            else:
                self._send_json(404, {"error": "not found"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path not in {"/route", "/remember", "/answer", "/reset"}:
            self._send_json(404, {"error": "not found"})
            return

        try:
            body = self._read_json()
            if path in {"/route", "/remember"}:
                text = self._required_string(body, "text")
                self._send_json(200, self.service.route(text))
            elif path == "/answer":
                question = self._required_string(body, "question")
                self._send_json(200, self.service.answer(question))
            elif body.get("confirm") is not True:
                self._send_json(400, {"error": "confirm required"})
            else:
                self._send_json(200, self.service.reset())
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
            self._send_json(400, {"error": str(exc)})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def _read_json(self) -> dict:
        content_length = self.headers.get("Content-Length")
        if content_length is None:
            raise ValueError("JSON body required")
        try:
            length = int(content_length)
        except ValueError as exc:
            raise ValueError("invalid Content-Length") from exc
        if length <= 0:
            raise ValueError("JSON body required")
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(body, dict):
            raise ValueError("JSON body must be an object")
        return body

    @staticmethod
    def _required_string(body: dict, field: str) -> str:
        value = body.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
        return value

    def _send_json(self, status: int, payload: dict) -> None:
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format: str, *args: Any) -> None:
        return


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve MemoryPatch-LM over HTTP")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8079)
    parser.add_argument(
        "--system",
        choices=("memorypatch", "llm_memorypatch", "open_world_llm"),
        default="memorypatch",
    )
    parser.add_argument("--model-name", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--backend", choices=("transformers", "openai"), default="transformers")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--api-key", default="none")
    parser.add_argument("--load-in-4bit", action="store_true")
    parser.add_argument("--force-cpu", action="store_true")
    parser.add_argument("--local-files-only", action="store_true")
    parser.add_argument("--max-new-tokens", type=int, default=128)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--no-guardrails", action="store_true")
    parser.add_argument("--memory-store", type=Path, default=Path("data/memory_store.jsonl"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    analyzer = (
        build_llm_analyzer(args)
        if args.system in {"llm_memorypatch", "open_world_llm"}
        else None
    )
    agent = build_agent(args.system, args, analyzer)
    model = args.model_name if analyzer is not None else "rule-based"
    service = MemoryService(agent, args.system, model, args.memory_store)
    MemoryPatchHandler.service = service
    server = ThreadingHTTPServer((args.host, args.port), MemoryPatchHandler)
    print(
        f"MemoryPatch-LM server on http://{args.host}:{args.port} | "
        f"system={args.system} model={model} | store={args.memory_store}",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
