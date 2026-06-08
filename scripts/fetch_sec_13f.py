"""
SEC EDGAR 13F Fetcher v0.1 (Skeleton)

Input:  Ticker symbol (resolved to CIK internally)
Output: cache/{TICKER}/13f_ownership.json

Source: SEC EDGAR API (free, no API key, JSON format)
  - Full-text search: https://efts.sec.gov/LATEST/search-index?q=...
  - Company filings: https://data.sec.gov/submissions/CIK{cik}.json
  - 13F holdings: https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json

Rate limit: 10 requests/sec, must set User-Agent header per SEC policy.

Usage:
  python fetch_sec_13f.py AAPL
  python fetch_sec_13f.py MRVL --periods 2
"""

import json
import sys
import argparse
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime


class SEC13FFetcher:
    """Fetch institutional ownership data from SEC EDGAR 13F filings."""

    BASE_URL = "https://data.sec.gov"
    SEARCH_URL = "https://efts.sec.gov/LATEST"
    # SEC requires a descriptive User-Agent
    USER_AGENT = "StockValuationTool/1.0 (personal research)"

    # Common ticker-to-CIK mappings (extend as needed)
    TICKER_CIK = {
        "AAPL": "0000320193",
        "MSFT": "0000789019",
        "GOOGL": "0001652044",
        "AMZN": "0001018724",
        "NVDA": "0001045810",
        "META": "0001326801",
        "TSLA": "0001318605",
        "MRVL": "0001058057",
    }

    def __init__(self, cache_dir: str = None):
        if cache_dir:
            self.cache_dir = Path(cache_dir)
        else:
            self.cache_dir = Path(__file__).parent.parent / "cache"

    def _resolve_cik(self, ticker: str) -> Optional[str]:
        """Resolve ticker to CIK number."""
        # TODO: if not in TICKER_CIK, query SEC EDGAR company search API
        return self.TICKER_CIK.get(ticker.upper())

    def _fetch_13f_filings(self, cik: str, periods: int = 2) -> List[Dict]:
        """Fetch latest 13F-HR filings for a CIK."""
        # TODO: GET {BASE_URL}/submissions/CIK{cik}.json
        # Filter for formType == "13F-HR", take latest `periods` filings
        # Return list of filing metadata with accession numbers
        pass

    def _parse_13f_holdings(self, accession: str) -> List[Dict]:
        """Parse holdings from a single 13F filing XML."""
        # TODO: Download infotable.xml from filing, parse holdings
        # Return list of {"issuer", "class", "cusip", "value", "shares", "type"}
        pass

    def _aggregate_top_holders(self, ticker: str, periods: int = 2) -> Dict:
        """Find top institutional holders of a specific stock."""
        # TODO: Search 13F filings that hold this ticker's CUSIP
        # Aggregate across filers, rank by shares held
        pass

    def fetch_ownership(self, ticker: str, periods: int = 2) -> Dict:
        """
        Fetch institutional ownership data for a ticker.

        Args:
            ticker: Stock ticker (e.g., AAPL)
            periods: Number of quarterly filings to fetch (default: 2)

        Returns:
            Dict with ownership data, saved to cache/{TICKER}/13f_ownership.json
        """
        ticker = ticker.upper()
        output_dir = self.cache_dir / ticker
        output_dir.mkdir(parents=True, exist_ok=True)

        # TODO: resolve CIK, fetch filings, parse holdings, aggregate
        result = {
            "ticker": ticker,
            "fetch_date": datetime.now().strftime("%Y-%m-%d"),
            "periods_requested": periods,
            "source": "SEC EDGAR 13F-HR",
            "cik": self._resolve_cik(ticker),
            "filings": [],
            "top_holders": [],
            "ownership_change": {},
        }

        output_path = output_dir / "13f_ownership.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"Saved to: {output_path}")

        return result


def main():
    parser = argparse.ArgumentParser(
        description="Fetch institutional ownership from SEC EDGAR 13F"
    )
    parser.add_argument("ticker", help="Stock ticker (e.g., AAPL)")
    parser.add_argument(
        "--periods", "-p", type=int, default=2,
        help="Number of quarterly filings (default: 2)"
    )
    parser.add_argument("--cache-dir", "-c", help="Cache directory")
    args = parser.parse_args()

    fetcher = SEC13FFetcher(cache_dir=args.cache_dir)
    fetcher.fetch_ownership(args.ticker, periods=args.periods)


if __name__ == "__main__":
    main()
