"""
Builds and sends beautiful dark-themed HTML email.
Score-based color coding. Mathematical signals front and center.
"""

from __future__ import annotations
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, EMAIL_TO

def score_color(score: int) -> str:
    if score >= 7: return "#22c55e"
    if score >= 4: return "#86efac"
    if score >= 1: return "#fbbf24"
    if score >= -3: return "#f97316"
    return "#ef4444"

def verdict_color(verdict: str) -> str:
    colors = {
        "BUY WATCH":  "#22c55e",
        "ACCUMULATE": "#86efac",
        "SELL WATCH": "#ef4444",
        "REDUCE":     "#f97316",
        "AVOID":      "#dc2626",
        "NEUTRAL":    "#6b7280",
    }
    return colors.get(verdict, "#6b7280")

def rsi_bar(rsi: float) -> str:
    pct = min(max(rsi, 0), 100)
    color = "#22c55e" if rsi < 30 else "#ef4444" if rsi > 70 else "#f59e0b"
    return f"""
<div style="background:#1a1a3a;border-radius:4px;height:6px;width:100%;margin-top:4px;">
  <div style="background:{color};height:6px;width:{pct}%;border-radius:4px;"></div>
</div>
<div style="display:flex;justify-content:space-between;margin-top:2px;">
  <span style="color:#555;font-size:9px;">0</span>
  <span style="color:{color};font-size:9px;font-weight:700;">RSI {rsi:.0f}</span>
  <span style="color:#555;font-size:9px;">100</span>
</div>"""

