import pandas as pd
import numpy as np
import yfinance as yf
import functools
from typing import List, Dict, Any
from shariah import assess_shariah_compliance


def _safe_get(info: dict, key: str, default=None):
    val = info.get(key)
    if val is None:
        return default
    try:
        if isinstance(val, float) and np.isnan(val):
            return default
    except (TypeError, ValueError):
        pass
    return val


def _to_float(val, default=None):
    if val is None:
        return default
    try:
        f = float(val)
        if np.isnan(f) or np.isinf(f):
            return default
        return f
    except (TypeError, ValueError):
        return default


@functools.lru_cache(maxsize=256)
def get_ticker_fundamentals(ticker: str) -> Dict[str, Any]:
    try:
        t = yf.Ticker(ticker)
        info = t.info or {}
    except Exception:
        return {"ticker": ticker, "error": "Failed to fetch data"}

    result = {
        "ticker": ticker,
        "name": _safe_get(info, "shortName", ticker),
        "sector": _safe_get(info, "sector", "N/A"),
        "industry": _safe_get(info, "industry", "N/A"),
        "market_cap": _safe_get(info, "marketCap"),
        "pe_ratio": _safe_get(info, "trailingPE"),
        "forward_pe": _safe_get(info, "forwardPE"),
        "peg_ratio": _safe_get(info, "pegRatio"),
        "price_to_book": _safe_get(info, "priceToBook"),
        "dividend_yield": _safe_get(info, "dividendYield"),
        "profit_margin": _safe_get(info, "profitMargins"),
        "roe": _safe_get(info, "returnOnEquity"),
        "revenue_growth": _safe_get(info, "revenueGrowth"),
        "earnings_growth": _safe_get(info, "earningsGrowth"),
        "debt_to_equity": _safe_get(info, "debtToEquity"),
        "current_ratio": _safe_get(info, "currentRatio"),
        "free_cash_flow": _safe_get(info, "freeCashflow"),
        "beta": _safe_get(info, "beta"),
        "fifty_two_week_high": _safe_get(info, "fiftyTwoWeekHigh"),
        "fifty_two_week_low": _safe_get(info, "fiftyTwoWeekLow"),
        "current_price": _safe_get(info, "currentPrice") or _safe_get(info, "regularMarketPrice"),
        "target_mean_price": _safe_get(info, "targetMeanPrice"),
        "target_high_price": _safe_get(info, "targetHighPrice"),
        "target_low_price": _safe_get(info, "targetLowPrice"),
        "recommendation": _safe_get(info, "recommendationKey"),
        "analyst_count": _safe_get(info, "numberOfAnalystOpinions"),
    }
    return result


