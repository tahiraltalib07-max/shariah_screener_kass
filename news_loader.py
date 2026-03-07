import pandas as pd
import yfinance as yf
from typing import List, Dict
import functools

_HAS_TRANSFORMERS = False
try:
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    import torch
    _HAS_TRANSFORMERS = True
except ImportError:
    pass


@functools.lru_cache(maxsize=1)
def _load_finbert():
    if not _HAS_TRANSFORMERS:
        return None, None
    model_name = "ProsusAI/finbert"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(model_name)
    model.eval()
    return tokenizer, model


def score_headline_sentiment(headline: str) -> float:
    if not _HAS_TRANSFORMERS:
        return 0.0
    tokenizer, model = _load_finbert()
    if tokenizer is None:
        return 0.0

    inputs = tokenizer(
        headline,
        return_tensors="pt",
        truncation=True,
        max_length=512,
        padding=True,
    )

    with torch.no_grad():
        outputs = model(**inputs)

    probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
    positive_prob = probs[0][0].item()
    negative_prob = probs[0][1].item()

    score = positive_prob - negative_prob
    return max(-1.0, min(1.0, score))


def score_headlines_batch(headlines: List[str], batch_size: int = 32) -> List[float]:
    if not headlines:
        return []
    if not _HAS_TRANSFORMERS:
        return [0.0] * len(headlines)

    tokenizer, model = _load_finbert()
    if tokenizer is None:
        return [0.0] * len(headlines)
    scores = []

    for i in range(0, len(headlines), batch_size):
        batch = headlines[i : i + batch_size]
        inputs = tokenizer(
            batch,
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True,
        )

        with torch.no_grad():
            outputs = model(**inputs)

        probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
        for j in range(len(batch)):
            pos = probs[j][0].item()
            neg = probs[j][1].item()
            scores.append(max(-1.0, min(1.0, pos - neg)))

    return scores


def _parse_news_items(raw: list, ticker: str) -> List[dict]:
    articles = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        content = item.get("content") or {}
        if not isinstance(content, dict):
            continue
        title = content.get("title", "")
        pub_date = content.get("pubDate", "")

        if not title:
            continue

        try:
            ts = pd.Timestamp(pub_date)
        except Exception:
            ts = pd.NaT

        provider = content.get("provider") or {}
        source = provider.get("displayName", "Unknown") if isinstance(provider, dict) else "Unknown"

        click_url = content.get("clickThroughUrl") or {}
        url = click_url.get("url", "") if isinstance(click_url, dict) else ""
        if not url:
            canonical = content.get("canonicalUrl") or {}
            url = canonical.get("url", "") if isinstance(canonical, dict) else ""

        articles.append({
            "timestamp": ts,
            "ticker": ticker,
            "headline": title,
            "source": source,
            "url": url,
        })
    return articles


def fetch_ticker_news(ticker: str, max_retries: int = 3) -> List[dict]:
    import time as _time
    for attempt in range(max_retries):
        try:
            t = yf.Ticker(ticker)
            raw = t.news or []
            if not isinstance(raw, list):
                return []
            return _parse_news_items(raw, ticker)
        except Exception as e:
            err_str = str(e).lower()
            if "rate" in err_str or "too many" in err_str or "429" in err_str:
                wait = 2 ** attempt * 2
                _time.sleep(wait)
                continue
            return []
    return []


def fetch_universe_news(tickers: List[str]) -> pd.DataFrame:
    import time as _time
    all_articles = []
    for i, ticker in enumerate(tickers):
        articles = fetch_ticker_news(ticker)
        all_articles.extend(articles)
        if (i + 1) < len(tickers):
            _time.sleep(1.0)

    if not all_articles:
        return pd.DataFrame(columns=["timestamp", "ticker", "headline", "source", "url"])

    df = pd.DataFrame(all_articles)
    df = df.dropna(subset=["timestamp"])
    df = df.sort_values("timestamp", ascending=False).reset_index(drop=True)
    return df


def build_news_sentiment_df(news_df: pd.DataFrame) -> pd.DataFrame:
    if news_df.empty:
        news_df["sentiment_score"] = pd.Series(dtype=float)
        news_df["sentiment"] = pd.Series(dtype=float)
        return news_df

    df = news_df.copy()
    headlines = df["headline"].tolist()
    scores = score_headlines_batch(headlines)
    df["sentiment_score"] = scores
    df["sentiment"] = df["sentiment_score"]
    return df


def build_daily_sentiment(news_df: pd.DataFrame) -> pd.DataFrame:
    if news_df.empty:
        return pd.DataFrame(columns=["date", "ticker", "daily_sentiment_score"])

    df = news_df.copy()
    df["date"] = pd.to_datetime(df["timestamp"]).dt.tz_localize(None).dt.normalize()

    daily = df.groupby(["date", "ticker"]).agg(
        daily_sentiment_score=("sentiment_score", "mean"),
    ).reset_index()

    daily = daily.sort_values(["ticker", "date"]).reset_index(drop=True)
    return daily


def aggregate_daily_sentiment(
    news_df: pd.DataFrame,
) -> Dict[str, pd.DataFrame]:
    if news_df.empty:
        return {}

    df = news_df.copy()
    df["date"] = pd.to_datetime(df["timestamp"]).dt.tz_localize(None).dt.normalize()

    result = {}
    for ticker in df["ticker"].unique():
        tk_df = df[df["ticker"] == ticker].copy()

        daily = tk_df.groupby("date").agg(
            News_Sentiment_Mean=("sentiment_score", "mean"),
            News_Sentiment_Count=("sentiment_score", "count"),
            News_Sentiment_Max=("sentiment_score", "max"),
            News_Sentiment_Min=("sentiment_score", "min"),
        )

        if daily.index.tz is not None:
            daily.index = daily.index.tz_localize(None)

        result[ticker] = daily

    return result
