"""
News RSS Fetcher v0.1 (Skeleton)

Input:  Ticker symbol
Output: cache/{TICKER}/raw_news.json

Sources (free, no API key):
  - Reuters RSS
  - MarketWatch RSS
  - Yahoo Finance RSS

Usage:
  python fetch_news_rss.py AAPL
  python fetch_news_rss.py MRVL --days 30
"""

import json
import sys
import argparse
from pathlib import Path
from typing import Dict, List
from datetime import datetime


class NewsFetcher:
    """Fetch stock-related news from free RSS feeds."""

    # RSS feed URL templates — {TICKER} replaced at runtime
    RSS_SOURCES = {
        "reuters": "https://www.reuters.com/companies/{TICKER}.O",
        "marketwatch": "https://www.marketwatch.com/investing/stock/{TICKER}",
        "yahoo": "https://finance.yahoo.com/rss/headline?s={TICKER}",
    }

    def __init__(self, cache_dir: str = None):
        if cache_dir:
            self.cache_dir = Path(cache_dir)
        else:
            self.cache_dir = Path(__file__).parent.parent / "cache"

    def _fetch_rss(self, source: str, ticker: str) -> List[Dict]:
        """Fetch and parse RSS feed from a single source."""
        # TODO: implement RSS fetching with xml.etree or feedparser
        # Return list of {"title", "url", "published", "summary", "source"}
        pass

    def _deduplicate(self, articles: List[Dict]) -> List[Dict]:
        """Remove duplicate articles across sources by title similarity."""
        # TODO: fuzzy match on title to remove cross-posted articles
        pass

    def _filter_relevant(self, articles: List[Dict], ticker: str) -> List[Dict]:
        """Keep only articles that mention the ticker or company name."""
        # TODO: filter by ticker/company name in title or summary
        pass

    def fetch_news(self, ticker: str, days: int = 14) -> Dict:
        """
        Fetch recent news for a ticker from all RSS sources.

        Args:
            ticker: Stock ticker (e.g., AAPL)
            days: How many days back to fetch (default: 14)

        Returns:
            Dict with articles list, saved to cache/{TICKER}/raw_news.json
        """
        ticker = ticker.upper()
        output_dir = self.cache_dir / ticker
        output_dir.mkdir(parents=True, exist_ok=True)

        # TODO: iterate RSS_SOURCES, call _fetch_rss, merge, deduplicate, filter
        result = {
            "ticker": ticker,
            "fetch_date": datetime.now().strftime("%Y-%m-%d"),
            "days_back": days,
            "sources": list(self.RSS_SOURCES.keys()),
            "article_count": 0,
            "articles": [],
        }

        output_path = output_dir / "raw_news.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"Saved to: {output_path}")

        return result


def main():
    parser = argparse.ArgumentParser(
        description="Fetch stock news from free RSS feeds"
    )
    parser.add_argument("ticker", help="Stock ticker (e.g., AAPL)")
    parser.add_argument(
        "--days", "-d", type=int, default=14,
        help="Days of news to fetch (default: 14)"
    )
    parser.add_argument("--cache-dir", "-c", help="Cache directory")
    args = parser.parse_args()

    fetcher = NewsFetcher(cache_dir=args.cache_dir)
    fetcher.fetch_news(args.ticker, days=args.days)


if __name__ == "__main__":
    main()
