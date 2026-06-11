"""
Financial Data Fetcher v9.0

数据源优先级:
1. 本地 FMP Premium JSON cache (免费, 秒级响应, 30年数据)
2. Financial Datasets MCP API (付费, 仅3年数据, 作为fallback)

本地cache结构: cache/{TICKER}/income_statement_annual.json 等
数据来源: FMP Premium 数据包, 用 import_fmp_package.py 导入
"""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any


# 默认cache路径, 可通过 config.json 的 "fmp_cache_dir" 覆盖
DEFAULT_CACHE_DIR = Path(__file__).parent.parent / 'cache'


class FinancialDataFetcher:
    """财务数据读取器 - 优先本地FMP JSON, fallback到MCP API"""

    def __init__(self, cache_dir: str = None, config_file: str = None):
        if config_file is None:
            config_file = str(Path(__file__).parent.parent / 'config.json')
        self.config = self._load_config(config_file)

        # cache_dir 优先级: 参数 > config > 默认
        if cache_dir:
            self.cache_dir = Path(cache_dir)
        elif self.config.get('fmp_cache_dir'):
            self.cache_dir = Path(self.config['fmp_cache_dir'])
        else:
            self.cache_dir = DEFAULT_CACHE_DIR

    def _load_config(self, config_file: str) -> Dict:
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    # ========================================================================
    # Core: Read from local FMP JSON cache
    # ========================================================================

    def _ticker_cache_dir(self, ticker: str) -> Path:
        return self.cache_dir / ticker.upper()

    def _read_json(self, ticker: str, filename: str) -> Optional[Any]:
        """Read a JSON file from ticker's cache directory."""
        path = self._ticker_cache_dir(ticker) / filename
        if not path.exists():
            return None
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def has_local_data(self, ticker: str) -> bool:
        """Check if local FMP cache exists for this ticker.
        If not cached but fmp_data_dir is configured, auto-imports from FMP package."""
        idx = self._ticker_cache_dir(ticker) / '_index.json'
        if idx.exists():
            return True
        # Auto-import from FMP data package if configured
        fmp_dir = self.config.get('fmp_data_dir')
        if fmp_dir and os.path.isdir(fmp_dir):
            return self._auto_import_ticker(ticker, fmp_dir)
        return False

    def _auto_import_ticker(self, ticker: str, fmp_dir: str) -> bool:
        """Auto-import a ticker from FMP data package into cache."""
        try:
            from import_fmp_package import import_ticker, _find_raw_dir
            raw = _find_raw_dir(fmp_dir)
            if not raw:
                return False
            # Quick check: does this ticker exist in the package?
            test_file = f"profile_symbol-{ticker.upper()}.json"
            if not os.path.exists(os.path.join(raw, test_file)):
                return False
            result = import_ticker(fmp_dir, ticker.upper(), str(self.cache_dir))
            if result['copied'] > 0:
                print(f"Auto-imported {ticker}: {result['copied']} files from FMP package")
                return True
        except Exception as e:
            print(f"Auto-import failed for {ticker}: {e}")
        return False

    def get_index(self, ticker: str) -> Optional[Dict]:
        """Get the cache index for a ticker."""
        return self._read_json(ticker, '_index.json')

    def list_cached_tickers(self) -> List[str]:
        """List all tickers with local cache data."""
        if not self.cache_dir.exists():
            return []
        tickers = []
        for d in self.cache_dir.iterdir():
            if d.is_dir() and (d / '_index.json').exists():
                tickers.append(d.name)
        return sorted(tickers)

    # ========================================================================
    # Financial Statements (三表)
    # ========================================================================

    def get_income_statement(self, ticker: str, period: str = 'annual') -> Optional[List[Dict]]:
        """
        读取利润表
        period: 'annual' | 'quarterly'
        Returns: list of dicts, newest first
        """
        filename = f'income_statement_{period}.json'
        return self._read_json(ticker, filename)

    def get_balance_sheet(self, ticker: str, period: str = 'annual') -> Optional[List[Dict]]:
        filename = f'balance_sheet_{period}.json'
        return self._read_json(ticker, filename)

    def get_cash_flow(self, ticker: str, period: str = 'annual') -> Optional[List[Dict]]:
        filename = f'cash_flow_{period}.json'
        return self._read_json(ticker, filename)

    # ========================================================================
    # Derived: Strict FCF, TTM, etc.
    # ========================================================================

    def calc_strict_fcf(self, ticker: str, period: str = 'annual', years: int = 10) -> List[Dict]:
        """
        Calculate Strict FCF = OCF - CapEx - SBC
        Returns list of dicts with year, OCF, CapEx, SBC, FCF, StrictFCF
        """
        cf_data = self.get_cash_flow(ticker, period)
        if not cf_data:
            return []

        results = []
        for d in cf_data[:years]:
            ocf = d.get('operatingCashFlow', 0) or 0
            capex = d.get('capitalExpenditure', 0) or 0  # typically negative
            sbc = d.get('stockBasedCompensation', 0) or 0
            fcf = ocf + capex  # capex is negative
            strict_fcf = fcf - sbc

            results.append({
                'date': d.get('date'),
                'fiscalYear': d.get('fiscalYear'),
                'period': d.get('period'),
                'OCF': ocf,
                'CapEx': capex,
                'SBC': sbc,
                'FCF': fcf,
                'StrictFCF': strict_fcf,
            })
        return results

    def calc_ttm(self, ticker: str, statement: str = 'income') -> Optional[Dict]:
        """
        Manual TTM calculation: Annual - Q1_old + Q1_new
        Or sum of latest 4 quarters.

        statement: 'income' | 'cash_flow' | 'balance_sheet'
        """
        func_map = {
            'income': self.get_income_statement,
            'cash_flow': self.get_cash_flow,
            'balance_sheet': self.get_balance_sheet,
        }
        getter = func_map.get(statement)
        if not getter:
            return None

        quarterly = getter(ticker, 'quarterly')
        if not quarterly or len(quarterly) < 4:
            return None

        # Sum latest 4 quarters (for flow statements)
        if statement == 'balance_sheet':
            return quarterly[0]  # BS is point-in-time, just use latest

        latest_4 = quarterly[:4]
        ttm = {'period': 'TTM', 'quarters': [q['date'] for q in latest_4]}

        # Sum all numeric fields
        for key in latest_4[0]:
            if key in ('date', 'symbol', 'reportedCurrency', 'cik', 'filingDate',
                       'acceptedDate', 'fiscalYear', 'period'):
                continue
            values = [q.get(key) for q in latest_4]
            if all(v is not None and isinstance(v, (int, float)) for v in values):
                ttm[key] = sum(values)

        return ttm

    # ========================================================================
    # Key Metrics, Ratios, Valuation
    # ========================================================================

    def get_key_metrics(self, ticker: str, period: str = 'annual') -> Optional[List[Dict]]:
        if period == 'ttm':
            return self._read_json(ticker, 'key_metrics_ttm.json')
        return self._read_json(ticker, f'key_metrics_{period}.json')

    def get_ratios(self, ticker: str, period: str = 'annual') -> Optional[List[Dict]]:
        if period == 'ttm':
            return self._read_json(ticker, 'ratios_ttm.json')
        return self._read_json(ticker, f'ratios_{period}.json')

    def get_enterprise_values(self, ticker: str, period: str = 'annual') -> Optional[List[Dict]]:
        return self._read_json(ticker, f'enterprise_values_{period}.json')

    def get_financial_growth(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'financial_growth.json')

    def get_financial_scores(self, ticker: str) -> Optional[Any]:
        return self._read_json(ticker, 'financial_scores.json')

    # ========================================================================
    # Analyst & Ratings
    # ========================================================================

    def get_analyst_estimates(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'analyst_estimates.json')

    def get_grades(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'grades.json')

    def get_grades_consensus(self, ticker: str) -> Optional[Any]:
        return self._read_json(ticker, 'grades_consensus.json')

    def get_grades_historical(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'grades_historical.json')

    def get_price_target(self, ticker: str) -> Optional[Any]:
        return self._read_json(ticker, 'price_target_consensus.json')

    def get_earnings(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'earnings.json')

    # ========================================================================
    # Price & Market
    # ========================================================================

    def get_quote(self, ticker: str) -> Optional[Any]:
        return self._read_json(ticker, 'quote.json')

    def get_historical_prices(self, ticker: str) -> Optional[Any]:
        return self._read_json(ticker, 'historical_price_eod.json')

    def get_profile(self, ticker: str) -> Optional[Any]:
        return self._read_json(ticker, 'profile.json')

    def get_market_cap(self, ticker: str) -> Optional[Any]:
        return self._read_json(ticker, 'market_capitalization.json')

    # ========================================================================
    # Segments & Other
    # ========================================================================

    def get_revenue_segments(self, ticker: str, seg_type: str = 'product') -> Optional[List[Dict]]:
        """seg_type: 'product' | 'geo'"""
        filename = f'revenue_{seg_type}_segments.json'
        return self._read_json(ticker, filename)

    def get_dividends(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'dividends.json')

    def get_splits(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'splits.json')

    def get_dcf(self, ticker: str, model: str = 'standard') -> Optional[Any]:
        """model: 'standard' | 'levered' | 'custom' | 'custom_levered'"""
        name_map = {
            'standard': 'dcf.json',
            'levered': 'levered_dcf.json',
            'custom': 'custom_dcf.json',
            'custom_levered': 'custom_levered_dcf.json',
        }
        return self._read_json(ticker, name_map.get(model, 'dcf.json'))

    def get_owner_earnings(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'owner_earnings.json')

    def get_employee_count(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'employee_count.json')

    def get_stock_peers(self, ticker: str) -> Optional[Any]:
        return self._read_json(ticker, 'stock_peers.json')

    # ========================================================================
    # Growth Statement helpers
    # ========================================================================

    def get_income_statement_growth(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'income_statement_growth.json')

    def get_balance_sheet_growth(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'balance_sheet_growth.json')

    def get_cash_flow_growth(self, ticker: str) -> Optional[List[Dict]]:
        return self._read_json(ticker, 'cash_flow_growth.json')

    # ========================================================================
    # Unified fetch_all (replaces old API-based version)
    # ========================================================================

    def fetch_all_data(self, ticker: str) -> Dict:
        """
        Load all cached data for a ticker. No API calls needed.

        Returns dict with all available data, or raises if no cache found.
        """
        ticker = ticker.upper()

        if not self.has_local_data(ticker):
            available = self.list_cached_tickers()
            raise FileNotFoundError(
                f"No local cache for {ticker}. "
                f"Available: {', '.join(available) or 'none'}. "
                f"Use import_fmp_package.py to import data."
            )

        index = self.get_index(ticker)

        result = {
            'ticker': ticker,
            'source': 'local_fmp_cache',
            'data_date': index.get('data_date', 'unknown'),
            'cached_date': index.get('cached_date', 'unknown'),
            # Core statements
            'income_statement_annual': self.get_income_statement(ticker, 'annual'),
            'income_statement_quarterly': self.get_income_statement(ticker, 'quarterly'),
            'balance_sheet_annual': self.get_balance_sheet(ticker, 'annual'),
            'balance_sheet_quarterly': self.get_balance_sheet(ticker, 'quarterly'),
            'cash_flow_annual': self.get_cash_flow(ticker, 'annual'),
            'cash_flow_quarterly': self.get_cash_flow(ticker, 'quarterly'),
            # Derived
            'strict_fcf': self.calc_strict_fcf(ticker),
            'ttm_income': self.calc_ttm(ticker, 'income'),
            'ttm_cash_flow': self.calc_ttm(ticker, 'cash_flow'),
            # Metrics
            'key_metrics_annual': self.get_key_metrics(ticker, 'annual'),
            'key_metrics_ttm': self.get_key_metrics(ticker, 'ttm'),
            'ratios_annual': self.get_ratios(ticker, 'annual'),
            'ratios_ttm': self.get_ratios(ticker, 'ttm'),
            'enterprise_values': self.get_enterprise_values(ticker, 'annual'),
            # Analyst
            'analyst_estimates': self.get_analyst_estimates(ticker),
            'grades_consensus': self.get_grades_consensus(ticker),
            'price_target': self.get_price_target(ticker),
            'earnings': self.get_earnings(ticker),
            # Profile & Price
            'profile': self.get_profile(ticker),
            'quote': self.get_quote(ticker),
            # Segments
            'revenue_product_segments': self.get_revenue_segments(ticker, 'product'),
            'revenue_geo_segments': self.get_revenue_segments(ticker, 'geo'),
        }

        # Summary
        is_data = result['income_statement_annual']
        years = len(is_data) if is_data else 0
        latest_rev = is_data[0]['revenue'] / 1e9 if is_data else 0

        print(f"[{ticker}] Loaded from local cache: {years}yr IS, "
              f"latest Rev=${latest_rev:.1f}B, data as of {result['data_date']}")

        return result


