"""Tests for the async URL fetcher (pytest + httpx MockTransport)."""

import httpx
import pytest

from fetcher import FetchConfig, extract_title, fetch_all


def test_extract_title():
    assert extract_title("<html><head><title>Hello World</title></head></html>") == "Hello World"
    assert extract_title("<TITLE>  Spaced\nTitle </TITLE>") == "Spaced Title"
    assert extract_title("<html><body>No title here</body></html>") is None


def test_extract_title_empty():
    assert extract_title("<title></title>") is None


def test_fetch_all_uses_concurrency(monkeypatch):
    import asyncio

    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, text="<title>Page</title>")

    transport = httpx.MockTransport(handler)
    client = httpx.AsyncClient(transport=transport)

    # Patch the client factory inside fetch_all by patching httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client)

    results = asyncio.run(
        fetch_all(
            ["https://example.com/a", "https://example.com/b"],
            FetchConfig(max_concurrency=2),
        )
    )
    assert len(results) == 2
    assert all(r.status == 200 and r.title == "Page" for r in results)
    assert sorted(seen) == ["https://example.com/a", "https://example.com/b"]
