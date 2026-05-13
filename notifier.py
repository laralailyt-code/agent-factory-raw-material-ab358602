"""Push to Slack #procurement-alerts + Telegram fallback."""
from __future__ import annotations
import os
import httpx
from risk_scorer import RiskSnapshot


def push_alerts(snap: RiskSnapshot) -> None:
    msg = _format(snap)
    _push_slack(msg)
    _push_telegram(msg)


def _format(snap: RiskSnapshot) -> str:
    lines = ["🚨 原物料風險警報"]
    for d in snap.deltas:
        arrow = "↗" if d.pct_change > 0 else "↘"
        lines.append(f"• {d.material}  {d.old_level} → {d.new_level}  {arrow}{abs(d.pct_change):.1f}%")
    return "\n".join(lines)


def _push_slack(text: str) -> None:
    url = os.getenv("SLACK_WEBHOOK_URL")
    if not url:
        return
    httpx.post(url, json={"text": text}, timeout=10.0)


def _push_telegram(text: str) -> None:
    token = os.getenv("TG_BOT_TOKEN")
    chat_id = os.getenv("TG_CHAT_ID")
    if not (token and chat_id):
        return
    httpx.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=10.0,
    )
