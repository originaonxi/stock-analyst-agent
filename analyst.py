"""
Claude generates mathematical signal-based analyst brief.
"""

from __future__ import annotations
import json
import anthropic
from config import ANTHROPIC_API_KEY

class StockAnalyst:

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    def generate_brief(self, stocks: list[dict]) -> dict:
        valid = [s for s in stocks if not s.get("error")]

        summary_data = []
        for s in valid:
            summary_data.append({
                "name": s["name"],
                "symbol": s["symbol"],
                "sector": s["sector"],
                "close": s["close"],
                "day_pct": s["day_change_pct"],
                "trend_5d": s["trend_5d"],
                "trend_20d": s["trend_20d"],
                "rsi": s["rsi"],
                "macd_histogram": s["macd"]["histogram"],
                "macd_crossover": s["macd"]["crossover"],
                "bb_position": s["bollinger"]["position"],
                "volume_ratio": s["volume_ratio"],
                "signals": [sig["tag"] for sig in s["signals"]],
            })

        prompt = f"""You are a quantitative equity analyst covering Indian large-cap stocks.
Here is today's mathematical signal data for Nifty 50 / F&O stocks:

{json.dumps(summary_data, indent=2)}

SIGNAL INTERPRETATION RULES (mathematical, not opinion):
- RSI < 30 = statistically oversold (mean reversion likely)
- RSI > 70 = statistically overbought (pullback likely)
- RSI 45-55 = neutral zone
- MACD histogram positive + growing = bullish momentum
- MACD histogram negative + shrinking = momentum turning bullish
- MACD crossover BULLISH = confirmed trend change up
- MACD crossover BEARISH = confirmed trend change down
- BB BELOW_LOWER = price 2 standard deviations below mean (extreme)
- BB ABOVE_UPPER = price 2 standard deviations above mean (extreme)
- Volume ratio > 1.5x = institutional activity likely
- Volume ratio > 2x = major institutional move

Return ONLY valid JSON:
{{
  "market_summary": "2-3 sentences. Reference specific mathematical signals across sectors. Be precise.",
  "sector_rotation": "One sentence on which sectors are showing strength vs weakness based on the data.",
  "top_opportunity": {{
    "stock": "stock name",
    "reason": "Specific mathematical reason. Must cite RSI number, MACD status, BB position."
  }},
  "top_risk": {{
    "stock": "stock name",
    "reason": "Specific mathematical reason. Must cite RSI number, MACD status."
  }},
  "stocks": [
    {{
      "symbol": "exact symbol from input",
      "name": "stock name",
      "verdict": "BUY WATCH",
      "signal_score": 7,
      "reasoning": "2 sentences. Must cite actual numbers: RSI X, MACD histogram Y, volume Z. Binary: what the math says, not opinion.",
      "key_support": 1234.50,
      "key_resistance": 1345.00,
      "risk_reward": "2.3:1"
    }}
  ],
  "disclaimer": "This is mathematical signal analysis for educational purposes only. Not financial advice."
}}

signal_score: -10 to +10 where:
+8 to +10 = strong buy signals across all indicators
+4 to +7 = moderate bullish signals
0 to +3 = mildly bullish
-3 to 0 = mildly bearish
-4 to -7 = moderate bearish
-8 to -10 = strong sell signals

verdict options: BUY WATCH / SELL WATCH / ACCUMULATE / REDUCE / NEUTRAL / AVOID

Return ONLY JSON. No markdown. No preamble."""

        msg = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=3000,
            messages=[{"role": "user", "content": prompt}]
        )
        text = msg.content[0].text.strip()
        if "```" in text:
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else parts[0]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text.strip())