def compute_technical_score(df: pd.DataFrame) -> Dict[str, Any]:
    if df is None or not isinstance(df, pd.DataFrame) or df.empty or len(df) < 20:
        return {"score": 0, "signals": [("Insufficient data", "Not enough price history for technical analysis")], "rsi": None, "mom_5": None, "mom_20": None}

    if "Close" not in df.columns:
        return {"score": 0, "signals": [("Missing data", "Price data not available")], "rsi": None, "mom_5": None, "mom_20": None}

    signals = []
    score = 0

    close = df["Close"].dropna()
    if len(close) < 10:
        return {"score": 0, "signals": [("Insufficient data", "Not enough price history")], "rsi": None, "mom_5": None, "mom_20": None}

    latest = close.iloc[-1]

    ma10 = close.rolling(10).mean().iloc[-1]
    ma50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else None

    if ma50 is not None and not np.isnan(ma50):
        if latest > ma10 > ma50:
            signals.append(("Bullish MA alignment", "Price > 10-day MA > 50-day MA — strong uptrend"))
            score += 15
        elif latest > ma10:
            signals.append(("Above short-term MA", "Price above 10-day moving average — short-term bullish"))
            score += 8
        elif latest < ma10 < ma50:
            signals.append(("Bearish MA alignment", "Price < 10-day MA < 50-day MA — downtrend"))
            score -= 10
        else:
            signals.append(("Mixed MA signals", "Moving averages show no clear trend"))
    elif latest > ma10:
        signals.append(("Above short-term MA", "Price above 10-day moving average — short-term bullish"))
        score += 8
    else:
        signals.append(("Below short-term MA", "Price below 10-day moving average"))
        score -= 3

    if "RSI" in df.columns:
        rsi = df["RSI"].iloc[-1]
    else:
        delta = close.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)
        avg_gain = gain.rolling(14).mean()
        avg_loss = loss.rolling(14).mean()
        avg_loss_val = avg_loss.iloc[-1]
        if avg_loss_val == 0:
            rsi = 100.0
        else:
            rs = avg_gain.iloc[-1] / avg_loss_val
            rsi = 100 - (100 / (1 + rs))

    if 30 <= rsi <= 50:
        signals.append(("RSI recovery zone", f"RSI at {rsi:.1f} — bouncing from oversold, potential upside"))
        score += 12
    elif rsi < 30:
        signals.append(("RSI oversold", f"RSI at {rsi:.1f} — deeply oversold, contrarian buy opportunity"))
        score += 10
    elif 50 < rsi <= 70:
        signals.append(("RSI neutral-bullish", f"RSI at {rsi:.1f} — healthy momentum"))
        score += 5
    elif rsi > 70:
        signals.append(("RSI overbought", f"RSI at {rsi:.1f} — overbought, watch for pullback"))
        score -= 5

    if len(close) >= 20:
        vol_20 = close.pct_change().rolling(20).std().iloc[-1]
        vol_60 = close.pct_change().rolling(60).std().iloc[-1] if len(close) >= 60 else vol_20
        if vol_20 < vol_60 * 0.8:
            signals.append(("Volatility contraction", "Recent volatility lower than average — potential breakout setup"))
            score += 8
        elif vol_20 > vol_60 * 1.5:
            signals.append(("Elevated volatility", "Recent volatility is high — increased risk"))
            score -= 3

    if "Volume" in df.columns and len(df) >= 20:
        avg_vol = df["Volume"].rolling(20).mean().iloc[-1]
        recent_vol = df["Volume"].iloc[-1]
        if avg_vol > 0 and recent_vol > avg_vol * 1.5:
            if close.iloc[-1] > close.iloc[-2]:
                signals.append(("Volume surge on up-day", "Above-average volume on a positive day — institutional interest"))
                score += 10
            else:
                signals.append(("Volume surge on down-day", "Above-average volume on a negative day — selling pressure"))
                score -= 5

    mom_5 = (close.iloc[-1] / close.iloc[-5] - 1) * 100 if len(close) >= 5 else 0
    mom_20 = (close.iloc[-1] / close.iloc[-20] - 1) * 100 if len(close) >= 20 else 0

    if mom_5 > 0 and mom_20 > 0:
        signals.append(("Positive momentum", f"5-day: +{mom_5:.1f}%, 20-day: +{mom_20:.1f}% — consistent upward move"))
        score += 10
    elif mom_5 > 0 and mom_20 < 0:
        signals.append(("Short-term reversal", f"5-day: +{mom_5:.1f}% but 20-day: {mom_20:.1f}% — early recovery"))
        score += 5
    elif mom_5 < 0 and mom_20 < 0:
        signals.append(("Negative momentum", f"5-day: {mom_5:.1f}%, 20-day: {mom_20:.1f}% — downward pressure"))
        score -= 8

    return {"score": max(-50, min(50, score)), "signals": signals, "rsi": rsi, "mom_5": mom_5, "mom_20": mom_20}


