"""
FMP Data Package Importer v1.0

将 FMP Premium 数据包（本地下载的JSON文件）导入到 skill 的 cache 目录。
支持单股票导入和批量导入（2000+股票的大数据包）。

用法:
  python import_fmp_package.py <source_dir> [--ticker AAPL] [--cache-dir <path>]

示例:
  # 导入单个AAPL样本包
  python import_fmp_package.py "C:/path/to/FMP_Premium_..._sample-AAPL"

  # 导入大数据包中的特定股票
  python import_fmp_package.py "C:/path/to/FMP_Premium_2000stocks" --ticker NVDA

  # 导入大数据包中的所有股票
  python import_fmp_package.py "C:/path/to/FMP_Premium_2000stocks" --all

  # 指定自定义cache目录
  python import_fmp_package.py "C:/path/to/FMP_Premium" --all --cache-dir "D:/stock_data/cache"
"""

import os
import sys
import json
import shutil
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional


# FMP 文件名 → 简洁cache名 的映射规则
# {pattern} 会被替换为实际的参数值
FILE_RENAME_RULES = {
    # === 三表 (核心) ===
    'income_statement_annual_period-annual_symbol-{T}_limit-{N}.json': 'income_statement_annual.json',
    'income_statement_quarter_period-quarter_symbol-{T}_limit-{N}.json': 'income_statement_quarterly.json',
    'income_statement_growth_period-annual_symbol-{T}_limit-{N}.json': 'income_statement_growth.json',
    'balance_sheet_statement_annual_period-annual_symbol-{T}_limit-{N}.json': 'balance_sheet_annual.json',
    'balance_sheet_statement_quarter_period-quarter_symbol-{T}_limit-{N}.json': 'balance_sheet_quarterly.json',
    'balance_sheet_statement_growth_period-annual_symbol-{T}_limit-{N}.json': 'balance_sheet_growth.json',
    'cash_flow_statement_annual_period-annual_symbol-{T}_limit-{N}.json': 'cash_flow_annual.json',
    'cash_flow_statement_quarter_period-quarter_symbol-{T}_limit-{N}.json': 'cash_flow_quarterly.json',
    'cash_flow_statement_growth_period-annual_symbol-{T}_limit-{N}.json': 'cash_flow_growth.json',
    # === Key Metrics & Ratios ===
    'key_metrics_annual_period-annual_symbol-{T}_limit-{N}.json': 'key_metrics_annual.json',
    'key_metrics_quarter_period-quarter_symbol-{T}_limit-{N}.json': 'key_metrics_quarterly.json',
    'key_metrics_ttm_symbol-{T}.json': 'key_metrics_ttm.json',
    'ratios_annual_period-annual_symbol-{T}_limit-{N}.json': 'ratios_annual.json',
    'ratios_quarter_period-quarter_symbol-{T}_limit-{N}.json': 'ratios_quarterly.json',
    'ratios_ttm_symbol-{T}.json': 'ratios_ttm.json',
    # === Enterprise Values ===
    'enterprise_values_annual_period-annual_symbol-{T}_limit-{N}.json': 'enterprise_values_annual.json',
    'enterprise_values_quarter_period-quarter_symbol-{T}_limit-{N}.json': 'enterprise_values_quarterly.json',
    # === Growth ===
    'financial_growth_period-annual_symbol-{T}_limit-{N}.json': 'financial_growth.json',
    # === Profile & Quote ===
    'profile_symbol-{T}.json': 'profile.json',
    'quote_symbol-{T}.json': 'quote.json',
    'quote_short_symbol-{T}.json': 'quote_short.json',
    # === Price ===
    'historical_price_eod_full_from-{D1}_to-{D2}_symbol-{T}.json': 'historical_price_eod.json',
    'stock_price_change_symbol-{T}.json': 'stock_price_change.json',
    'market_capitalization_symbol-{T}.json': 'market_capitalization.json',
    'historical_market_capitalization_symbol-{T}.json': 'historical_market_cap.json',
    # === Analyst & Ratings ===
    'analyst_estimates_period-annual_symbol-{T}_limit-{N}_page-{P}.json': 'analyst_estimates.json',
    'grades_symbol-{T}.json': 'grades.json',
    'grades_consensus_symbol-{T}.json': 'grades_consensus.json',
    'grades_historical_symbol-{T}.json': 'grades_historical.json',
    'ratings_snapshot_symbol-{T}.json': 'ratings_snapshot.json',
    'ratings_historical_symbol-{T}.json': 'ratings_historical.json',
    'price_target_consensus_symbol-{T}.json': 'price_target_consensus.json',
    'price_target_summary_symbol-{T}.json': 'price_target_summary.json',
    # === Valuation ===
    'discounted_cash_flow_symbol-{T}.json': 'dcf.json',
    'custom_discounted_cash_flow_symbol-{T}.json': 'custom_dcf.json',
    'custom_levered_discounted_cash_flow_symbol-{T}.json': 'custom_levered_dcf.json',
    'levered_discounted_cash_flow_symbol-{T}.json': 'levered_dcf.json',
    'owner_earnings_symbol-{T}.json': 'owner_earnings.json',
    'financial_scores_symbol-{T}.json': 'financial_scores.json',
    # === Segments ===
    'revenue_geographic_segmentation_symbol-{T}.json': 'revenue_geo_segments.json',
    'revenue_product_segmentation_symbol-{T}.json': 'revenue_product_segments.json',
    # === Other ===
    'dividends_symbol-{T}.json': 'dividends.json',
    'splits_symbol-{T}.json': 'splits.json',
    'earnings_symbol-{T}.json': 'earnings.json',
    'employee_count_symbol-{T}.json': 'employee_count.json',
    'historical_employee_count_symbol-{T}.json': 'historical_employee_count.json',
    'key_executives_symbol-{T}.json': 'key_executives.json',
    'stock_peers_symbol-{T}.json': 'stock_peers.json',
    'shares_float_symbol-{T}.json': 'shares_float.json',
    'company_notes_symbol-{T}.json': 'company_notes.json',
    'financial_reports_dates_symbol-{T}.json': 'financial_reports_dates.json',
    # === CIK profile (special) ===
    'profile_cik_cik-{CIK}.json': 'profile_cik.json',
}


