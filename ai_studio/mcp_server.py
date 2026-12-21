"""Read-only stdio tools for an MCP host. No arbitrary paths, credentials or publishing."""

import asyncio
import functools
import json
from typing import Literal

from mcp.server.fastmcp import FastMCP

from .bridge import ROOT, engine
from .workflow import search

mcp = FastMCP("ContentCreator AI Studio")


def worker(fn):
    @functools.wraps(fn)
    async def wrapped(*args, **kwargs):
        return await asyncio.to_thread(fn, *args, **kwargs)

    return wrapped


@mcp.tool()
def list_formats() -> list[dict]:
    """Return the 61 Studio format identifiers and bilingual titles."""
    rows = json.loads((ROOT / "studio/web/items.json").read_text(encoding="utf8"))
    return [{"code": x["code"], "names": x["names"]} for x in rows]


@mcp.tool()
@worker
def get_skill(code: str, lang: Literal["uk", "en"] = "uk") -> dict[str, object]:
    """Return the Studio guide and editable template for one format, without media payloads."""
    with engine() as studio:
        skill = studio.skill(code, lang)
        for b in skill["template"]["blocks"]:
            for k in ("media", "image"):
                if k in b:
                    b[k] = ""
        return skill


@mcp.tool()
def search_knowledge(source: str, query: str) -> dict[str, str]:
    """Find relevant local passages in user-provided text and retain their line IDs."""
    if len(source) > 120000:
        raise ValueError("Source too long")
    return search(source, query)


@mcp.tool()
@worker
def validate_lesson(lesson: dict) -> dict[str, object]:
    """Check one cc.lesson/1 against its Studio format and structural rules."""
    with engine() as studio:
        studio.validate(lesson)
        template = studio.skill(lesson["code"], lesson["lang"])["template"]
        return {
            "matches": lesson["schema"] == "cc.lesson/1"
            and [x["type"] for x in template["blocks"]]
            == [x["type"] for x in lesson["blocks"]]
        }


@mcp.tool()
@worker
def run_red_team(course: dict) -> dict[str, object]:
    """Return Studio's rule-based audit with instructor keys. Never exports or approves."""
    with engine() as studio:
        return studio.audit(course)


if __name__ == "__main__":
    mcp.run(transport="stdio")
