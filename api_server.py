from flask import Flask, jsonify, request
from flask_cors import CORS
import traceback
import numpy as np
import pandas as pd
import json
import os
from datetime import datetime, timezone
from paper_trader import STRATEGY_CONFIGS

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

PICKS_CACHE_DIR = os.path.join(os.path.dirname(__file__), ".cache")
os.makedirs(PICKS_CACHE_DIR, exist_ok=True)


def _get_trading_date():
    from datetime import timedelta
    now = datetime.now(timezone.utc)
    weekday = now.weekday()
    if weekday == 5:
        now -= timedelta(days=1)
    elif weekday == 6:
        now -= timedelta(days=2)
    return now.strftime("%Y-%m-%d")


def _is_weekend():
    return datetime.now(timezone.utc).weekday() >= 5


def _get_picks_cache_path():
    trading_date = _get_trading_date()
    return os.path.join(PICKS_CACHE_DIR, f"picks_{trading_date}.json")


def _load_picks_cache():
    path = _get_picks_cache_path()
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
            if data.get("success"):
                return data
        except (json.JSONDecodeError, IOError):
            pass
    return None


def _save_picks_cache(data):
    path = _get_picks_cache_path()
    try:
        for old in os.listdir(PICKS_CACHE_DIR):
            if old.startswith("picks_") and old.endswith(".json") and old != os.path.basename(path):
                os.remove(os.path.join(PICKS_CACHE_DIR, old))
        with open(path, "w") as f:
            json.dump(data, f)
    except IOError:
        pass

MAX_TICKERS = 10
MAX_PICKS_TICKERS = 50
ALLOWED_TIMEFRAMES = {"1mo", "3mo", "6mo", "1y", "2y", "5y"}
TICKER_PATTERN = __import__("re").compile(r"^[A-Z0-9.\-]{1,10}$")

DEFAULT_PICKS_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "JPM", "V",
    "JNJ", "BRK-B", "UNH", "LLY", "XOM", "HD", "PG", "MA", "ABBV", "MRK",
    "COST", "AVGO", "PEP", "KO", "TMO", "WMT", "CSCO", "ACN", "MCD", "CRM",
    "ABT", "DHR", "ORCL", "TXN", "NKE", "NFLX", "AMD", "ADBE", "INTC",
    "QCOM", "AMGN", "PYPL", "ISRG", "AMAT", "BKNG", "GILD",
]


def _parse_json_body():
    try:
        return request.get_json(silent=True) or {}
    except Exception:
        return {}


def _validate_tickers(tickers, max_count=MAX_TICKERS):
    if not isinstance(tickers, list):
        return None, "tickers must be a list"
    cleaned = []
    for t in tickers[:max_count]:
        if isinstance(t, str):
            t = t.strip().upper()
            if TICKER_PATTERN.match(t):
                cleaned.append(t)
    return cleaned, None


def _safe_json(val):
    if val is None:
        return None
    if isinstance(val, float):
        if val != val or val == float("inf") or val == float("-inf"):
            return None
        return val
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        v = float(val)
        if np.isnan(v) or np.isinf(v):
            return None
        return v
    if isinstance(val, (np.bool_,)):
        return bool(val)
    if isinstance(val, pd.Timestamp):
        return val.isoformat()
    return val


def _df_to_records(df, max_rows=500):
    if df is None or (isinstance(df, pd.DataFrame) and df.empty):
        return []
    records = []
    for idx, row in df.head(max_rows).iterrows():
        rec = {}
        if isinstance(idx, pd.Timestamp):
            rec["date"] = idx.strftime("%Y-%m-%d")
        elif isinstance(idx, str):
            rec["date"] = idx
        else:
            rec["date"] = str(idx)
        for col in row.index:
            rec[col] = _safe_json(row[col])
        records.append(rec)
    return records


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/api/tickers/popular", methods=["GET"])
def popular_tickers():
    tickers = [
        {"symbol": "AAPL", "name": "Apple Inc."},
        {"symbol": "MSFT", "name": "Microsoft Corp."},
        {"symbol": "GOOGL", "name": "Alphabet Inc."},
        {"symbol": "AMZN", "name": "Amazon.com Inc."},
        {"symbol": "NVDA", "name": "NVIDIA Corp."},
        {"symbol": "META", "name": "Meta Platforms"},
        {"symbol": "TSLA", "name": "Tesla Inc."},
        {"symbol": "JPM", "name": "JPMorgan Chase"},
        {"symbol": "V", "name": "Visa Inc."},
        {"symbol": "JNJ", "name": "Johnson & Johnson"},
        {"symbol": "BRK-B", "name": "Berkshire Hathaway"},
        {"symbol": "UNH", "name": "UnitedHealth Group"},
        {"symbol": "LLY", "name": "Eli Lilly"},
        {"symbol": "XOM", "name": "Exxon Mobil"},
        {"symbol": "HD", "name": "Home Depot"},
    ]
    return jsonify(tickers)