def compute_fundamental_score(fund: Dict[str, Any]) -> Dict[str, Any]:
    if "error" in fund:
        return {"score": 0, "signals": [], "error": fund["error"]}

    signals = []
    score = 0

    pe = fund.get("pe_ratio")
    fwd_pe = fund.get("forward_pe")
    if pe and fwd_pe:
        if fwd_pe < pe * 0.85:
            signals.append(("Earnings acceleration", f"Forward P/E ({fwd_pe:.1f}) significantly below trailing P/E ({pe:.1f}) — analysts expect growth"))
            score += 12
        elif pe < 20:
            signals.append(("Reasonable valuation", f"P/E ratio of {pe:.1f} — below market average"))
            score += 6
        elif pe > 40:
            signals.append(("Elevated valuation", f"P/E ratio of {pe:.1f} — priced for high growth"))
            score -= 5

    peg = fund.get("peg_ratio")
    if peg is not None:
        if 0 < peg < 1:
            signals.append(("Undervalued on PEG", f"PEG ratio of {peg:.2f} — growth at a reasonable price"))
            score += 10
        elif 1 <= peg < 2:
            signals.append(("Fair PEG", f"PEG ratio of {peg:.2f} — fairly valued relative to growth"))
            score += 3

    roe = fund.get("roe")
    if roe is not None:
        if roe > 0.20:
            signals.append(("Strong ROE", f"Return on equity of {roe:.1%} — efficient capital utilization"))
            score += 8
        elif roe > 0.10:
            signals.append(("Decent ROE", f"Return on equity of {roe:.1%} — above average"))
            score += 4
        elif roe < 0:
            signals.append(("Negative ROE", f"Return on equity of {roe:.1%} — losing money on equity"))
            score -= 8

    rev_growth = fund.get("revenue_growth")
    if rev_growth is not None:
        if rev_growth > 0.20:
            signals.append(("Strong revenue growth", f"Revenue growing at {rev_growth:.1%} — high growth trajectory"))
            score += 10
        elif rev_growth > 0.05:
            signals.append(("Moderate revenue growth", f"Revenue growing at {rev_growth:.1%}"))
            score += 4
        elif rev_growth < 0:
            signals.append(("Revenue decline", f"Revenue declining at {rev_growth:.1%}"))
            score -= 6

    profit_margin = fund.get("profit_margin")
    if profit_margin is not None:
        if profit_margin > 0.20:
            signals.append(("High profit margin", f"Profit margin of {profit_margin:.1%} — strong pricing power"))
            score += 6
        elif profit_margin > 0.10:
            signals.append(("Healthy profit margin", f"Profit margin of {profit_margin:.1%}"))
            score += 3
        elif profit_margin < 0:
            signals.append(("Unprofitable", f"Negative profit margin of {profit_margin:.1%}"))
            score -= 8

    de = fund.get("debt_to_equity")
    if de is not None:
        if de < 50:
            signals.append(("Low leverage", f"Debt-to-equity of {de:.0f}% — conservative balance sheet"))
            score += 5
        elif de > 200:
            signals.append(("High leverage", f"Debt-to-equity of {de:.0f}% — heavy debt load"))
            score -= 6

    current_price = fund.get("current_price")
    target = fund.get("target_mean_price")
    if current_price and target:
        upside = (target / current_price - 1) * 100
        analyst_count = fund.get("analyst_count", 0) or 0
        coverage = f" ({analyst_count} analysts)" if analyst_count else ""
        if upside > 15:
            signals.append(("Strong analyst upside", f"Mean target ${target:.2f} implies +{upside:.1f}% upside{coverage}"))
            score += 12
        elif upside > 5:
            signals.append(("Moderate analyst upside", f"Mean target ${target:.2f} implies +{upside:.1f}% upside{coverage}"))
            score += 6
        elif upside < -10:
            signals.append(("Analyst downside risk", f"Mean target ${target:.2f} implies {upside:.1f}% downside{coverage}"))
            score -= 8

    rec = fund.get("recommendation")
    if rec:
        rec_lower = rec.lower()
        if rec_lower in ("strong_buy", "strongbuy"):
            signals.append(("Strong Buy consensus", f"Analyst consensus: {rec}"))
            score += 8
        elif rec_lower == "buy":
            signals.append(("Buy consensus", f"Analyst consensus: {rec}"))
            score += 5
        elif rec_lower == "hold":
            signals.append(("Hold consensus", f"Analyst consensus: {rec}"))
        elif rec_lower in ("sell", "strong_sell", "underperform"):
            signals.append(("Sell consensus", f"Analyst consensus: {rec}"))
            score -= 8

    high_52 = fund.get("fifty_two_week_high")
    low_52 = fund.get("fifty_two_week_low")
    if current_price and high_52 and low_52 and high_52 > low_52:
        position = (current_price - low_52) / (high_52 - low_52)
        if position < 0.3:
            signals.append(("Near 52-week low", f"Trading in the bottom 30% of 52-week range — potential value"))
            score += 6
        elif position > 0.9:
            signals.append(("Near 52-week high", f"Trading in the top 10% of 52-week range — strong but extended"))
            score -= 3

    return {"score": max(-50, min(50, score)), "signals": signals}


