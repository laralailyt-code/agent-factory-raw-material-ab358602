"""LLM-based event classifier.

Takes a raw event headline, returns:
  - materials affected (NAND / 銅 / 鋼鐵 / 鋰 / 原油 / ...)
  - severity score
  - estimated impact lag in days
"""
from __future__ import annotations
import os
from typing import TypedDict, Optional


class ClassifiedEvent(TypedDict):
    headline: str
    materials: list[str]      # which materials it affects
    severity: float            # 0.0 - 1.0
    impact_lag_days: int       # how soon procurement feels it
    rationale: str             # for audit


SYSTEM = """你是原物料風險分析師。給你一則新聞,判斷影響哪些採購原料、嚴重度、滯後天數。
回 JSON: {materials: [...], severity: 0-1, impact_lag_days: int, rationale: str}"""


# Lazy init — let module import succeed even when ANTHROPIC_API_KEY is unset
# (e.g. on Render free tier before envs are configured).
_client = None  # type: Optional["Anthropic"]  # noqa: F821


def _get_client():
    global _client
    if _client is None:
        if not os.getenv("ANTHROPIC_API_KEY"):
            return None
        from anthropic import Anthropic
        _client = Anthropic()
    return _client


def classify_events(events: list) -> list[ClassifiedEvent]:
    out: list[ClassifiedEvent] = []
    client = _get_client()
    for ev in events:
        if client is None:
            # Demo / no key: deterministic placeholder so the pipeline keeps moving.
            out.append({
                "headline": ev["headline"],
                "materials": [],
                "severity": 0.0,
                "impact_lag_days": 0,
                "rationale": "(no ANTHROPIC_API_KEY · skipped classification)",
            })
            continue
        resp = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=300,
            system=SYSTEM,
            messages=[{"role": "user", "content": ev["headline"]}],
        )
        out.append({
            "headline": ev["headline"], "materials": [], "severity": 0.0,
            "impact_lag_days": 0, "rationale": resp.content[0].text,
        })
    return out
