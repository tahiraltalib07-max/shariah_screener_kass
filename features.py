import pandas as pd
import numpy as np
from typing import Dict, Optional


def compute_rsi(series: pd.Series, window: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.rolling(window=window, min_periods=window).mean()
    avg_loss = loss.rolling(window=window, min_periods=window).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    rsi = rsi.fillna(100.0)
    return rsi


def add_features(
    df: pd.DataFrame,
    spy_df: Optional[pd.DataFrame] = None,
    sentiment_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    df = df.copy()

    df["Daily_Return"] = df["Close"].pct_change()

    df["MA_10"] = df["Close"].rolling(window=10).mean()
    df["MA_50"] = df["Close"].rolling(window=50).mean()

    df["RSI"] = compute_rsi(df["Close"], window=14)

    df["Volatility"] = df["Daily_Return"].rolling(window=20).std()

    df["Mom_5"] = df["Close"].pct_change(periods=5)
    df["Mom_20"] = df["Close"].pct_change(periods=20)
    df["Mom_60"] = df["Close"].pct_change(periods=60)

    df["Vol_Change"] = df["Volatility"].diff()

    df["MA_Cross_10_50"] = df["MA_10"] - df["MA_50"]
    df["MA_Cross_Signal"] = (df["MA_10"] > df["MA_50"]).astype(int)

    if spy_df is not None and not spy_df.empty:
        spy = spy_df[["Close"]].copy()
        spy.columns = ["SPY_Close"]
        spy["SPY_Return"] = spy["SPY_Close"].pct_change()
        spy["SPY_Volatility"] = spy["SPY_Return"].rolling(window=20).std()
        spy["VIX_Proxy"] = spy["SPY_Volatility"] * np.sqrt(252)
        spy["SPY_Mom_20"] = spy["SPY_Close"].pct_change(periods=20)
        spy["SPY_Mom_60"] = spy["SPY_Close"].pct_change(periods=60)

        df = df.join(spy[["SPY_Volatility", "VIX_Proxy", "SPY_Mom_20", "SPY_Mom_60"]], how="left")

        df["Rel_Strength_20"] = df["Mom_20"] - df["SPY_Mom_20"]
        df["Rel_Strength_60"] = df["Mom_60"] - df["SPY_Mom_60"]

        df.drop(columns=["SPY_Mom_20", "SPY_Mom_60"], inplace=True)
    else:
        df["SPY_Volatility"] = 0.0
        df["VIX_Proxy"] = 0.0
        df["Rel_Strength_20"] = 0.0
        df["Rel_Strength_60"] = 0.0

    if sentiment_df is not None and not sentiment_df.empty:
        sent = sentiment_df[["News_Sentiment_Mean", "News_Sentiment_Count"]].copy()
        sent.index = sent.index.normalize()
        if sent.index.tz is not None:
            sent.index = sent.index.tz_localize(None)

        orig_index = df.index
        df.index = df.index.normalize()
        if df.index.tz is not None:
            df.index = df.index.tz_localize(None)

        df = df.join(sent, how="left")
        df.index = orig_index

        df["News_Sentiment_Raw"] = df["News_Sentiment_Mean"].fillna(0.0)
        df["News_Count_Raw"] = df["News_Sentiment_Count"].fillna(0).astype(float)
        df.drop(columns=["News_Sentiment_Mean", "News_Sentiment_Count"], inplace=True)

        df["News_Sentiment"] = df["News_Sentiment_Raw"].shift(1).fillna(0.0)
        df["News_Count"] = df["News_Count_Raw"].shift(1).fillna(0.0)
        df.drop(columns=["News_Sentiment_Raw", "News_Count_Raw"], inplace=True)
    else:
        df["News_Sentiment"] = 0.0
        df["News_Count"] = 0.0

    df.dropna(inplace=True)

    return df


def add_features_universe(
    data: Dict[str, pd.DataFrame],
    spy_df: Optional[pd.DataFrame] = None,
    sentiment_data: Optional[Dict[str, pd.DataFrame]] = None,
) -> Dict[str, pd.DataFrame]:
    featured = {}
    for ticker, df in data.items():
        sent_df = sentiment_data.get(ticker) if sentiment_data else None
        result = add_features(df, spy_df=spy_df, sentiment_df=sent_df)
        if len(result) > 0:
            featured[ticker] = result
    return featured
