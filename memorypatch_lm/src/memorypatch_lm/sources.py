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

    A Source yields Documents. The free/offline pipeline uses LocalFolderSource
    (no network). WebSearchSource is a fully keyless live-search backend built on
    stdlib only (urllib) — no paid API, no extra packages.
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
    """Keyless live web/search ingestion, stdlib only (urllib, no API key).

    Engines (pass via ``engines`` tuple; unknown names are skipped):
      - web / blog : DuckDuckGo lite HTML (keyless).
      - github     : GitHub public Search API (unauthenticated; ~10 req/min
                     rate limit on the search endpoint).
      - arxiv      : arXiv Atom API (keyless, academic).
      - wikipedia / wiki : Wikipedia search API (keyless).
      - stackoverflow : Stack Exchange API (keyless, with quota).
      - reddit     : Reddit JSON search (best-effort; often 429s).
      - onion      : Ahmia clearnet search surfacing .onion links. NOTE: only
                     the index is queried over clearnet; dereferencing .onion
                     pages needs a Tor SOCKS proxy, which this environment lacks.

    Rate limits: GitHub search is the tightest (unauthenticated 10 req/min).
    Each engine is isolated in try/except — a failure for one engine is printed
    and skipped; the pipeline continues with whatever was retrieved.
    """

    def __init__(
        self,
        query: str,
        engines: tuple[str, ...] = ("web", "github", "arxiv", "wikipedia"),
        max_results: int = 4,
        timeout: int = 15,
    ) -> None:
        self.query = query
        self.engines = tuple(e.lower() for e in engines)
        self.max_results = max_results
        self.timeout = timeout

    def collect(self) -> list[Document]:
        """Run every requested engine; aggregate Documents; skip failures."""
        dispatch = {
            "web": self._duckduckgo,
            "blog": self._duckduckgo,
            "github": self._github,
            "arxiv": self._arxiv,
            "wikipedia": self._wikipedia,
            "wiki": self._wikipedia,
            "stackoverflow": self._stackoverflow,
            "reddit": self._reddit,
            "onion": self._onion,
        }
        docs: list[Document] = []
        for e in self.engines:
            fn = dispatch.get(e)
            if fn is None:
                print(f"[WebSearchSource] unknown engine '{e}' skipped")
                continue
            try:
                docs.extend(fn(self.query, self.max_results))
            except Exception as exc:  # network/parse/rate-limit -> skip, don't crash
                print(f"[WebSearchSource] engine '{e}' failed: {exc}")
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

    def _arxiv(self, query: str, max_results: int) -> list[Document]:
        import re
        import urllib.parse
        import urllib.request
        import xml.etree.ElementTree as ET

        url = ("https://export.arxiv.org/api/query?search_query=all:"
               + urllib.parse.quote(query) + "&max_results=" + str(max_results))
        req = urllib.request.Request(url, headers={"User-Agent": "MemoryPatchLM"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = resp.read().decode("utf-8", "ignore")
        ns = {"a": "http://www.w3.org/2005/Atom"}
        root = ET.fromstring(data)
        docs: list[Document] = []
        for entry in root.findall("a:entry", ns):
            title = (entry.findtext("a:title", default="", namespaces=ns) or "").strip()
            summary = (entry.findtext("a:summary", default="", namespaces=ns) or "").strip()
            id_url = (entry.findtext("a:id", default="", namespaces=ns) or "").strip()
            text = (title + ". " + re.sub(r"\s+", " ", summary)).strip()
            if not text:
                continue
            docs.append(Document(
                text=text,
                source_name="arxiv",
                source_url=id_url,
                source_type="arxiv",
            ))
        return docs

    def _wikipedia(self, query: str, max_results: int) -> list[Document]:
        import json
        import re
        import urllib.parse
        import urllib.request

        url = ("https://en.wikipedia.org/w/api.php?"
               + urllib.parse.urlencode({
                   "action": "query", "list": "search",
                   "srsearch": query, "format": "json",
                   "srlimit": max_results,
               }))
        req = urllib.request.Request(url, headers={"User-Agent": "MemoryPatchLM"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "ignore"))
        docs: list[Document] = []
        for r in data.get("query", {}).get("search", []):
            title = r.get("title", "")
            snippet = re.sub(r"<[^>]+>", "", r.get("snippet", "")).strip()
            text = (title + ". " + snippet).strip()
            if not text:
                continue
            link = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
            docs.append(Document(
                text=text,
                source_name="wiki_" + title,
                source_url=link,
                source_type="wikipedia",
            ))
        return docs

    def _stackoverflow(self, query: str, max_results: int) -> list[Document]:
        import json
        import re
        import urllib.parse
        import urllib.request

        url = ("https://api.stackexchange.com/2.3/search/advanced?"
               + urllib.parse.urlencode({
                   "order": "desc", "sort": "relevance", "q": query,
                   "site": "stackoverflow", "pagesize": max_results,
                   "filter": "withbody",
               }))
        req = urllib.request.Request(url, headers={"User-Agent": "MemoryPatchLM"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "ignore"))
        docs: list[Document] = []
        for it in data.get("items", []):
            title = it.get("title", "")
            body = re.sub(r"<[^>]+>", "", it.get("body", "")).strip()
            link = it.get("link", "")
            text = (title + ". " + re.sub(r"\s+", " ", body)[:600]).strip()
            if not text:
                continue
            docs.append(Document(
                text=text,
                source_name="so_" + str(it.get("question_id", "")),
                source_url=link,
                source_type="stackoverflow",
            ))
        return docs

    def _reddit(self, query: str, max_results: int) -> list[Document]:
        import json
        import re
        import urllib.parse
        import urllib.request

        url = ("https://old.reddit.com/search.json?"
               + urllib.parse.urlencode({"q": query, "limit": max_results, "raw_json": 1}))
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/124.0 Safari/537.36",
        })
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "ignore"))
        docs: list[Document] = []
        for c in data.get("data", {}).get("children", []):
            d = c.get("data", {})
            title = d.get("title", "")
            selftext = re.sub(r"<[^>]+>", "", d.get("selftext", "")).strip()
            permalink = d.get("permalink", "")
            text = (title + ". " + re.sub(r"\s+", " ", selftext)[:600]).strip()
            if not text:
                continue
            docs.append(Document(
                text=text,
                source_name="reddit_" + str(d.get("id", "")),
                source_url="https://www.reddit.com" + permalink,
                source_type="reddit",
            ))
        return docs

    def _onion(self, query: str, max_results: int) -> list[Document]:
        import re
        import urllib.parse
        import urllib.request

        # Ahmia is a clearnet-accessible search index for Tor hidden services.
        # We only query the index; visiting .onion pages themselves requires Tor.
        url = "https://ahmia.fi/search/?" + urllib.parse.urlencode({"q": query})
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            html = resp.read().decode("utf-8", "ignore")
        links = re.findall(r'href=["\'](https?://[^"\']*\.onion[^"\']*)["\']', html)
        seen: set[str] = set()
        docs: list[Document] = []
        for link in links:
            if link in seen:
                continue
            seen.add(link)
            docs.append(Document(
                text="Tor hidden service (via Ahmia): " + link,
                source_name="onion",
                source_url=link,
                source_type="onion",
            ))
            if len(docs) >= max_results:
                break
        return docs


def collect_sources(sources: Iterable[Source]) -> list[Document]:
    docs: list[Document] = []
    for source in sources:
        docs.extend(source.collect())
    return docs