def match_filename(filename: str, ticker: str) -> Optional[str]:
    """
    Try to match an FMP filename to a clean cache name.
    Uses simple string matching - checks if the ticker appears in the filename
    and tries to match known patterns.
    """
    if not filename.endswith('.json'):
        return None

    # Skip non-ticker-specific files
    skip_prefixes = ['available_', 'cik_list_', 'delisted_', 'financial_statement_symbol_list',
                     'shares_float_all_', 'stock_list', 'symbol_change']
    for prefix in skip_prefixes:
        if filename.startswith(prefix):
            return None

    # Try exact pattern matching with wildcards
    for pattern, clean_name in FILE_RENAME_RULES.items():
        # Build regex-like match from pattern
        regex_parts = pattern.replace('{T}', ticker)
        # Replace other placeholders with wildcard match
        import re
        regex_str = regex_parts
        for placeholder in ['{N}', '{P}', '{D1}', '{D2}', '{CIK}']:
            regex_str = regex_str.replace(placeholder, r'[^_]+')
        regex_str = '^' + re.escape(regex_str).replace(r'\[^_\]\+', '[^.]+') + '$'
        # Simpler approach: just replace placeholders
        test = regex_parts
        for placeholder in ['{N}', '{P}', '{D1}', '{D2}', '{CIK}']:
            test = test.replace(placeholder, '*')

        if _glob_match(filename, test):
            return clean_name

    return None


def _glob_match(filename: str, pattern: str) -> bool:
    """Simple glob-style matching with * wildcard."""
    parts = pattern.split('*')
    pos = 0
    for i, part in enumerate(parts):
        idx = filename.find(part, pos)
        if idx == -1:
            return False
        if i == 0 and idx != 0:
            return False
        pos = idx + len(part)
    return True


def detect_tickers_in_package(src_dir: str) -> List[str]:
    """
    Detect which tickers are available in an FMP data package.
    Looks at filenames containing 'symbol-XXX' pattern.
    """
    raw_dir = _find_raw_dir(src_dir)
    if not raw_dir:
        return []

    tickers = set()
    import re
    pattern = re.compile(r'symbol-([A-Z0-9]+(?:\.[A-Z]+)?)\b')
    for f in os.listdir(raw_dir):
        # Only match filenames, strip .json extension first
        basename = f.rsplit('.json', 1)[0] if f.endswith('.json') else f
        match = pattern.search(basename)
        if match:
            tickers.add(match.group(1))

    return sorted(tickers)


def _find_raw_dir(src_dir: str) -> Optional[str]:
    """Find the data/raw directory in an FMP package."""
    raw = os.path.join(src_dir, 'data', 'raw')
    if os.path.isdir(raw):
        return raw
    # Maybe the source IS the raw dir
    if any(f.endswith('.json') and 'symbol-' in f for f in os.listdir(src_dir)[:20]):
        return src_dir
    return None


