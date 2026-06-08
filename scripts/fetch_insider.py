"""
Insider Trading Fetcher v0.1 (Skeleton)

Input:  Ticker symbol
Output: cache/{TICKER}/insider_trading.json

Source: OpenInsider (http://openinsider.com/) — free, HTML scraping required.
  - URL: http://openinsider.com/screener?s={TICKER}&o=&pl=&ph=&st=0&tdlt=&tdr=&tdfd=&tdfm=&tdfy=&tdt=&...

Filtering rules:
  - Keep: purchases, large sales (>$500K), cluster buys/sells
  - Discard: routine 10b5-1 auto-sells, option exercises with immediate sale
  - Flag: CEO/CFO/Director transactions (higher signal)

Usage:
  python fetch_insider.py AAPL
  python fetch_insider.py MRVL --months 12
"""

import json
import sys
import argparse
from pathlib import Path
from typing import Dict, List
from datetime import datetime


class InsiderFetcher:
    """Fetch insider trading data from OpenInsider."""

    BASE_URL = "http://openinsider.com/screener"

    # Insider roles with signal weight
    HIGH_SIGNAL_ROLES = ["CEO", "CFO", "COO", "President", "Director", "Chairman"]

    def __init__(self, cache_dir: str = None):
        if cache_dir:
            self.cache_dir = Path(cache_dir)
        else:
            self.cache_dir = Path(__file__).parent.parent / "cache"

    def _fetch_page(self, ticker: str, months: int = 12) -> str:
        """Fetch OpenInsider HTML page for a ticker."""
        # TODO: build URL with date range params, GET with User-Agent
        # Return raw HTML
        pass

    def _parse_table(self, html: str) -> List[Dict]:
        """Parse the insider trades table from HTML."""
        # TODO: parse HTML table rows
        # Each row: filing_date, trade_date, ticker, insider_name, title,
        #           trade_type, price, qty, owned, delta_own, value
        pass

    def _filter_routine(self, trades: List[Dict]) -> List[Dict]:
        """Filter out routine/noise trades."""
        # TODO: remove:
        #   - 10b5-1 pre-planned sales (look for "10b5" in footnotes)
        #   - Option exercise + immediate sale (trade_type contains "Option Exercise")
        #   - Tiny transactions (<$10K value)
        # Keep:
        #   - All purchases (strong signal)
        #   - Large sales (>$500K)
        #   - Cluster activity (3+ insiders trading same direction in 30 days)
        pass

    def _score_significance(self, trade: Dict) -> str:
        """Score trade significance: HIGH / MEDIUM / LOW."""
        # TODO: based on role, trade type, size relative to ownership
        pass

    def fetch_insider(self, ticker: str, months: int = 12) -> Dict:
        """
        Fetch insider trading data for a ticker.

        Args:
            ticker: Stock ticker (e.g., AAPL)
            months: Months of history (default: 12)

        Returns:
            Dict with trades, saved to cache/{TICKER}/insider_trading.json
        """
        ticker = ticker.upper()
        output_dir = self.cache_dir / ticker
        output_dir.mkdir(parents=True, exist_ok=True)

        # TODO: fetch page, parse table, filter, score
        result = {
            "ticker": ticker,
            "fetch_date": datetime.now().strftime("%Y-%m-%d"),
            "months_back": months,
            "source": "OpenInsider (openinsider.com)",
            "total_trades": 0,
            "net_direction": None,  # "net_buy" / "net_sell" / "neutral"
            "summary": {
                "purchases": 0,
                "sales": 0,
                "purchase_value": 0,
                "sale_value": 0,
                "cluster_events": [],
            },
            "trades": [],
        }

        output_path = output_dir / "insider_trading.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"Saved to: {output_path}")

        return result


def main():
    parser = argparse.ArgumentParser(
        description="Fetch insider trading data from OpenInsider"
    )
    parser.add_argument("ticker", help="Stock ticker (e.g., AAPL)")
    parser.add_argument(
        "--months", "-m", type=int, default=12,
        help="Months of history (default: 12)"
    )
    parser.add_argument("--cache-dir", "-c", help="Cache directory")
    args = parser.parse_args()

    fetcher = InsiderFetcher(cache_dir=args.cache_dir)
    fetcher.fetch_insider(args.ticker, months=args.months)


if __name__ == "__main__":
    main()