def compute_sentiment_score(news_df: pd.DataFrame, ticker: str) -> Dict[str, Any]:
    if news_df is None or news_df.empty:
        return {"score": 0, "signals": [], "articles": []}

    tk_news = news_df[news_df["ticker"] == ticker].copy()
    if tk_news.empty:
        return {"score": 0, "signals": [("No recent news", "No news articles found for this ticker")], "articles": []}

    avg_sent = tk_news["sentiment_score"].mean()
    n_articles = len(tk_news)
    pos_count = len(tk_news[tk_news["sentiment_score"] > 0.1])
    neg_count = len(tk_news[tk_news["sentiment_score"] < -0.1])

    signals = []
    score = 0

    if avg_sent > 0.3:
        signals.append(("Very positive sentiment", f"Average sentiment score of {avg_sent:+.3f} across {n_articles} articles — strong bullish media coverage"))
        score += 15
    elif avg_sent > 0.1:
        signals.append(("Positive sentiment", f"Average sentiment score of {avg_sent:+.3f} across {n_articles} articles — favorable coverage"))
        score += 8
    elif avg_sent < -0.3:
        signals.append(("Very negative sentiment", f"Average sentiment score of {avg_sent:+.3f} across {n_articles} articles — significant bearish coverage"))
        score -= 15
    elif avg_sent < -0.1:
        signals.append(("Negative sentiment", f"Average sentiment score of {avg_sent:+.3f} across {n_articles} articles — unfavorable coverage"))
        score -= 8
    else:
        signals.append(("Neutral sentiment", f"Average sentiment score of {avg_sent:+.3f} across {n_articles} articles — balanced coverage"))

    if pos_count > neg_count * 2 and pos_count >= 3:
        signals.append(("Positive news dominance", f"{pos_count} positive vs {neg_count} negative articles — overwhelmingly bullish press"))
        score += 5
    elif neg_count > pos_count * 2 and neg_count >= 3:
        signals.append(("Negative news dominance", f"{neg_count} negative vs {pos_count} positive articles — mostly bearish press"))
        score -= 5

    top_articles = tk_news.nlargest(5, "sentiment_score")[["headline", "source", "url", "timestamp", "sentiment_score"]].to_dict("records")

    return {"score": max(-25, min(25, score)), "signals": signals, "articles": top_articles, "avg_sentiment": avg_sent, "article_count": n_articles}


def _fetch_price_data(ticker: str, period: str = "6mo") -> pd.DataFrame:
    try:
        t = yf.Ticker(ticker)
        df = t.history(period=period)
        if df is not None and not df.empty:
            df.index = pd.to_datetime(df.index)
            df.index = df.index.tz_localize(None)
            return df
    except Exception:
        pass
    return pd.DataFrame()


