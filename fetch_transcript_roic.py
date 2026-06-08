"""
Earnings Call Transcript Fetcher — Dual Source (roic.ai primary, fallback planned)
===================================================================================
Priority 1: roic.ai API (free tier, latest 2 years)
Priority 2: Motley Fool HTML parse (fallback, not yet implemented)

Usage:
  python fetch_transcript_roic.py AAPL
  python fetch_transcript_roic.py AAPL --count 3
  python fetch_transcript_roic.py AAPL --list

Config: reads API key from config.json → api_keys.roic_ai

Outputs:
  cache/{TICKER}/earnings_call_transcripts.json  (all fetched transcripts)
  cache/{TICKER}/earnings_call_latest.json       (latest only, for quick access)
"""

import json
import sys
import os
import time
import urllib.request
import urllib.error

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SCRIPT_DIR, "config.json")
CACHE_DIR = os.path.join(SCRIPT_DIR, "cache")
BASE_URL = "https://api.roic.ai/v2/company/earnings-calls"


def load_api_key() -> str:
    """Load roic.ai API key from config.json."""
    if not os.path.exists(CONFIG_PATH):
        print("Error: config.json not found. Create it with api_keys.roic_ai field.")
        sys.exit(1)
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)
    key = config.get("api_keys", {}).get("roic_ai", "")
    if not key:
        print("Error: api_keys.roic_ai not found in config.json")
        sys.exit(1)
    return key


def fetch_json(url: str, max_retries: int = 3, base_delay: float = 3.0):
    """Fetch JSON from URL with retry on 429 rate limit."""
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)  # exponential backoff: 3s, 6s, 12s
                print(f"    Rate limited (429), waiting {delay:.0f}s... (retry {attempt+1}/{max_retries})")
                time.sleep(delay)
                continue
            print(f"    HTTP Error {e.code}: {e.reason}")
            return None
        except urllib.error.URLError as e:
            print(f"    URL Error: {e.reason}")
            return None
        except Exception as e:
            print(f"    Error: {e}")
            return None
    return None


def fetch_via_roic(ticker: str, count: int, api_key: str) -> list:
    """
    Priority 1: Fetch transcripts via roic.ai API.
    Returns list of transcript dicts, or empty list on failure.
    """
    print(f"  [roic.ai] Listing available transcripts...")
    available = fetch_json(f"{BASE_URL}/list/{ticker}?apikey={api_key}")

    if not available:
        print(f"  [roic.ai] FAILED — no data returned")
        return []

    print(f"  [roic.ai] {len(available)} transcripts available")

    transcripts = []
    for idx, item in enumerate(available[:count]):
        year, quarter = item["year"], item["quarter"]
        if idx > 0:
            time.sleep(5)  # 5s between requests to avoid rate limiting
        print(f"  [roic.ai] Fetching FY{year} Q{quarter}...")
        data = fetch_json(
            f"{BASE_URL}/transcript/{ticker}?apikey={api_key}&year={year}&quarter={quarter}"
        )
        if data and data.get("content"):
            data["_source"] = "roic.ai"
            data["_word_count"] = len(data["content"].split())
            transcripts.append(data)
            print(f"    OK — {data['_word_count']:,} words")
        else:
            print(f"    FAILED — empty or no content")

    return transcripts


def fetch_via_fallback(ticker: str, count: int) -> list:
    """
    Priority 2: Fallback transcript source.
    TODO: Implement Motley Fool HTML parser or other free source.
    """
    print(f"  [fallback] Not yet implemented — no transcript fetched")
    print(f"  [fallback] Future: Motley Fool HTML parser for {ticker}")
    return []


def save_to_cache(ticker: str, data, filename: str):
    """Save data to cache directory."""
    cache_path = os.path.join(CACHE_DIR, ticker)
    os.makedirs(cache_path, exist_ok=True)
    filepath = os.path.join(cache_path, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"  Saved: {filepath}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python fetch_transcript_roic.py <TICKER> [--count N] [--list]")
        sys.exit(1)

    ticker = sys.argv[1].upper()
    api_key = load_api_key()
    count = 2

    if "--list" in sys.argv:
        print(f"\nAvailable transcripts for {ticker} (roic.ai):")
        available = fetch_json(f"{BASE_URL}/list/{ticker}?apikey={api_key}")
        if available:
            for item in available:
                print(f"  FY{item['year']} Q{item['quarter']}  ({item['date'][:10]})")
            print(f"\nTotal: {len(available)} transcripts (free tier: latest ~2 years)")
        else:
            print("  No transcripts found or API error")
        sys.exit(0)

    if "--count" in sys.argv:
        idx = sys.argv.index("--count")
        count = int(sys.argv[idx + 1])

    print(f"\nFetching {count} latest transcripts for {ticker}...")
    print(f"Priority 1: roic.ai API")

    # Priority 1: roic.ai
    transcripts = fetch_via_roic(ticker, count, api_key)

    # Priority 2: fallback if roic.ai failed
    if not transcripts:
        print(f"\nPriority 2: Fallback source")
        transcripts = fetch_via_fallback(ticker, count)

    if not transcripts:
        print("\nNo transcripts fetched from any source.")
        sys.exit(1)

    # Save to cache
    print(f"\nSaving to cache/{ticker}/...")
    save_to_cache(ticker, transcripts, "earnings_call_transcripts.json")
    save_to_cache(ticker, transcripts[0], "earnings_call_latest.json")

    # Summary
    print(f"\nSummary:")
    for t in transcripts:
        src = t.get("_source", "unknown")
        print(f"  FY{t['year']} Q{t['quarter']} ({t['date'][:10]}) — {t['_word_count']:,} words [{src}]")
    print(f"\nDone. {len(transcripts)} transcripts saved.")


if __name__ == "__main__":
    main()
