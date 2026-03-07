import yfinance as yf
import pandas as pd
import time
from typing import List, Tuple


def download_stock_data(ticker: str, period: str = "5y") -> pd.DataFrame:
    stock = yf.Ticker(ticker)
    df = stock.history(period=period)

    if df.empty:
        raise ValueError(f"No data found for ticker '{ticker}' with period '{period}'.")

    required_cols = ["Open", "High", "Low", "Close", "Volume"]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns {missing} for ticker '{ticker}'.")
    df = df[required_cols]
    df.index = pd.to_datetime(df.index)
    df.index = df.index.tz_localize(None)

    return df


def _extract_ticker_df(batch_df, ticker, required_cols):
    if batch_df.columns.nlevels > 1:
        level0 = batch_df.columns.get_level_values(0).unique()
        if ticker not in level0:
            return None
        tk_df = batch_df[ticker][required_cols].copy()
    else:
        tk_df = batch_df[required_cols].copy()

    tk_df = tk_df.dropna(how="all")
    if tk_df.empty:
        return None

    tk_df.index = pd.to_datetime(tk_df.index)
    if tk_df.index.tz is not None:
        tk_df.index = tk_df.index.tz_localize(None)
    return tk_df


def download_universe_data(
    tickers: List[str], period: str = "5y", progress_callback=None
) -> Tuple[dict, list, pd.DataFrame]:
    data = {}
    errors = []
    all_symbols = list(tickers) + ["SPY"]
    required_cols = ["Open", "High", "Low", "Close", "Volume"]

    try:
        batch_df = yf.download(
            all_symbols,
            period=period,
            group_by="ticker",
            threads=True,
            progress=False,
        )

        if batch_df is not None and not batch_df.empty:
            for ticker in tickers:
                try:
                    tk_df = _extract_ticker_df(batch_df, ticker, required_cols)
                    if tk_df is None:
                        errors.append((ticker, "No data returned"))
                        continue
                    data[ticker] = tk_df
                    if progress_callback:
                        progress_callback(ticker, len(data), len(tickers))
                except Exception as e:
                    errors.append((ticker, str(e)))
        else:
            raise ValueError("Batch download returned empty")
    except Exception:
        for i, ticker in enumerate(tickers):
            try:
                df = download_stock_data(ticker, period)
                data[ticker] = df
                if progress_callback:
                    progress_callback(ticker, i + 1, len(tickers))
            except Exception as e:
                errors.append((ticker, str(e)))
            if (i + 1) % 5 == 0:
                time.sleep(0.5)

    spy_df = pd.DataFrame()
    try:
        if batch_df is not None and not batch_df.empty:
            spy_extracted = _extract_ticker_df(batch_df, "SPY", required_cols)
            if spy_extracted is not None:
                spy_df = spy_extracted
        if spy_df.empty:
            spy_df = download_stock_data("SPY", period)
    except Exception:
        pass

    return data, errors, spy_df