# Convenience function
def load(ticker: str, cache_dir: str = None) -> Dict:
    """Quick load: fetcher = FinancialDataFetcher(); return fetcher.fetch_all_data(ticker)"""
    fetcher = FinancialDataFetcher(cache_dir=cache_dir)
    return fetcher.fetch_all_data(ticker)


def precheck(ticker: str):
    """
    Step 0 mandatory gate: check data availability BEFORE any analysis.
    Prints a clear verdict: LOCAL_READY / IMPORTED / NO_LOCAL_DATA.

    Usage: python fetch_financial_data.py --check MCD
    """
    fetcher = FinancialDataFetcher()
    ticker = ticker.upper()
    cache_dir = fetcher._ticker_cache_dir(ticker)

    print(f"{'='*60}")
    print(f"  DATA PRE-CHECK: {ticker}")
    print(f"{'='*60}")
    print(f"  Cache dir:    {cache_dir}")
    print(f"  FMP data dir: {fetcher.config.get('fmp_data_dir', 'NOT CONFIGURED')}")

    idx_path = cache_dir / '_index.json'
    if idx_path.exists():
        with open(idx_path, 'r', encoding='utf-8') as f:
            idx = json.load(f)
        n_files = idx.get('file_count', len(idx.get('files', {})))
        print(f"\n  [LOCAL_READY] Cache exists: {n_files} files, imported {idx.get('cached_date', '?')}")
        _print_data_summary(fetcher, ticker)
        print(f"\n  >>> USE LOCAL DATA. Do NOT call MCP API.")
        print(f"{'='*60}")
        return True

    fmp_dir = fetcher.config.get('fmp_data_dir')
    if fmp_dir and os.path.isdir(fmp_dir):
        print(f"\n  Cache not found. Attempting auto-import from FMP package...")
        if fetcher._auto_import_ticker(ticker, fmp_dir):
            print(f"  [IMPORTED] Successfully imported from FMP package.")
            _print_data_summary(fetcher, ticker)
            print(f"\n  >>> USE LOCAL DATA. Do NOT call MCP API.")
            print(f"{'='*60}")
            return True
        else:
            print(f"  [NO_LOCAL_DATA] {ticker} not found in FMP package at {fmp_dir}")
    else:
        print(f"\n  [NO_LOCAL_DATA] No cache and no fmp_data_dir configured.")

    print(f"\n  >>> FALLBACK to MCP API (3yr data only). Consider importing FMP data.")
    print(f"{'='*60}")
    return False


