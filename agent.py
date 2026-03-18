from __future__ import annotations
from datetime import datetime
from config import WATCHLIST, EMAIL_TO
from fetcher import StockFetcher
from analyst import StockAnalyst
from emailer import Emailer

def run():
    print("Stock Analyst Agent starting...")
    print(f"  Fetching {len(WATCHLIST)} stocks (12 sec between calls)...")
    print(f"  Estimated time: ~{len(WATCHLIST) * 12 // 60 + 1} minutes\n")

    fetcher = StockFetcher()
    stocks = []
    for i, w in enumerate(WATCHLIST, 1):
        print(f"  [{i}/{len(WATCHLIST)}] {w['name']}...", end=" ", flush=True)
        data = fetcher.get_stock_data(w["symbol"], w["name"], w["sector"])
        if data.get("error"):
            print(f"ERROR: {data['error']}")
        else:
            rsi = data['rsi']
            signals = [s['tag'] for s in data.get('signals',[])]
            sig_str = f" | {', '.join(signals)}" if signals else ""
            print(f"Rs.{data['close']:,.0f} | RSI {rsi:.0f}{sig_str}")
        stocks.append(data)

    print("\n  Generating quantitative brief with Claude...")
    analyst = StockAnalyst()
    brief = analyst.generate_brief(stocks)

    print("  Building email...")
    emailer = Emailer()
    html = emailer.build_html(stocks, brief)

    today = datetime.now().strftime("%b %d")
    top_opp = brief.get("top_opportunity", {}).get("stock", "")
    subject = f"Nifty Signals {today} | Top: {top_opp}"

    emailer.send(html, subject)
    print(f"\n  Sent to {EMAIL_TO}")
    print(f"  Top opportunity: {top_opp}")
    print(f"  Market: {brief.get('market_summary','')[:100]}...")

if __name__ == "__main__":
    run()
