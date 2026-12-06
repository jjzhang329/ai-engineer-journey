"""Async URL fetcher — Week 01 deliverable.

Fetches a list of URLs concurrently with asyncio, extracts each
page's <title>, and saves the results as JSON.

Key ideas from Phase 0:
- `async def` / `await` for non-blocking I/O
- `asyncio.TaskGroup` to run a bounded set of tasks together
- `asyncio.Semaphore` to cap concurrency
- Pydantic models for typed results, dataclasses where a plain
  container is enough
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import ssl
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import httpx
from pydantic import BaseModel, Field

TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


class FetchResult(BaseModel):
    """One URL's fetch outcome, validated by Pydantic."""

    url: str
    status: int | None = None
    title: str | None = None
    error: str | None = None
    elapsed_ms: int = Field(ge=0)


@dataclass
class FetchConfig:
    max_concurrency: int = 20
    timeout_seconds: float = 15.0


def extract_title(html: str) -> str | None:
    """Return the page <title>, or None when there is none."""
    match = TITLE_RE.search(html)
    if not match:
        return None
    return re.sub(r"\s+", " ", match.group(1)).strip() or None


async def fetch_one(
    client: httpx.AsyncClient, url: str, semaphore: asyncio.Semaphore
) -> FetchResult:
    async with semaphore:
        started = time.monotonic()
        try:
            response = await client.get(url, follow_redirects=True)
            elapsed_ms = int((time.monotonic() - started) * 1000)
            return FetchResult(
                url=url,
                status=response.status_code,
                title=extract_title(response.text) if response.status_code == 200 else None,
                elapsed_ms=elapsed_ms,
            )
        except httpx.HTTPError as exc:
            return FetchResult(
                url=url,
                error=f"{type(exc).__name__}: {exc}",
                elapsed_ms=int((time.monotonic() - started) * 1000),
            )


async def fetch_all(urls: list[str], config: FetchConfig) -> list[FetchResult]:
    semaphore = asyncio.Semaphore(config.max_concurrency)
    # trust_env=False + explicit proxy: use the HTTPS_PROXY env var when
    # one is set (e.g. in a sandboxed environment), otherwise connect
    # directly. This avoids httpx choking on exotic no_proxy entries.
    # verify uses the OS default SSL context (honours SSL_CERT_FILE), so
    # corporate/sandbox MITM proxies with a custom CA still verify.
    # Many sites (e.g. Wikipedia) return 403 to httpx's default
    # User-Agent, so identify the client honestly as a learning project.
    async with httpx.AsyncClient(
        timeout=config.timeout_seconds,
        trust_env=False,
        proxy=os.environ.get("HTTPS_PROXY") or None,
        verify=ssl.create_default_context(),
        headers={"User-Agent": "week01-async-url-fetcher/0.1 (learning project; contact: local)"},
    ) as client:
        async with asyncio.TaskGroup() as group:
            tasks = [
                group.create_task(fetch_one(client, url, semaphore))
                for url in urls
            ]
        return [task.result() for task in tasks]


def load_urls(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def main() -> None:
    here = Path(__file__).resolve().parent
    urls = load_urls(here / "urls.txt")
    results = asyncio.run(fetch_all(urls, FetchConfig()))
    out_path = here / "results.json"
    out_path.write_text(
        json.dumps([r.model_dump() for r in results], indent=2),
        encoding="utf-8",
    )
    ok = sum(1 for r in results if r.status == 200)
    print(f"Fetched {len(results)} URLs, {ok} OK → {out_path}")


if __name__ == "__main__":
    sys.exit(main())
