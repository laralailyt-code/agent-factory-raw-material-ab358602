"""Aggregate classified events into per-material risk scores + render dashboard.

Production:
  Maintains a rolling window. Emits a delta when any material crosses
  LOW / MID / HIGH thresholds. Reads from Redis populated by fetcher.
Demo (this file):
  Uses canned MATERIAL_INSIGHTS for a believable dashboard at /.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from materials import MATERIALS


@dataclass
class RiskDelta:
    material: str
    old_level: str
    new_level: str
    pct_change: float


@dataclass
class RiskSnapshot:
    scores: dict[str, float] = field(default_factory=dict)
    deltas: list[RiskDelta] = field(default_factory=list)

    def has_alert(self) -> bool:
        return any(d.new_level in ("MID", "HIGH") and d.old_level != d.new_level for d in self.deltas)


def update_scores(classified) -> RiskSnapshot:
    return RiskSnapshot()  # placeholder; real impl reads Redis window


# ---------- Canned demo data ----------

MATERIAL_INSIGHTS = {
    "NAND": {
        "level": "HIGH",
        "pct_change": 12.5,
        "sparkline": [40, 42, 45, 48, 52, 58, 63, 68, 72, 78, 82, 88],
        "ai_insight": "韓國三星 Q3 NAND 出貨量年減 8%,搭配 SK 海力士擴產延後,供給端持續吃緊。預期 12 月合約價將漲 5-8%。",
        "recent_event": "三星 NAND 廠定期維護延長至 11 月底",
        "event_url": "https://www.google.com/search?q=Samsung+NAND+production+延長",
        "action": "建議:NAND 庫存補到 90 天安全水位,鎖 12 月合約價。",
    },
    "銅": {
        "level": "MID",
        "pct_change": 5.2,
        "sparkline": [50, 50, 52, 53, 51, 54, 56, 58, 57, 60, 62, 64],
        "ai_insight": "智利 Codelco 罷工進入第 18 天,銅精礦現貨溢價走高。LME 庫存連 6 週下降,短期偏多。",
        "recent_event": "Codelco Andina 礦區罷工持續發酵",
        "event_url": "https://www.google.com/search?q=Codelco+Andina+strike",
        "action": "建議:鎖定 Q4 銅長單,並評估替代鋁材的可行性。",
    },
    "鋼鐵": {
        "level": "LOW",
        "pct_change": -1.5,
        "sparkline": [60, 59, 58, 58, 57, 56, 55, 56, 55, 54, 54, 55],
        "ai_insight": "中國大陸鋼鐵減產 + 建築需求疲軟,熱軋鋼價持平略跌。短期無壓力。",
        "recent_event": "中國大陸 11 月鋼鐵 PMI 49.2",
        "event_url": "https://www.google.com/search?q=China+steel+PMI",
        "action": "建議:暫不需動作,觀察 12 月寶武集團指導價。",
    },
    "鋰": {
        "level": "HIGH",
        "pct_change": 18.3,
        "sparkline": [30, 32, 35, 40, 45, 52, 60, 68, 75, 82, 90, 100],
        "ai_insight": "歐美 EV 補貼回升 + 中國鋰鹽出口減少,碳酸鋰現貨價單月飆漲。電池供應鏈短期吃緊。",
        "recent_event": "贛鋒鋰業限產通告 · Q4 出貨下調 15%",
        "event_url": "https://www.google.com/search?q=lithium+carbonate+price",
        "action": "建議:電池模組成本納入下季 BOM 重估,優先採購寧德時代庫存。",
    },
    "原油": {
        "level": "MID",
        "pct_change": 3.8,
        "sparkline": [70, 72, 73, 71, 74, 75, 77, 76, 78, 79, 80, 81],
        "ai_insight": "OPEC+ 12 月會議延長減產至 Q1,布蘭特油價站穩 $80。地緣風險溢價持續推升。",
        "recent_event": "OPEC+ 延長減產 90 萬桶/日",
        "event_url": "https://www.google.com/search?q=OPEC+production+cut+extension",
        "action": "建議:供應鏈運費成本上調 3% · 塑膠原料採購提前鎖定。",
    },
}


def _now_tpe():
    return datetime.now(timezone(timedelta(hours=8)))


def get_dashboard() -> dict:
    now = _now_tpe()
    last = now.replace(minute=(now.minute // 30) * 30, second=0, microsecond=0)
    nxt = last + timedelta(minutes=30)
    return {
        "updated_at": last.strftime("%Y-%m-%d %H:%M"),
        "next_update": nxt.strftime("%H:%M"),
        "ai_brief": {
            "headline": "🔴 鋰 / NAND 雙線爆衝 · 供應鏈短期承壓",
            "summary": ("鋰價單月狂漲 18.3%(碳酸鋰供需失衡),NAND 漲 12.5%(三星廠維護延長)。"
                        " 銅、原油持續吃緊,鋼鐵唯一持平。本週重點是 Q4 採購合約鎖價窗口。"),
            "top_threat": "鋰價失控(碳酸鋰 +18.3% · 電池模組成本面臨重估)",
            "powered_by": "Claude Sonnet 4.5 · 每 30 分鐘自動更新",
        },
        "materials": [
            {"name": m, **MATERIAL_INSIGHTS[m]} for m in MATERIALS
        ],
    }


# ---------- HTML rendering ----------

def _sparkline_svg(values, color):
    if not values:
        return ""
    w, h = 120, 32
    n = len(values)
    vmin, vmax = min(values), max(values)
    rng = max(vmax - vmin, 1)
    pts = " ".join(
        f"{i * w / max(n - 1, 1):.1f},{h - (v - vmin) / rng * h:.1f}"
        for i, v in enumerate(values)
    )
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<polyline fill="none" stroke="{color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" points="{pts}"/>'
            f'</svg>')


_LEVEL_META = {
    "HIGH": ("rose",    "🔴", "高風險", "#e11d48"),
    "MID":  ("amber",   "🟡", "中風險", "#d97706"),
    "LOW":  ("emerald", "🟢", "低風險", "#059669"),
}


def _render_card(m):
    c, emoji, label, hex_color = _LEVEL_META[m["level"]]
    delta = m["pct_change"]
    delta_str = f"{'+' if delta > 0 else ''}{delta:.1f}%"
    delta_color = hex_color
    spark = _sparkline_svg(m["sparkline"], hex_color)
    return f"""
    <article class="bg-white rounded-2xl p-6 ring-1 ring-slate-200 shadow-sm hover:shadow-md hover:ring-violet-200 transition-all flex flex-col gap-4">
      <div class="flex items-center justify-between">
        <h3 class="text-2xl font-bold text-slate-900">{m["name"]}</h3>
        <span class="text-xs font-semibold px-2.5 py-1 rounded-full ring-1 bg-{c}-50 text-{c}-700 ring-{c}-200">
          {emoji} {label}
        </span>
      </div>
      <div class="flex items-end justify-between gap-3">
        <div class="text-3xl font-bold" style="color: {delta_color}">{delta_str}</div>
        <div class="opacity-80">{spark}</div>
      </div>
      <a href="{m["event_url"]}" target="_blank" rel="noopener noreferrer"
        class="text-sm text-slate-700 hover:text-violet-700 border-t border-slate-100 pt-3">
        📰 {m["recent_event"]} <span class="text-violet-500">↗</span>
      </a>
      <div class="rounded-xl bg-gradient-to-br from-violet-50 to-fuchsia-50 ring-1 ring-violet-100 px-4 py-3">
        <div class="text-[10px] font-bold tracking-[0.1em] uppercase text-violet-700 mb-2">✨ AI 分析</div>
        <p class="text-[13px] leading-relaxed text-slate-700">{m["ai_insight"]}</p>
      </div>
      <div class="rounded-xl bg-amber-50 ring-1 ring-amber-200 px-4 py-3">
        <div class="flex items-start gap-2">
          <span>💡</span>
          <p class="text-[13px] font-medium text-amber-900 leading-relaxed">{m["action"]}</p>
        </div>
      </div>
    </article>
    """


def get_dashboard_html() -> str:
    d = get_dashboard()
    brief = d["ai_brief"]
    cards = "".join(_render_card(m) for m in d["materials"])
    return f"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>原物料風險戰情室 · Agent Factory</title>
<script src="https://cdn.tailwindcss.com"></script>
<style>
  body {{ font-family: ui-sans-serif, system-ui, -apple-system, "Noto Sans TC", sans-serif; }}
  @keyframes pulse-dot {{ 0%, 100% {{ opacity: 1; transform: scale(1); }} 50% {{ opacity: 0.5; transform: scale(1.4); }} }}
  .live-dot {{ animation: pulse-dot 2s ease-in-out infinite; }}
</style>
</head>
<body class="min-h-screen bg-gradient-to-br from-slate-50 via-white to-violet-50/40">
<main class="max-w-6xl mx-auto px-6 py-12 lg:py-16">

  <header class="mb-10">
    <div class="flex items-center gap-2 mb-3">
      <span class="inline-block w-2 h-2 rounded-full bg-emerald-500 live-dot"></span>
      <span class="text-[11px] font-bold tracking-[0.15em] uppercase text-emerald-600">Live · {d["updated_at"]}</span>
    </div>
    <h1 class="text-4xl lg:text-5xl font-bold text-slate-900 tracking-tight mb-2">原物料風險戰情室</h1>
    <p class="text-slate-600">Agent Factory 自動產出 · 5 種採購原料即時風險監控</p>
    <p class="text-xs text-slate-400 mt-2">🕒 上次更新 {d["updated_at"]} · 下次更新 {d["next_update"]} · Cron 每 30 分鐘 · 台北時區</p>
  </header>

  <section class="relative overflow-hidden rounded-2xl bg-gradient-to-br from-violet-600 via-purple-600 to-indigo-600 text-white shadow-xl shadow-violet-500/20 mb-12">
    <div class="absolute -top-24 -right-24 w-72 h-72 bg-white/10 rounded-full blur-3xl pointer-events-none"></div>
    <div class="absolute -bottom-32 -left-16 w-72 h-72 bg-fuchsia-400/20 rounded-full blur-3xl pointer-events-none"></div>
    <div class="relative p-8 lg:p-10">
      <div class="flex items-center gap-2 mb-5">
        <span class="text-2xl">✨</span>
        <span class="text-[11px] font-bold tracking-[0.15em] uppercase text-white/85">AI 戰情摘要 · {brief["powered_by"]}</span>
      </div>
      <h2 class="text-2xl lg:text-3xl font-bold leading-snug mb-4">{brief["headline"]}</h2>
      <p class="text-base lg:text-lg leading-relaxed text-white/90 mb-6 max-w-4xl">{brief["summary"]}</p>
      <div class="inline-flex items-center gap-3 rounded-lg bg-white/10 backdrop-blur-sm px-4 py-3 ring-1 ring-white/20">
        <span class="text-rose-200 font-semibold text-sm">⚠️ 今日最大威脅</span>
        <span class="text-white text-sm">{brief["top_threat"]}</span>
      </div>
    </div>
  </section>

  <div class="flex items-end justify-between mb-6">
    <h2 class="text-xl font-bold text-slate-900">5 種採購原料即時風險</h2>
    <span class="text-xs text-slate-500">每 30 分鐘 Cron 自動更新</span>
  </div>

  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
    {cards}
  </div>

  <footer class="mt-16 pt-6 border-t border-slate-200 text-center text-xs text-slate-400">
    Agent Factory · 一句話 → 5 個 agent 接力 → 上線的 AI 產品<br>
    Powered by Claude Sonnet 4.5
  </footer>
</main>
</body>
</html>"""
