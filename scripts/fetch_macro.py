"""
Macro Data Fetcher v0.1 (Skeleton)

Input:  (no ticker needed — macro data is universal)
Output: cache/_macro/macro_indicators.json

Source: FRED API (free, requires API key from https://fred.stlouisfed.org/docs/api/)
  - 10-Year Treasury Yield (DGS10)
  - CPI YoY (CPIAUCSL)
  - Fed Funds Rate (FEDFUNDS)
  - GDP Growth (A191RL1Q225SBEA)
  - Unemployment Rate (UNRATE)
  - Corporate Bond Spread (BAA10Y)

Usage:
  python fetch_macro.py
  python fetch_macro.py --indicators DGS10 CPIAUCSL
  python fetch_macro.py --years 5
"""

import json
import sys
import argparse
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime


class MacroFetcher:
    """Fetch macroeconomic indicators from FRED API."""

    FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"

    # Key indicators for stock valuation
    DEFAULT_INDICATORS = {
        "DGS10": {
            "name": "10-Year Treasury Yield",
            "unit": "%",
            "use": "PE valuation discount rate, risk-free rate",
        },
        "CPIAUCSL": {
            "name": "CPI (All Urban Consumers)",
            "unit": "index",
            "use": "Inflation context for margin analysis",
        },
        "FEDFUNDS": {
            "name": "Federal Funds Effective Rate",
            "unit": "%",
            "use": "Monetary policy stance",
        },
        "BAA10Y": {
            "name": "Moody's Baa Corporate Bond Spread",
            "unit": "%",
            "use": "Credit risk premium, market stress indicator",
        },
        "UNRATE": {
            "name": "Unemployment Rate",
            "unit": "%",
            "use": "Consumer spending power context",
        },
    }

    def __init__(self, api_key: str = None, cache_dir: str = None):
        self.api_key = api_key  # TODO: load from config.json if not provided
        if cache_dir:
            self.cache_dir = Path(cache_dir)
        else:
            self.cache_dir = Path(__file__).parent.parent / "cache"

    def _fetch_series(self, series_id: str, years: int = 3) -> List[Dict]:
        """Fetch a single FRED series."""
        # TODO: GET FRED_BASE with params:
        #   series_id, api_key, file_type=json,
        #   observation_start=(today - years), frequency=m
        # Return list of {"date", "value"}
        pass

    def _get_latest_value(self, series_id: str) -> Optional[Dict]:
        """Get the most recent observation for a series."""
        # TODO: fetch with sort_order=desc, limit=1
        pass

    def fetch_macro(self, indicators: List[str] = None, years: int = 3) -> Dict:
        """
        Fetch macro indicators and save to cache.

        Args:
            indicators: List of FRED series IDs (default: all DEFAULT_INDICATORS)
            years: Years of history to fetch (default: 3)

        Returns:
            Dict with indicator data, saved to cache/_macro/macro_indicators.json
        """
        if indicators is None:
            indicators = list(self.DEFAULT_INDICATORS.keys())

        output_dir = self.cache_dir / "_macro"
        output_dir.mkdir(parents=True, exist_ok=True)

        # TODO: iterate indicators, call _fetch_series, assemble result
        result = {
            "fetch_date": datetime.now().strftime("%Y-%m-%d"),
            "source": "FRED (Federal Reserve Economic Data)",
            "years_requested": years,
            "indicators": {},
            "snapshot": {},  # latest value for each indicator
        }

        for sid in indicators:
            meta = self.DEFAULT_INDICATORS.get(sid, {"name": sid, "unit": "?", "use": ""})
            result["indicators"][sid] = {
                "name": meta["name"],
                "unit": meta["unit"],
                "use_in_valuation": meta["use"],
                "observations": [],  # TODO: fill from _fetch_series
                "latest": None,      # TODO: fill from _get_latest_value
            }

        output_path = output_dir / "macro_indicators.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"Saved to: {output_path}")

        return result


def main():
    parser = argparse.ArgumentParser(
        description="Fetch macroeconomic indicators from FRED"
    )
    parser.add_argument(
        "--indicators", "-i", nargs="+",
        help="FRED series IDs (default: DGS10, CPI, FEDFUNDS, BAA10Y, UNRATE)"
    )
    parser.add_argument(
        "--years", "-y", type=int, default=3,
        help="Years of history (default: 3)"
    )
    parser.add_argument("--api-key", "-k", help="FRED API key")
    parser.add_argument("--cache-dir", "-c", help="Cache directory")
    args = parser.parse_args()

    fetcher = MacroFetcher(api_key=args.api_key, cache_dir=args.cache_dir)
    fetcher.fetch_macro(indicators=args.indicators, years=args.years)


if __name__ == "__main__":
    main()