def compute_timing(tech: Dict, fund: Dict, sentiment: Dict, total_score: int) -> Dict[str, Any]:
    rsi = tech.get("rsi")
    mom_5 = tech.get("mom_5") or 0
    mom_20 = tech.get("mom_20") or 0

    if total_score < 5:
        return {
            "buy_now": False,
            "hold_days_min": 0,
            "hold_days_max": 0,
            "horizon": "N/A",
            "exit_strategy": "This stock does not currently meet buy criteria.",
            "reasoning": "The combined technical, fundamental, and sentiment score is too low for a buy recommendation right now.",
        }

    day_score = 0
    week_score = 0
    month_score = 0
    long_score = 0
    exit_reasons = []

    if rsi is not None:
        if rsi < 30:
            day_score += 4
            week_score += 3
            exit_reasons.append("RSI is deeply oversold ({:.1f}) — expect a short-term bounce within 1–5 trading days. Sell when RSI crosses above 50.".format(rsi))
        elif rsi < 40:
            day_score += 2
            week_score += 4
            exit_reasons.append("RSI is near oversold ({:.1f}) — good entry for a 1–2 week swing trade. Target RSI recovery to 55–65.".format(rsi))
        elif rsi > 75:
            day_score += 3
            exit_reasons.append("RSI is heavily overbought ({:.1f}) — short-term pullback likely within 1–3 days. Day trade only with tight stop.".format(rsi))
        elif rsi > 65:
            week_score += 1
            month_score += 1
            exit_reasons.append("RSI is elevated ({:.1f}) — momentum is strong but getting stretched. Watch for pullback within 1–2 weeks.".format(rsi))
        elif 45 <= rsi <= 55:
            month_score += 2
            long_score += 2
            exit_reasons.append("RSI is neutral ({:.1f}) — no short-term urgency. Better suited for medium or long-term positions.".format(rsi))
        else:
            month_score += 1
            long_score += 1
            exit_reasons.append("RSI at {:.1f} — healthy range, supports a hold.".format(rsi))

    if mom_5 > 5:
        day_score += 3
        week_score += 1
        exit_reasons.append("Strong 5-day momentum (+{:.1f}%) — short-term surge may exhaust soon. Good day trade, take quick profits.".format(mom_5))
    elif mom_5 > 2:
        week_score += 2
        exit_reasons.append("Solid 5-day momentum (+{:.1f}%) — trend supports a 1–2 week hold.".format(mom_5))
    elif mom_5 < -3:
        day_score += 2
        exit_reasons.append("Sharp 5-day drop ({:.1f}%) — potential bounce trade within 1–3 days if support holds.".format(mom_5))
    elif mom_5 < 0 and mom_20 < 0:
        exit_reasons.append("Both short and medium-term momentum are negative — if buying the dip, keep it short.")

    if mom_20 > 5 and mom_5 > 0:
        month_score += 2
        exit_reasons.append("Strong 20-day trend (+{:.1f}%) with continued upside — supports a multi-week hold.".format(mom_20))
    elif mom_5 > 0 and mom_20 < 0:
        week_score += 2
        exit_reasons.append("Short-term reversal (5-day +{:.1f}%, 20-day {:.1f}%) — early recovery stage. Hold 1–3 weeks to confirm.".format(mom_5, mom_20))

    pe = fund.get("pe_ratio")
    fwd_pe = fund.get("forward_pe")
    rev_growth = fund.get("revenue_growth")
    target = fund.get("target_mean_price")
    price = fund.get("current_price")

    if fwd_pe and pe and fwd_pe < pe * 0.8:
        long_score += 3
        month_score += 1
        exit_reasons.append("Forward P/E ({:.1f}) well below trailing ({:.1f}) — earnings growth expected. Supports a 3–6 month hold.".format(fwd_pe, pe))
    elif pe and pe > 40:
        day_score += 1
        week_score += 1
        exit_reasons.append("High valuation (P/E {:.1f}) — trade the momentum but don't overstay. Shorter holds preferred.".format(pe))
    elif pe and pe < 15:
        long_score += 2
        exit_reasons.append("Low valuation (P/E {:.1f}) — value play suited for longer-term holding.".format(pe))

    if rev_growth is not None and rev_growth > 0.20:
        long_score += 3
        exit_reasons.append("Revenue growing at {:.0f}% — high-growth trajectory. Hold through 1–2 earnings cycles.".format(rev_growth * 100))
    elif rev_growth is not None and rev_growth > 0.10:
        long_score += 1
        month_score += 1
        exit_reasons.append("Solid revenue growth ({:.0f}%) — supports a medium-to-long hold.".format(rev_growth * 100))

    upside_pct = None
    if price and target:
        try:
            p = float(price)
            t = float(target)
            if p > 0 and t > 0:
                upside_pct = (t / p - 1) * 100
                if upside_pct > 25:
                    long_score += 3
                    exit_reasons.append("Analyst target ${:.0f} implies {:.0f}% upside — hold until price nears target.".format(t, upside_pct))
                elif upside_pct > 10:
                    month_score += 2
                    exit_reasons.append("Analyst target ${:.0f} implies {:.0f}% upside — 1–3 month hold to capture most of the move.".format(t, upside_pct))
                elif upside_pct > 3:
                    week_score += 1
                    exit_reasons.append("Analyst target ${:.0f} implies {:.0f}% upside — limited room, better as a shorter trade.".format(t, upside_pct))
                elif upside_pct < -5:
                    day_score += 1
                    exit_reasons.append("Analyst target is below current price — if trading, keep it very short.")
        except (TypeError, ValueError):
            pass

    sent_score = sentiment.get("score", 0)
    if sent_score >= 10:
        day_score += 1
        week_score += 1
        exit_reasons.append("Strong positive news sentiment — catalysts may drive a short-term pop.")
    elif sent_score <= -8:
        exit_reasons.append("Negative news sentiment — adds near-term risk.")

    scores = {"day": day_score, "week": week_score, "month": month_score, "long": long_score}
    best = max(scores, key=lambda k: scores[k])

    if best == "day" and day_score >= 2:
        hold_min, hold_max = 1, 3
        horizon = "Day trade (1–3 days)"
        exit_strategy = "Quick in-and-out — take profits on a 2–4% move or at end of day. Use a tight stop-loss at 1.5–2% below entry."
    elif best == "week" and week_score >= 2:
        hold_min, hold_max = 3, 14
        horizon = "Week trade (3–14 days)"
        exit_strategy = "Swing trade — take profits on a 5–8% move or if momentum reverses. Trail your stop-loss."
    elif best == "month" and month_score >= 2:
        hold_min, hold_max = 14, 90
        horizon = "Month trade (2–12 weeks)"
        exit_strategy = "Hold through the next catalyst or earnings. Take profits at 10–15% gain or if RSI exceeds 70."
    elif long_score >= 2:
        hold_min, hold_max = 90, 365
        horizon = "Long-term (3–12 months)"
        exit_strategy = "Buy and hold — sell when the stock reaches the analyst target or if fundamentals deteriorate."
    else:
        top_val = max(scores.values())
        if top_val == 0:
            hold_min, hold_max = 14, 90
            horizon = "Month trade (2–12 weeks)"
            exit_strategy = "No strong short-term signal. Default to a medium-term hold with a trailing stop."
        elif day_score == top_val:
            hold_min, hold_max = 1, 3
            horizon = "Day trade (1–3 days)"
            exit_strategy = "Quick trade setup — take profits fast and use a tight stop."
        elif week_score == top_val:
            hold_min, hold_max = 3, 14
            horizon = "Week trade (3–14 days)"
            exit_strategy = "Short swing — take profits within 1–2 weeks."
        else:
            hold_min, hold_max = 14, 90
            horizon = "Month trade (2–12 weeks)"
            exit_strategy = "Medium-term position — hold with a trailing stop."

    return {
        "buy_now": True,
        "hold_days_min": hold_min,
        "hold_days_max": hold_max,
        "horizon": horizon,
        "exit_strategy": exit_strategy,
        "exit_reasons": exit_reasons,
        "reasoning": " ".join(exit_reasons),
        "upside_pct": upside_pct,
        "horizon_scores": scores,
    }