class Emailer:

    def build_stock_card(self, stock: dict, brief_stock: dict) -> str:
        score = brief_stock.get("signal_score", 0)
        verdict = brief_stock.get("verdict", "NEUTRAL")
        v_color = verdict_color(verdict)
        s_color = score_color(score)

        change_color = "#22c55e" if stock["day_change_pct"] >= 0 else "#ef4444"
        arrow = "\u25b2" if stock["day_change_pct"] >= 0 else "\u25bc"

        signal_tags = ""
        for sig in stock.get("signals", []):
            c = "#22c55e" if sig["type"] == "bullish" else "#ef4444" if sig["type"] == "bearish" else "#6b7280"
            signal_tags += f'<span style="background:{c}22;color:{c};padding:2px 7px;border-radius:4px;font-size:10px;margin:2px 2px 0 0;display:inline-block;">{sig["tag"]}</span>'

        macd = stock.get("macd", {})
        bb = stock.get("bollinger", {})
        macd_color = "#22c55e" if macd.get("histogram", 0) > 0 else "#ef4444"

        return f"""
<div style="background:#0f0f2a;border-radius:10px;padding:18px;margin-bottom:14px;border:1px solid #1e1e4a;border-left:4px solid {v_color};">

  <!-- Stock Header -->
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
    <div>
      <span style="color:#fff;font-weight:700;font-size:16px;">{stock['name']}</span>
      <span style="color:#555;font-size:11px;margin-left:8px;">{stock['sector']}</span>
    </div>
    <div style="display:flex;gap:8px;align-items:center;">
      <span style="background:{s_color}22;color:{s_color};padding:3px 10px;border-radius:12px;font-size:11px;font-weight:700;">Score: {score:+d}</span>
      <span style="background:{v_color}22;color:{v_color};padding:3px 12px;border-radius:12px;font-size:11px;font-weight:700;">{verdict}</span>
    </div>
  </div>

  <!-- Signals -->
  {f'<div style="margin-top:10px;">{signal_tags}</div>' if signal_tags else ''}

  <!-- Price Row -->
  <div style="margin-top:14px;display:flex;gap:16px;flex-wrap:wrap;">
    <div>
      <p style="margin:0;color:#888;font-size:10px;letter-spacing:1px;text-transform:uppercase;">Price</p>
      <p style="margin:2px 0 0;color:#fff;font-size:20px;font-weight:700;">\u20b9{stock['close']:,.2f}</p>
      <p style="margin:2px 0 0;color:{change_color};font-size:12px;">{arrow} {abs(stock['day_change_pct']):.2f}% today</p>
    </div>
    <div>
      <p style="margin:0;color:#888;font-size:10px;letter-spacing:1px;text-transform:uppercase;">5D / 20D</p>
      <p style="margin:2px 0 0;color:{'#22c55e' if stock['trend_5d']>=0 else '#ef4444'};font-size:14px;font-weight:600;">{stock['trend_5d']:+.1f}%</p>
      <p style="margin:2px 0 0;color:{'#22c55e' if stock['trend_20d']>=0 else '#ef4444'};font-size:12px;">{stock['trend_20d']:+.1f}%</p>
    </div>
    <div style="min-width:80px;">
      <p style="margin:0;color:#888;font-size:10px;letter-spacing:1px;text-transform:uppercase;">RSI (14)</p>
      {rsi_bar(stock['rsi'])}
    </div>
    <div>
      <p style="margin:0;color:#888;font-size:10px;letter-spacing:1px;text-transform:uppercase;">MACD Hist</p>
      <p style="margin:2px 0 0;color:{macd_color};font-size:14px;font-weight:600;">{macd.get('histogram',0):+.4f}</p>
      <p style="margin:2px 0 0;color:#666;font-size:11px;">{macd.get('crossover','') or 'No crossover'}</p>
    </div>
    <div>
      <p style="margin:0;color:#888;font-size:10px;letter-spacing:1px;text-transform:uppercase;">Vol Ratio</p>
      <p style="margin:2px 0 0;color:{'#f59e0b' if stock['volume_ratio']>1.5 else '#888'};font-size:14px;font-weight:600;">{stock['volume_ratio']:.1f}x</p>
      <p style="margin:2px 0 0;color:#666;font-size:11px;">vs 20D avg</p>
    </div>
  </div>

  <!-- Support/Resistance -->
  <div style="margin-top:12px;display:flex;gap:16px;">
    <div style="background:#0a1a0a;padding:8px 14px;border-radius:6px;">
      <p style="margin:0;color:#888;font-size:10px;">Support</p>
      <p style="margin:2px 0 0;color:#22c55e;font-size:13px;font-weight:600;">₹{brief_stock.get('key_support', '—')}</p>
    </div>
    <div style="background:#1a0a0a;padding:8px 14px;border-radius:6px;">
      <p style="margin:0;color:#888;font-size:10px;">Resistance</p>
      <p style="margin:2px 0 0;color:#ef4444;font-size:13px;font-weight:600;">₹{brief_stock.get('key_resistance', '—')}</p>
    </div>
    <div style="background:#0a0a1a;padding:8px 14px;border-radius:6px;">
      <p style="margin:0;color:#888;font-size:10px;">Risk:Reward</p>
      <p style="margin:2px 0 0;color:#7c6af7;font-size:13px;font-weight:600;">{brief_stock.get('risk_reward', '—')}</p>
    </div>
  </div>

  <!-- Reasoning -->
  <p style="margin:12px 0 0;color:#aab;font-size:13px;line-height:1.7;padding-top:12px;border-top:1px solid #1e1e4a;">{brief_stock.get('reasoning','')}</p>
</div>"""

    def build_html(self, stocks: list[dict], brief: dict) -> str:
        date_str = datetime.now().strftime("%A, %B %d, %Y")

        valid = [s for s in stocks if not s.get("error")]
        brief_map = {b["symbol"]: b for b in brief.get("stocks", [])}

        def sort_key(s):
            b = brief_map.get(s["symbol"], {})
            return -b.get("signal_score", 0)

        valid.sort(key=sort_key)

        cards = "".join(
            self.build_stock_card(s, brief_map.get(s["symbol"], {}))
            for s in valid
        )

        top_opp = brief.get("top_opportunity", {})
        top_risk = brief.get("top_risk", {})

        return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
</head>
<body style="margin:0;padding:16px 0;background:#070716;font-family:'Inter',sans-serif;">
<div style="max-width:640px;margin:0 auto;">

