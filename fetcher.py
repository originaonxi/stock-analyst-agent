"""
Fetches OHLCV from Alpha Vantage.
Calculates RSI, MACD, Bollinger Bands LOCALLY
to save API calls (only 1 call per stock).
"""

from __future__ import annotations
import time
import requests
import statistics
from config import ALPHA_VANTAGE_KEY

BASE = "https://www.alphavantage.co/query"

def calculate_rsi(closes: list[float], period: int = 14) -> float:
    if len(closes) < period + 1:
        return 50.0

    gains, losses = [], []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i-1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period

    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return round(100 - (100 / (1 + rs)), 2)

def calculate_macd(closes: list[float]) -> dict:
    def ema(prices, period):
        k = 2 / (period + 1)
        ema_val = prices[0]
        for p in prices[1:]:
            ema_val = p * k + ema_val * (1 - k)
        return ema_val

    if len(closes) < 26:
        return {"macd_line": 0, "signal_line": 0, "histogram": 0, "crossover": None}

    ema12 = ema(closes[-26:], 12)
    ema26 = ema(closes[-26:], 26)
    macd_line = ema12 - ema26

    recent_macds = []
    for i in range(9, 0, -1):
        e12 = ema(closes[-(26+i):-(i) if i > 0 else None], 12)
        e26 = ema(closes[-(26+i):-(i) if i > 0 else None], 26)
        recent_macds.append(e12 - e26)
    recent_macds.append(macd_line)

    signal_line = ema(recent_macds, 9)
    histogram = macd_line - signal_line

    crossover = None
    if len(recent_macds) >= 2:
        prev_hist = recent_macds[-2] - signal_line
        if prev_hist < 0 and histogram > 0:
            crossover = "BULLISH"
        elif prev_hist > 0 and histogram < 0:
            crossover = "BEARISH"

    return {
        "macd_line": round(macd_line, 4),
        "signal_line": round(signal_line, 4),
        "histogram": round(histogram, 4),
        "crossover": crossover,
    }

def calculate_bollinger(closes: list[float], period: int = 20) -> dict:
    if len(closes) < period:
        return {"upper": 0, "middle": 0, "lower": 0, "position": "MIDDLE"}

    recent = closes[-period:]
    middle = sum(recent) / period
    std = statistics.stdev(recent)
    upper = middle + 2 * std
    lower = middle - 2 * std
    price = closes[-1]

    if price > upper:
        position = "ABOVE_UPPER"
    elif price < lower:
        position = "BELOW_LOWER"
    elif price > middle:
        position = "UPPER_HALF"
    else:
        position = "LOWER_HALF"

    return {
        "upper": round(upper, 2),
        "middle": round(middle, 2),
        "lower": round(lower, 2),
        "position": position,
    }

class StockFetcher:

    def get_stock_data(self, symbol: str, name: str, sector: str) -> dict:
        try:
            r = requests.get(BASE, params={
                "function": "TIME_SERIES_DAILY",
                "symbol": symbol,
                "outputsize": "compact",
                "apikey": ALPHA_VANTAGE_KEY,
            }, timeout=20)
            r.raise_for_status()
            data = r.json()

            if "Error Message" in data:
                return {"symbol": symbol, "name": name, "error": data["Error Message"]}
            if "Note" in data:
                return {"symbol": symbol, "name": name, "error": "API rate limit hit"}
            if "Information" in data:
                return {"symbol": symbol, "name": name, "error": "API limit: " + data["Information"][:50]}

            series = data.get("Time Series (Daily)", {})
            if not series:
                return {"symbol": symbol, "name": name, "error": "No data returned"}

            dates = sorted(series.keys(), reverse=True)[:60]
            closes = [float(series[d]["4. close"]) for d in reversed(dates)]

            today_data = series[dates[0]]
            yesterday_data = series[dates[1]] if len(dates) > 1 else today_data

            close = float(today_data["4. close"])
            prev_close = float(yesterday_data["4. close"])
            open_p = float(today_data["1. open"])
            high = float(today_data["2. high"])
            low = float(today_data["3. low"])
            volume = int(today_data["5. volume"])

            day_change = close - prev_close
            day_change_pct = (day_change / prev_close) * 100

            close_5d_ago = float(series[dates[4]]["4. close"]) if len(dates) > 4 else close
            trend_5d = ((close - close_5d_ago) / close_5d_ago) * 100

            close_20d_ago = float(series[dates[19]]["4. close"]) if len(dates) > 19 else close
            trend_20d = ((close - close_20d_ago) / close_20d_ago) * 100

            rsi = calculate_rsi(closes)
            macd = calculate_macd(closes)
            bb = calculate_bollinger(closes)

            avg_volume = sum(
                int(series[d]["5. volume"]) for d in dates[1:21]
            ) / 20
            volume_ratio = volume / avg_volume if avg_volume > 0 else 1.0

            signals = []
            if rsi < 30:
                signals.append({"tag": "RSI OVERSOLD", "type": "bullish"})
            elif rsi > 70:
                signals.append({"tag": "RSI OVERBOUGHT", "type": "bearish"})

            if macd["crossover"] == "BULLISH":
                signals.append({"tag": "MACD CROSSOVER \u2191", "type": "bullish"})
            elif macd["crossover"] == "BEARISH":
                signals.append({"tag": "MACD CROSSOVER \u2193", "type": "bearish"})

            if bb["position"] == "BELOW_LOWER":
                signals.append({"tag": "BB LOWER TOUCH", "type": "bullish"})
            elif bb["position"] == "ABOVE_UPPER":
                signals.append({"tag": "BB UPPER TOUCH", "type": "bearish"})

            if volume_ratio > 2.0:
                signals.append({"tag": f"VOLUME SPIKE {volume_ratio:.1f}x", "type": "neutral"})

            if day_change_pct < -3:
                signals.append({"tag": f"SHARP DROP {day_change_pct:.1f}%", "type": "bearish"})
            elif day_change_pct > 3:
                signals.append({"tag": f"SHARP RISE +{day_change_pct:.1f}%", "type": "bullish"})

            time.sleep(12)

            return {
                "symbol": symbol,
                "name": name,
                "sector": sector,
                "close": close,
                "open": open_p,
                "high": high,
                "low": low,
                "volume": volume,
                "volume_ratio": round(volume_ratio, 2),
                "day_change": round(day_change, 2),
                "day_change_pct": round(day_change_pct, 2),
                "trend_5d": round(trend_5d, 2),
                "trend_20d": round(trend_20d, 2),
                "rsi": rsi,
                "macd": macd,
                "bollinger": bb,
                "signals": signals,
                "error": None,
            }

        except Exception as e:
            return {"symbol": symbol, "name": name, "error": str(e)}
