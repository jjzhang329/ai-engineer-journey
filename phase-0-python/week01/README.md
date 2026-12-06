# Week 01 — Python + AI Development Environment (Phase 0)

## What this week covers

- Python project structure, type hints, dataclasses, Pydantic
- Virtual environments and `uv`
- `pytest`
- HTTP clients and `asyncio` — the focus of this week:
  `async def`, `await`, `asyncio.gather()`, `asyncio.TaskGroup`

## Build: Async URL Fetcher

Fetches 100 URLs concurrently, extracts each page's `<title>`,
and saves the results as JSON.

## Run it

```bash
cd week01
uv sync
uv run python -m fetcher.main
```

This fetches the URLs in `urls.txt` (100 sample URLs) with a
concurrency limit of 20 and writes `results.json`.

## Test it

```bash
uv run pytest
```

## Definition of done

- [ ] Can create a Python project
- [ ] Comfortable with type hints
- [ ] Can write pytest tests
- [ ] Understand async/await
- [ ] Built async URL fetcher
- [ ] README written