<!-- Header -->
<div style="background:linear-gradient(135deg,#1a1a3e 0%,#0d0d2b 100%);padding:24px 28px;border-radius:12px 12px 0 0;">
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <div>
      <p style="margin:0 0 4px;color:#7c6af7;font-size:10px;letter-spacing:3px;text-transform:uppercase;">Quantitative Signal Brief</p>
      <h1 style="margin:0;color:#fff;font-size:22px;font-weight:700;">Nifty 50 + F&amp;O Signals</h1>
      <p style="margin:6px 0 0;color:#555;font-size:12px;">{date_str} \u00b7 RSI \u00b7 MACD \u00b7 Bollinger \u00b7 Volume</p>
    </div>
    <div style="text-align:right;">
      <p style="margin:0;color:#22c55e;font-size:11px;">NSE/BSE</p>
      <p style="margin:2px 0 0;color:#555;font-size:11px;">12 Stocks</p>
    </div>
  </div>
</div>

<!-- Market Summary -->
<div style="background:#0d0d2b;padding:20px 28px;border-bottom:1px solid #1a1a3a;">
  <p style="margin:0 0 8px;color:#7c6af7;font-size:10px;letter-spacing:3px;text-transform:uppercase;">Market Pulse</p>
  <p style="margin:0 0 10px;color:#ccd;font-size:14px;line-height:1.7;">{brief.get('market_summary','')}</p>
  <p style="margin:0;color:#aaa;font-size:13px;font-style:italic;">{brief.get('sector_rotation','')}</p>
</div>

<!-- Top Opportunity + Top Risk -->
<div style="background:#0d0d2b;padding:16px 28px 20px;border-bottom:1px solid #1a1a3a;">
  <div style="display:flex;gap:14px;flex-wrap:wrap;">
    <div style="flex:1;min-width:220px;background:#051a05;border-radius:10px;padding:16px;border:1px solid #1a3a1a;">
      <p style="margin:0 0 6px;color:#22c55e;font-size:10px;letter-spacing:2px;text-transform:uppercase;">Top Opportunity</p>
      <p style="margin:0 0 4px;color:#fff;font-size:14px;font-weight:600;">{top_opp.get('stock','')}</p>
      <p style="margin:0;color:#aaa;font-size:12px;line-height:1.6;">{top_opp.get('reason','')}</p>
    </div>
    <div style="flex:1;min-width:220px;background:#1a0505;border-radius:10px;padding:16px;border:1px solid #3a1a1a;">
      <p style="margin:0 0 6px;color:#ef4444;font-size:10px;letter-spacing:2px;text-transform:uppercase;">Top Risk</p>
      <p style="margin:0 0 4px;color:#fff;font-size:14px;font-weight:600;">{top_risk.get('stock','')}</p>
      <p style="margin:0;color:#aaa;font-size:12px;line-height:1.6;">{top_risk.get('reason','')}</p>
    </div>
  </div>
</div>

<!-- Score Legend -->
<div style="background:#0a0a1e;padding:12px 28px;border-bottom:1px solid #1a1a3a;">
  <p style="margin:0;color:#555;font-size:11px;">Signal Score:
    <span style="color:#22c55e">+8/+10 Strong Buy</span> \u00b7
    <span style="color:#86efac">+4/+7 Buy Watch</span> \u00b7
    <span style="color:#f59e0b">0/+3 Neutral</span> \u00b7
    <span style="color:#f97316">-4/-7 Reduce</span> \u00b7
    <span style="color:#ef4444">-8/-10 Avoid</span>
  </p>
</div>

<!-- Stock Cards -->
<div style="background:#080818;padding:20px 24px;">
  {cards}
</div>

<!-- Disclaimer -->
<div style="background:#050512;padding:16px 28px;border-radius:0 0 12px 12px;border-top:1px solid #1a1a3a;">
  <p style="margin:0;color:#333;font-size:11px;line-height:1.7;">{brief.get('disclaimer','Mathematical signal analysis for educational purposes only. Not financial advice.')}</p>
  <p style="margin:8px 0 0;color:#2a2a4a;font-size:11px;">RSI + MACD + Bollinger Bands calculated from Alpha Vantage OHLCV data \u00b7 Claude Sonnet 4 analysis</p>
</div>

</div>
</body>
</html>"""

    def send(self, html: str, subject: str) -> bool:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = SMTP_USER
        msg["To"] = EMAIL_TO
        msg.attach(MIMEText(html, "html"))
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
            s.starttls()
            s.login(SMTP_USER, SMTP_PASS)
            s.sendmail(SMTP_USER, EMAIL_TO, msg.as_string())
        return True
