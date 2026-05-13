"""原物料風險告警 · Agent Factory 自動產出。

每 30 分鐘:
  1. 爬地緣 / 油價 / 天災新聞
  2. LLM 分類事件影響的材料
  3. 計算風險分數
  4. 風險升高就推 Slack / Telegram
"""
from __future__ import annotations
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from apscheduler.schedulers.background import BackgroundScheduler
from contextlib import asynccontextmanager
from fetcher import fetch_all_events
from classifier import classify_events
from risk_scorer import update_scores, get_dashboard, get_dashboard_html
from notifier import push_alerts


sched = BackgroundScheduler()


@sched.scheduled_job("interval", minutes=30, id="risk_pulse")
def pulse() -> None:
    events = fetch_all_events()
    classified = classify_events(events)
    deltas = update_scores(classified)
    if deltas.has_alert():
        push_alerts(deltas)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    sched.start()
    yield
    sched.shutdown()


app = FastAPI(title="原物料風險戰情室", lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
def root() -> HTMLResponse:
    return HTMLResponse(get_dashboard_html())


@app.get("/api/dashboard")
def dashboard() -> dict:
    return get_dashboard()


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}
