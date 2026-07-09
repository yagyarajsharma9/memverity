from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass
class Document:
    """A retrievable text unit, the free pipeline's analogue of a search result."""

    text: str
    source_name: str
    source_url: str = ""
    source_type: str = "local_text"
    metadata: dict = field(default_factory=dict)


class Source:
    """Base class for ingestion sources.

    A Source yields Documents. The free/offline pipeline only uses
    LocalFolderSource. WebSearchSource is provided as a clearly-marked stub:
    live search needs a network + paid API, so it is intentionally NOT part of
    the free pipeline (see NEXT_STEPS.md Task 3).
    """

    def collect(self) -> list[Document]:
        raise NotImplementedError


class LocalFolderSource(Source):
    """Reads plain-text documents from a local folder. No network, no cost."""

    def __init__(
        self,
        folder: str | Path,
        patterns: tuple[str, ...] = ("*.txt", "*.md"),
        source_type: str = "local_text",
        recursive: bool = True,
        infer_type: bool = True,
    ) -> None:
        self.folder = Path(folder)
        self.patterns = patterns
        self.source_type = source_type
        self.recursive = recursive
        self.infer_type = infer_type

    def collect(self) -> list[Document]:
        if not self.folder.exists():
            raise FileNotFoundError(f"Local source folder not found: {self.folder}")
        files: list[Path] = []
        for pattern in self.patterns:
            found = self.folder.rglob(pattern) if self.recursive else self.folder.glob(pattern)
            files.extend(found)
        files = sorted({p.resolve() for p in files})
        docs: list[Document] = []
        for path in files:
            text = path.read_text(encoding="utf-8", errors="ignore").strip()
            if not text:
                continue
            source_type = self._infer_type(path.stem) if self.infer_type else self.source_type
            docs.append(Document(
                text=text,
                source_name=path.stem,
                source_url=str(path),
                source_type=source_type,
                metadata={"path": str(path)},
            ))
        return docs

    @staticmethod
    def _infer_type(stem: str) -> str:
        s = stem.lower()
        if "spec" in s or "corrected" in s:
            return "project_spec"
        if "note" in s or "doc" in s:
            return "project_note"
        if "weak" in s or "rumor" in s or "untrusted" in s:
            return "note"
        return "local_text"


class WebSearchSource(Source):
    """Stub for live web/search ingestion.

    Intentionally not implemented in the free offline pipeline: it requires a
    network connection and a paid search API. Slot a backend (e.g. SerpAPI,
    Bing) here later and implement ``collect`` to return ``Document`` objects.
    """

    def __init__(
        self,
        query: str,
        engines: tuple[str, ...] = ("web", "github"),
        max_results: int = 4,
        timeout: int = 15,
    ) -> None:
        self.query = query
        self.engines = tuple(e.lower() for e in engines)
        self.max_results = max_results
        self.timeout = timeout

    def collect(self) -> list[Document]:
        """Free, keyless search via stdlib only (no extra packages, no API key).

        - web/blog: DuckDuckGo lite HTML (keyless).
        - github: public GitHub Search API (unauthenticated, rate-limited).

        Network failures for one engine are reported and skipped; the pipeline
        continues with whatever was retrieved.
        """
        docs: list[Document] = []
        use_web = any(e in self.engines for e in ("web", "blog"))
        use_github = "github" in self.engines

        if use_web:
            try:
                docs.extend(self._duckduckgo(self.query, self.max_results))
            except Exception as exc:  # network/parse failure -> skip, don't crash
                print(f"[WebSearchSource] web search failed: {exc}")

        if use_github:
            try:
                docs.extend(self._github(self.query, self.max_results))
            except Exception as exc:
                print(f"[WebSearchSource] github search failed: {exc}")

        if not docs:
            print("[WebSearchSource] no results retrieved (check network).")
        return docs

    def _duckduckgo(self, query: str, max_results: int) -> list[Document]:
        import json
        import re
        import urllib.parse
        import urllib.request

        url = "https://lite.duckduckgo.com/lite/?" + urllib.parse.urlencode({"q": query})
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            html_text = resp.read().decode("utf-8", "ignore")

        # lite results: each result is an <a class='result-link' ...>title</a>
        # followed by a <td class='result-snippet'>...</td>. href may appear
        # before or after the class attribute, so extract the whole <a> block.
        link_blocks = re.findall(
            r"<a\b[^>]*class=['\"]result-link['\"][^>]*>.*?</a>",
            html_text, re.DOTALL,
        )
        snippets = re.findall(
            r"<td[^>]*class=['\"]result-snippet['\"][^>]*>(.*?)</td>",
            html_text, re.DOTALL,
        )
        snippets = [re.sub(r"<[^>]+>", "", s).strip() for s in snippets]

        docs: list[Document] = []
        for i, block in enumerate(link_blocks[:max_results]):
            href_match = re.search(r"href=['\"]([^'\"]+)['\"]", block)
            href = urllib.parse.unquote(href_match.group(1)) if href_match else ""
            # Unwrap DuckDuckGo's redirect (//duckduckgo.com/l/?uddg=<real>).
            uddg = re.search(r"uddg=([^&]+)", href)
            if uddg:
                href = urllib.parse.unquote(uddg.group(1))
            title = re.sub(r"<[^>]+>", "", block).strip()
            snippet = snippets[i] if i < len(snippets) else ""
            text = f"{title}. {snippet}".strip()
            if not text:
                continue
            docs.append(Document(
                text=text,
                source_name=f"ddg_{i}",
                source_url=href,
                source_type="web",
            ))
        return docs

    def _github(self, query: str, max_results: int) -> list[Document]:
        import json
        import urllib.parse
        import urllib.request

        url = ("https://api.github.com/search/repositories?per_page="
               + str(max_results) + "&q=" + urllib.parse.quote(query))
        req = urllib.request.Request(url, headers={
            "User-Agent": "MemoryPatchLM",
            "Accept": "application/vnd.github+json",
        })
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "ignore"))

        docs: list[Document] = []
        for item in data.get("items", [])[:max_results]:
            text = f"{item.get('full_name', '')}. {item.get('description') or ''}".strip()
            if not text:
                continue
            docs.append(Document(
                text=text,
                source_name=item.get("full_name", "github"),
                source_url=item.get("html_url", ""),
                source_type="github",
            ))
        return docs


def collect_sources(sources: Iterable[Source]) -> list[Document]:
    docs: list[Document] = []
    for source in sources:
        docs.extend(source.collect())
    return docs