@app.route("/api/research/run", methods=["POST"])
def run_research():
    try:
        body = _parse_json_body()
        raw_tickers = body.get("tickers", [])
        tickers, err = _validate_tickers(raw_tickers, MAX_TICKERS)
        if err or not tickers:
            return jsonify({"success": False, "error": err or "No valid tickers provided"}), 400

        timeframe = body.get("timeframe", "1y")
        if timeframe not in ALLOWED_TIMEFRAMES:
            timeframe = "1y"

        mode = body.get("modelMode", "per_stock")
        if mode not in ("per_stock", "unified"):
            mode = "per_stock"

        validation = body.get("validation", "single")
        if validation not in ("single", "walk_forward"):
            validation = "single"

        try:
            capital = max(100, min(10_000_000, float(body.get("capital", 100000))))
        except (TypeError, ValueError):
            capital = 100000.0

        shariah_standard = body.get("shariahStandard", "MSCI")
        if shariah_standard not in ("MSCI", "AAOIFI"):
            shariah_standard = "MSCI"

        from data_loader import download_universe_data
        from features import add_features_universe
        from research import run_research_pipeline, build_leaderboard
        from shariah import assess_shariah_compliance

        raw_data, download_errors, spy_df = download_universe_data(tickers, period=timeframe)

        if not raw_data:
            return jsonify({"error": "Failed to download data for all tickers", "download_errors": download_errors}), 400

        news_sentiment_data = None
        news_df = pd.DataFrame()
        try:
            from news_loader import fetch_universe_news, build_news_sentiment_df, aggregate_daily_sentiment
            news_raw = fetch_universe_news(list(raw_data.keys()))
            if not news_raw.empty:
                news_df = build_news_sentiment_df(news_raw)
                news_sentiment_data = aggregate_daily_sentiment(news_df)
        except Exception:
            pass

        featured_data = add_features_universe(raw_data, spy_df=spy_df, sentiment_data=news_sentiment_data)

        if not featured_data:
            return jsonify({"error": "Feature computation failed for all tickers"}), 400

        model_names = ["RandomForest", "GradientBoosting", "LogisticRegression"]
        validation_mode = "walk_forward" if validation == "walk_forward" else "single_split"

        try:
            research_results = run_research_pipeline(
                featured_data,
                model_names=model_names,
                mode=mode,
                initial_capital=capital,
                validation=validation_mode,
            )
        except Exception as pipe_err:
            return jsonify({"error": f"Pipeline error: {str(pipe_err)}. Try using a longer timeframe (1 Year or more)."}), 400

        if not research_results:
            min_rows = min(len(df) for df in featured_data.values())
            return jsonify({
                "error": f"All models failed to train. Data has ~{min_rows} rows after feature computation. "
                         f"Try a longer timeframe (1 Year or more) for reliable results."
            }), 400

        leaderboard = build_leaderboard(research_results)
        leaderboard_data = []
        for _, row in leaderboard.iterrows():
            leaderboard_data.append({col: _safe_json(row[col]) for col in leaderboard.columns})

        best_model_name = leaderboard.iloc[0]["Model"] if len(leaderboard) > 0 else list(research_results.keys())[0]
        best = research_results[best_model_name]
        portfolio = best["portfolio"]

        portfolio_curve = []
        if "portfolio_df" in portfolio:
            pdf = portfolio["portfolio_df"]
            for idx, row in pdf.iterrows():
                d = idx.strftime("%Y-%m-%d") if isinstance(idx, pd.Timestamp) else str(idx)
                portfolio_curve.append({
                    "date": d,
                    "value": _safe_json(row["Total_Value"]),
                    "cash": _safe_json(row["Cash"]),
                    "invested": _safe_json(row["Total_Invested"]),
                })

        per_stock_results = {}
        if "per_stock" in portfolio:
            for tk, ps in portfolio["per_stock"].items():
                per_stock_results[tk] = {
                    "total_return": _safe_json(ps["total_return"]),
                    "max_drawdown": _safe_json(ps["max_drawdown"]),
                    "win_rate": _safe_json(ps["win_rate"]),
                    "sharpe_ratio": _safe_json(ps["sharpe_ratio"]),
                    "total_trades": _safe_json(ps["total_trades"]),
                    "total_costs": _safe_json(ps["total_costs"]),
                }

        signals_summary = {}
        if "signals" in best:
            for tk, sig_df in best["signals"].items():
                buy_count = int((sig_df["Signal"] == 1).sum())
                sell_count = int((sig_df["Signal"] == 0).sum())
                avg_conf = float(sig_df["Confidence"].mean())
                last_signal = "BUY" if sig_df["Signal"].iloc[-1] == 1 else "SELL"
                last_conf = float(sig_df["Confidence"].iloc[-1])
                signals_summary[tk] = {
                    "buy_days": buy_count,
                    "sell_days": sell_count,
                    "avg_confidence": _safe_json(avg_conf),
                    "last_signal": last_signal,
                    "last_confidence": _safe_json(last_conf),
                }

        shariah_results = {}
        try:
            shariah_results_raw = assess_shariah_compliance(list(featured_data.keys()), standard=shariah_standard)
            for tk, sr in shariah_results_raw.items():
                shariah_results[tk] = {
                    "score": _safe_json(sr["score"]),
                    "verdict": sr["verdict"],
                    "sector": sr.get("sector", "Unknown"),
                    "industry": sr.get("industry", "Unknown"),
                    "activity": {
                        "compliant": sr["activity"]["compliant"],
                        "detail": sr["activity"]["detail"],
                        "flags": sr["activity"].get("flags", []),
                    },
                    "financials": {
                        "available": sr["financials"].get("available", False),
                        "ratios": {k: _safe_json(v) for k, v in sr["financials"].get("ratios", {}).items()},
                        "thresholds": {k: _safe_json(v) for k, v in sr["financials"].get("thresholds", {}).items()},
                        "flags": sr["financials"].get("flags", []),
                    },
                }
        except Exception:
            pass

        model_accuracy = {}
        for name, res in research_results.items():
            model_accuracy[name] = _safe_json(res["accuracy"])

        response = {
            "success": True,
            "tickers_analyzed": list(featured_data.keys()),
            "download_errors": [{"ticker": t, "error": e} for t, e in download_errors],
            "leaderboard": leaderboard_data,
            "best_model": best_model_name,
            "model_accuracy": model_accuracy,
            "portfolio_summary": {
                "total_return": _safe_json(portfolio["total_return"]),
                "max_drawdown": _safe_json(portfolio["max_drawdown"]),
                "win_rate": _safe_json(portfolio["win_rate"]),
                "sharpe_ratio": _safe_json(portfolio["sharpe_ratio"]),
                "total_trades": _safe_json(portfolio["total_trades"]),
                "total_costs": _safe_json(portfolio["total_costs"]),
                "initial_capital": capital,
                "final_value": _safe_json(portfolio_curve[-1]["value"]) if portfolio_curve else capital,
            },
            "portfolio_curve": portfolio_curve,
            "per_stock": per_stock_results,
            "signals": signals_summary,
            "shariah": shariah_results,
            "validation": validation_mode,
        }

        return jsonify(response)

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/news/sentiment", methods=["POST"])
def news_sentiment():
    try:
        body = _parse_json_body()
        raw_tickers = body.get("tickers", [])
        tickers, err = _validate_tickers(raw_tickers, MAX_TICKERS)
        if err or not tickers:
            return jsonify({"success": False, "error": err or "No valid tickers provided"}), 400

        from news_loader import fetch_universe_news, build_news_sentiment_df

        news_raw = fetch_universe_news(tickers)
        if news_raw.empty:
            return jsonify({
                "success": True,
                "tickers": tickers,
                "articles": [],
                "summary": {t: {"count": 0, "avg_sentiment": 0, "positive": 0, "negative": 0, "neutral": 0} for t in tickers},
                "total_articles": 0,
            })

        news_df = build_news_sentiment_df(news_raw)

        articles = []
        for _, row in news_df.iterrows():
            ts = row.get("timestamp")
            if isinstance(ts, pd.Timestamp):
                ts_str = ts.isoformat()
            else:
                ts_str = str(ts) if ts else ""

            score = _safe_json(row.get("sentiment_score", 0))
            if score is not None and score > 0.1:
                label = "positive"
            elif score is not None and score < -0.1:
                label = "negative"
            else:
                label = "neutral"

            articles.append({
                "ticker": row.get("ticker", ""),
                "headline": row.get("headline", ""),
                "source": row.get("source", "Unknown"),
                "url": row.get("url", ""),
                "timestamp": ts_str,
                "sentiment_score": score,
                "sentiment_label": label,
            })

        summary = {}
        for t in tickers:
            tk_articles = [a for a in articles if a["ticker"] == t]
            scores = [a["sentiment_score"] for a in tk_articles if a["sentiment_score"] is not None]
            summary[t] = {
                "count": len(tk_articles),
                "avg_sentiment": _safe_json(np.mean(scores)) if scores else 0,
                "positive": sum(1 for a in tk_articles if a["sentiment_label"] == "positive"),
                "negative": sum(1 for a in tk_articles if a["sentiment_label"] == "negative"),
                "neutral": sum(1 for a in tk_articles if a["sentiment_label"] == "neutral"),
            }

        return jsonify({
            "success": True,
            "tickers": tickers,
            "articles": articles,
            "summary": summary,
            "total_articles": len(articles),
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


def _build_picks_response(tickers):
    from picks import rank_picks

    picks = rank_picks(tickers)

    result = []
    for p in picks:
        upside = None
        if p.get("current_price") and p.get("target_price"):
            try:
                upside = (float(p["target_price"]) / float(p["current_price"]) - 1) * 100
            except (TypeError, ValueError, ZeroDivisionError):
                pass

        reasons = []
        for r in p.get("reasons", []):
            reasons.append({
                "category": r.get("category", ""),
                "signal": r.get("signal", ""),
                "detail": r.get("detail", ""),
            })

        result.append({
            "ticker": p["ticker"],
            "name": p.get("name", p["ticker"]),
            "sector": p.get("sector", "N/A"),
            "current_price": _safe_json(p.get("current_price")),
            "target_price": _safe_json(p.get("target_price")),
            "upside": _safe_json(upside),
            "total_score": _safe_json(p["total_score"]),
            "technical_score": _safe_json(p.get("technical_score")),
            "fundamental_score": _safe_json(p.get("fundamental_score")),
            "sentiment_score": _safe_json(p.get("sentiment_score")),
            "verdict": p["verdict"],
            "buy_now": p.get("buy_now", False),
            "horizon": p.get("horizon", "N/A"),
            "hold_days_min": _safe_json(p.get("hold_days_min")),
            "hold_days_max": _safe_json(p.get("hold_days_max")),
            "exit_strategy": p.get("exit_strategy", ""),
            "exit_reasons": p.get("exit_reasons", []),
            "reasons": reasons,
            "rsi": _safe_json(p.get("rsi")),
            "mom_5": _safe_json(p.get("mom_5")),
            "mom_20": _safe_json(p.get("mom_20")),
            "avg_sentiment": _safe_json(p.get("avg_sentiment")),
            "shariah_score": _safe_json(p.get("shariah_score")),
            "shariah_verdict": p.get("shariah_verdict", "N/A"),
        })

    day_trades = [p for p in result if p.get("buy_now") and p.get("hold_days_max", 0) and p["hold_days_max"] <= 3]
    week_trades = [p for p in result if p.get("buy_now") and p.get("hold_days_min", 0) and 3 <= p["hold_days_min"] <= 14]
    month_trades = [p for p in result if p.get("buy_now") and p.get("hold_days_min", 0) and 14 <= p["hold_days_min"] <= 90]
    long_term = [p for p in result if p.get("buy_now") and p.get("hold_days_min", 0) and p["hold_days_min"] >= 90]

    return {
        "success": True,
        "all_picks": result,
        "day_trades": day_trades[:10],
        "week_trades": week_trades[:10],
        "month_trades": month_trades[:10],
        "long_term": long_term[:10],
        "total_analyzed": len(result),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@app.route("/api/picks/rank", methods=["POST"])
def rank_picks_endpoint():
    try:
        body = _parse_json_body()
        raw_tickers = body.get("tickers", None)
        force_refresh = body.get("refresh", False)

        using_defaults = raw_tickers is None
        if raw_tickers is not None:
            tickers, _ = _validate_tickers(raw_tickers, MAX_PICKS_TICKERS)
            if not tickers:
                tickers = DEFAULT_PICKS_TICKERS
                using_defaults = True
        else:
            tickers = DEFAULT_PICKS_TICKERS

        if using_defaults and not force_refresh:
            cached = _load_picks_cache()
            if cached:
                cached["from_cache"] = True
                return jsonify(cached)

        response_data = _build_picks_response(tickers)

        if using_defaults:
            _save_picks_cache(response_data)

        response_data["from_cache"] = False
        return jsonify(response_data)

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/shariah/screen", methods=["POST"])
def shariah_screen():
    try:
        body = _parse_json_body()
        raw_tickers = body.get("tickers", [])
        tickers, err = _validate_tickers(raw_tickers, MAX_TICKERS)
        if err or not tickers:
            return jsonify({"success": False, "error": err or "No valid tickers provided"}), 400

        standard = body.get("standard", "MSCI")
        if standard not in ("MSCI", "AAOIFI"):
            standard = "MSCI"

        from shariah import assess_shariah_compliance

        results_raw = assess_shariah_compliance(tickers, standard=standard)

        results = {}
        for tk, sr in results_raw.items():
            results[tk] = {
                "score": _safe_json(sr["score"]),
                "verdict": sr["verdict"],
                "sector": sr.get("sector", "Unknown"),
                "industry": sr.get("industry", "Unknown"),
                "activity": {
                    "compliant": sr["activity"]["compliant"],
                    "detail": sr["activity"]["detail"],
                    "flags": sr["activity"].get("flags", []),
                },
                "financials": {
                    "available": sr["financials"].get("available", False),
                    "ratios": {k: _safe_json(v) for k, v in sr["financials"].get("ratios", {}).items()},
                    "thresholds": {k: _safe_json(v) for k, v in sr["financials"].get("thresholds", {}).items()},
                    "flags": sr["financials"].get("flags", []),
                },
                "standard": standard,
            }

        compliant_count = sum(1 for r in results.values() if r["verdict"] == "Compliant")

        return jsonify({
            "success": True,
            "results": results,
            "standard": standard,
            "total": len(results),
            "compliant": compliant_count,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/paper-trading/status", methods=["GET"])
def paper_trading_status():
    try:
        import psycopg2
        import psycopg2.extras
        conn = psycopg2.connect(os.environ.get("DATABASE_URL"))
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("SELECT * FROM simulations ORDER BY strategy_name")
        sims = cur.fetchall()

        result = []
        for sim in sims:
            cur.execute(
                "SELECT * FROM positions WHERE simulation_id = %s AND closed_at IS NULL ORDER BY ticker",
                (sim["id"],)
            )
            positions = cur.fetchall()

            cur.execute(
                "SELECT COUNT(*) as cnt FROM trade_log WHERE simulation_id = %s",
                (sim["id"],)
            )
            trade_count = cur.fetchone()["cnt"]

            result.append({
                "id": sim["id"],
                "strategy_name": sim["strategy_name"],
                "display_name": STRATEGY_CONFIGS.get(sim["strategy_name"], {}).get("display_name", sim["strategy_name"]),
                "status": sim["status"],
                "initial_capital": float(sim["initial_capital"]),
                "current_cash": float(sim["current_cash"]),
                "portfolio_value": float(sim["portfolio_value"]),
                "total_pnl": float(sim["total_pnl"]),
                "pnl_pct": round(float(sim["total_pnl"]) / float(sim["initial_capital"]) * 100, 2) if float(sim["initial_capital"]) > 0 else 0,
                "total_trades": trade_count,
                "open_positions": len(positions),
                "positions": [{
                    "ticker": p["ticker"],
                    "shares": float(p["shares"]),
                    "avg_entry": float(p["avg_entry_price"]),
                    "current_price": float(p["current_price"]) if p["current_price"] else None,
                    "unrealized_pnl": float(p["unrealized_pnl"]) if p["unrealized_pnl"] else 0,
                } for p in positions],
                "start_date": str(sim["start_date"]),
                "end_date": str(sim["end_date"]),
                "commit_hash": sim["commit_hash"],
                "updated_at": sim["updated_at"].isoformat() if sim["updated_at"] else None,
            })

        conn.close()

        from paper_trader import _trader_running
        return jsonify({
            "success": True,
            "simulations": result,
            "trader_running": _trader_running,
            "market_open": is_market_hours_check(),
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/paper-trading/trades", methods=["GET"])
def paper_trading_trades():
    try:
        import psycopg2
        import psycopg2.extras
        conn = psycopg2.connect(os.environ.get("DATABASE_URL"))
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        sim_id = request.args.get("simulation_id")
        strategy = request.args.get("strategy")
        limit = min(int(request.args.get("limit", 200)), 1000)

        query = "SELECT t.*, s.strategy_name FROM trade_log t JOIN simulations s ON t.simulation_id = s.id"
        params = []
        conditions = []

        if sim_id:
            conditions.append("t.simulation_id = %s")
            params.append(int(sim_id))
        if strategy:
            conditions.append("s.strategy_name = %s")
            params.append(strategy)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY t.created_at DESC LIMIT %s"
        params.append(limit)

        cur.execute(query, params)
        trades = cur.fetchall()
        conn.close()

        return jsonify({
            "success": True,
            "trades": [{
                "id": t["id"],
                "strategy": t["strategy_name"],
                "ticker": t["ticker"],
                "action": t["action"],
                "shares": float(t["shares"]),
                "price": float(t["price"]),
                "total_value": float(t["total_value"]),
                "confidence": float(t["confidence"]) if t["confidence"] else None,
                "reasoning": t["reasoning"],
                "timestamp": t["created_at"].isoformat() if t["created_at"] else None,
            } for t in trades],
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/paper-trading/snapshots", methods=["GET"])
def paper_trading_snapshots():
    try:
        import psycopg2
        import psycopg2.extras
        conn = psycopg2.connect(os.environ.get("DATABASE_URL"))
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("""
            SELECT ps.*, s.strategy_name
            FROM portfolio_snapshots ps
            JOIN simulations s ON ps.simulation_id = s.id
            ORDER BY ps.created_at ASC
        """)
        rows = cur.fetchall()
        conn.close()

        snapshots = {}
        for r in rows:
            name = r["strategy_name"]
            if name not in snapshots:
                snapshots[name] = []
            snapshots[name].append({
                "timestamp": r["created_at"].isoformat(),
                "cash": float(r["cash"]),
                "portfolio_value": float(r["portfolio_value"]),
                "total_pnl": float(r["total_pnl"]),
                "pnl_pct": float(r["pnl_pct"]),
                "num_positions": r["num_positions"],
            })

        return jsonify({"success": True, "snapshots": snapshots})

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/paper-trading/control", methods=["POST"])
def paper_trading_control():
    try:
        body = _parse_json_body()
        action = body.get("action")

        if action == "start":
            from paper_trader import start_paper_trading
            start_paper_trading()
            return jsonify({"success": True, "message": "Paper trading started"})
        elif action == "stop":
            from paper_trader import stop_paper_trading
            stop_paper_trading()
            return jsonify({"success": True, "message": "Paper trading stopped"})
        elif action == "reset":
            import psycopg2
            conn = psycopg2.connect(os.environ.get("DATABASE_URL"))
            cur = conn.cursor()
            cur.execute("DELETE FROM simulations WHERE start_date = %s AND end_date = %s", (PAPER_START, PAPER_END))
            conn.commit()
            conn.close()
            from paper_trader import start_paper_trading, init_simulations
            init_simulations()
            return jsonify({"success": True, "message": "Simulations reset"})
        else:
            return jsonify({"error": "Invalid action. Use: start, stop, reset"}), 400

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


def is_market_hours_check():
    from paper_trader import is_market_hours
    return is_market_hours()


PAPER_START = "2026-03-09"
PAPER_END = "2026-03-13"


if __name__ == "__main__":
    from paper_trader import start_paper_trading
    start_paper_trading()

    debug_mode = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=5001, debug=debug_mode)