def rank_picks(
    tickers: List[str],
    raw_data: Dict[str, pd.DataFrame] = None,
    featured_data: Dict[str, pd.DataFrame] = None,
    news_df: pd.DataFrame = None,
) -> List[Dict[str, Any]]:
    picks = []

    shariah_results = {}
    chunk_size = 10
    for i in range(0, len(tickers), chunk_size):
        chunk = tickers[i : i + chunk_size]
        try:
            chunk_results = assess_shariah_compliance(chunk, standard="MSCI")
            shariah_results.update(chunk_results)
        except Exception:
            pass

    for ticker in tickers:
        fund = get_ticker_fundamentals(ticker)

        df = None
        if featured_data and ticker in featured_data:
            df = featured_data[ticker]
        elif raw_data and ticker in raw_data:
            df = raw_data[ticker]
        else:
            df = _fetch_price_data(ticker)

        tech = compute_technical_score(df)
        fundamental = compute_fundamental_score(fund)
        sentiment = compute_sentiment_score(news_df, ticker)

        total_score = tech["score"] + fundamental["score"] + sentiment["score"]

        timing = compute_timing(tech, fund, sentiment, total_score)

        all_reasons = []
        for label, detail in tech.get("signals", []):
            all_reasons.append({"category": "Technical", "signal": label, "detail": detail})
        for label, detail in fundamental.get("signals", []):
            all_reasons.append({"category": "Fundamental", "signal": label, "detail": detail})
        for label, detail in sentiment.get("signals", []):
            all_reasons.append({"category": "Sentiment", "signal": label, "detail": detail})

        if total_score >= 40:
            verdict = "Strong Buy"
        elif total_score >= 20:
            verdict = "Buy"
        elif total_score >= 5:
            verdict = "Lean Buy"
        elif total_score >= -5:
            verdict = "Hold"
        elif total_score >= -20:
            verdict = "Lean Sell"
        else:
            verdict = "Sell"

        sh = shariah_results.get(ticker, {})
        sh_score = sh.get("score", None)
        sh_verdict = sh.get("verdict", "N/A")

        picks.append({
            "ticker": ticker,
            "name": fund.get("name", ticker),
            "sector": fund.get("sector", "N/A"),
            "current_price": fund.get("current_price"),
            "target_price": fund.get("target_mean_price"),
            "total_score": total_score,
            "technical_score": tech["score"],
            "fundamental_score": fundamental["score"],
            "sentiment_score": sentiment["score"],
            "verdict": verdict,
            "buy_now": timing["buy_now"],
            "horizon": timing["horizon"],
            "hold_days_min": timing["hold_days_min"],
            "hold_days_max": timing["hold_days_max"],
            "exit_strategy": timing["exit_strategy"],
            "exit_reasons": timing.get("exit_reasons", []),
            "reasons": all_reasons,
            "articles": sentiment.get("articles", []),
            "fundamentals": fund,
            "rsi": tech.get("rsi"),
            "mom_5": tech.get("mom_5"),
            "mom_20": tech.get("mom_20"),
            "avg_sentiment": sentiment.get("avg_sentiment"),
            "shariah_score": sh_score,
            "shariah_verdict": sh_verdict,
        })

    picks.sort(key=lambda x: x["total_score"], reverse=True)
    return picks