def import_ticker(src_dir: str, ticker: str, cache_dir: str) -> Dict:
    """
    Import one ticker's data from FMP package to cache.

    Returns: {'ticker': str, 'copied': int, 'skipped': list, 'dest': str}
    """
    raw_dir = _find_raw_dir(src_dir)
    if not raw_dir:
        raise FileNotFoundError(f"Cannot find data/raw in {src_dir}")

    dest = os.path.join(cache_dir, ticker)
    os.makedirs(dest, exist_ok=True)

    copied = 0
    skipped = []
    file_index = {}

    for filename in sorted(os.listdir(raw_dir)):
        clean_name = match_filename(filename, ticker)
        if clean_name:
            src_path = os.path.join(raw_dir, filename)
            dst_path = os.path.join(dest, clean_name)
            shutil.copy2(src_path, dst_path)
            copied += 1

            # Build index entry
            size = os.path.getsize(dst_path)
            try:
                with open(dst_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                records = len(data) if isinstance(data, list) else 1
            except:
                records = '?'
            file_index[clean_name] = {'size_kb': round(size / 1024, 1), 'records': records}

    # Read package_meta if available
    meta_path = os.path.join(src_dir, 'package_meta.json')
    meta = {}
    if os.path.exists(meta_path):
        with open(meta_path, 'r', encoding='utf-8') as f:
            meta = json.load(f)

    # Write index
    index = {
        'symbol': ticker,
        'data_source': 'FMP_Premium',
        'data_date': meta.get('created_at', 'unknown')[:10] if meta else 'unknown',
        'cached_date': datetime.now().strftime('%Y-%m-%d'),
        'watermark_from': meta.get('watermark_from', 'unknown'),
        'watermark_to': meta.get('watermark_to', 'unknown'),
        'files': file_index,
    }
    with open(os.path.join(dest, '_index.json'), 'w', encoding='utf-8') as f:
        json.dump(index, f, indent=2)

    return {
        'ticker': ticker,
        'copied': copied,
        'dest': dest,
        'index': index,
    }


def load_config() -> Dict:
    """Load config.json from skill root."""
    config_path = Path(__file__).parent.parent / 'config.json'
    if config_path.exists():
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def main():
    config = load_config()
    default_source = config.get('fmp_data_dir', '')

    parser = argparse.ArgumentParser(description='Import FMP data package to skill cache')
    parser.add_argument('source', nargs='?', default=default_source,
                        help='Path to FMP data package root (default: from config.json fmp_data_dir)')
    parser.add_argument('--ticker', '-t', help='Import specific ticker')
    parser.add_argument('--all', '-a', action='store_true', help='Import all tickers in package')
    parser.add_argument('--cache-dir', '-c',
                        default=str(Path(__file__).parent.parent / 'cache'),
                        help='Cache directory (default: ../cache/)')
    parser.add_argument('--list', '-l', action='store_true', help='List tickers in package')
    args = parser.parse_args()

    src = args.source
    if not src:
        print("Error: No source directory. Set fmp_data_dir in config.json or pass as argument.")
        sys.exit(1)
    if not os.path.isdir(src):
        print(f"Error: Source directory not found: {src}")
        sys.exit(1)

    if args.list:
        tickers = detect_tickers_in_package(src)
        print(f"Found {len(tickers)} tickers: {', '.join(tickers[:20])}")
        if len(tickers) > 20:
            print(f"  ... and {len(tickers) - 20} more")
        return

    if args.ticker:
        tickers = [args.ticker.upper()]
    elif args.all:
        tickers = detect_tickers_in_package(src)
        print(f"Found {len(tickers)} tickers to import")
    else:
        # Auto-detect single ticker from package name
        tickers = detect_tickers_in_package(src)
        if len(tickers) == 1:
            pass  # single ticker package
        else:
            print(f"Multiple tickers found. Use --ticker XXX or --all")
            print(f"Tickers: {', '.join(tickers[:20])}")
            return

    total_copied = 0
    for i, ticker in enumerate(tickers):
        result = import_ticker(src, ticker, args.cache_dir)
        total_copied += result['copied']
        print(f"[{i+1}/{len(tickers)}] {ticker}: {result['copied']} files -> {result['dest']}")

    print(f"\nDone! Imported {total_copied} files for {len(tickers)} tickers to {args.cache_dir}")


if __name__ == '__main__':
    main()