def _print_data_summary(fetcher, ticker):
    """Print quick data coverage stats."""
    is_ann = fetcher.get_income_statement(ticker, 'annual')
    bs_ann = fetcher.get_balance_sheet(ticker, 'annual')
    cf_ann = fetcher.get_cash_flow(ticker, 'annual')
    is_q = fetcher.get_income_statement(ticker, 'quarterly')
    ae = fetcher.get_analyst_estimates(ticker)

    if is_ann:
        print(f"  IS annual: {len(is_ann)} years ({is_ann[-1].get('fiscalYear','?')}-{is_ann[0].get('fiscalYear','?')})")
    if bs_ann:
        print(f"  BS annual: {len(bs_ann)} years")
    if cf_ann:
        print(f"  CF annual: {len(cf_ann)} years")
    if is_q:
        print(f"  Quarterly:  {len(is_q)} quarters")
    if ae:
        print(f"  Analyst est: {len(ae)} periods")
    if is_ann and len(is_ann) >= 10:
        print(f"  Coverage:   {len(is_ann)}yr [OK] (>10yr available)")
    elif is_ann:
        print(f"  Coverage:   {len(is_ann)}yr [WARN] (< 10yr)")


if __name__ == '__main__':
    import sys

    args = sys.argv[1:]
    check_mode = '--check' in args
    if check_mode:
        args.remove('--check')

    ticker = args[0] if args else 'AAPL'

    if check_mode:
        ok = precheck(ticker)
        sys.exit(0 if ok else 1)

    fetcher = FinancialDataFetcher()
    print(f"Cached tickers: {fetcher.list_cached_tickers()}")
    print()

    data = fetcher.fetch_all_data(ticker)

    print(f"\n=== {ticker} Data Summary ===")
    is_ann = data['income_statement_annual']
    if is_ann:
        print(f"Income Statement: {len(is_ann)} years ({is_ann[-1]['fiscalYear']}-{is_ann[0]['fiscalYear']})")
    cf_ann = data['cash_flow_annual']
    if cf_ann:
        print(f"Cash Flow: {len(cf_ann)} years")
    fcf = data['strict_fcf']
    if fcf:
        print(f"\nStrict FCF (last 5yr):")
        for f in fcf[:5]:
            print(f"  FY{f['fiscalYear']}: OCF={f['OCF']/1e9:.1f}B - CapEx={f['CapEx']/1e9:.1f}B - SBC={f['SBC']/1e9:.1f}B = {f['StrictFCF']/1e9:.1f}B")
    ae = data['analyst_estimates']
    if ae:
        print(f"\nAnalyst Estimates: {len(ae)} periods ({ae[-1]['date'][:4]}-{ae[0]['date'][:4]})")
    ttm = data['ttm_income']
    if ttm:
        print(f"\nTTM Revenue: ${ttm.get('revenue', 0)/1e9:.1f}B")
        print(f"TTM Net Income: ${ttm.get('netIncome', 0)/1e9:.1f}B")
