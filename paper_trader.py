import os
import json
import time
import threading
import traceback
import subprocess
import psycopg2
import psycopg2.extras
from datetime import datetime, timedelta, timezone, time as dtime
from decimal import Decimal
from zoneinfo import ZoneInfo
import yfinance as yf
import numpy as np

DATABASE_URL = os.environ.get("DATABASE_URL")

MARKET_OPEN = dtime(9, 30)
MARKET_CLOSE = dtime(16, 0)
US_EASTERN = ZoneInfo("America/New_York")

TICK_INTERVAL = 60
INITIAL_CAPITAL = 1000.00
TRANSACTION_COST_PCT = 0.001
SLIPPAGE_PCT = 0.0005

START_DATE = "2026-03-09"
END_DATE = "2026-03-13"

STRATEGY_CONFIGS = {
    "day_trades": {
        "display_name": "Day Trades Top 10",
        "pick_filter": "day_trades",
        "max_picks": 10,
        "max_hold_days": 3,
    },
    "all_categories": {
        "display_name": "All Categories",
        "pick_filter": "all",
        "max_picks": 30,
        "max_hold_days": None,
    },
    "ai_best": {
        "display_name": "AI Best Performer",
        "pick_filter": "ai_best",
        "max_picks": 15,
        "max_hold_days": None,
    },
}


def get_db():
    return psycopg2.connect(DATABASE_URL)


def get_current_commit():
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=5
        )
        return result.stdout.strip()[:40] if result.returncode == 0 else "unknown"
    except Exception:
        return "unknown"


def is_market_hours():
    now = datetime.now(US_EASTERN)
    if now.weekday() >= 5:
        return False
    current_time = now.time()
    return MARKET_OPEN <= current_time <= MARKET_CLOSE


def next_market_open():
    now = datetime.now(US_EASTERN)
    target = now.replace(hour=9, minute=30, second=0, microsecond=0)
    if now.time() > MARKET_CLOSE:
        target += timedelta(days=1)
    while target.weekday() >= 5:
        target += timedelta(days=1)
    return target


def fetch_live_prices(tickers):
    prices = {}
    if not tickers:
        return prices
    try:
        batch = " ".join(tickers[:50])
        data = yf.download(batch, period="1d", interval="1m", progress=False, threads=True)
        if data is not None and not data.empty:
            close = data.get("Close")
            if close is not None and not close.empty:
                if len(tickers) == 1:
                    last = close.iloc[-1]
                    if not np.isnan(last):
                        prices[tickers[0]] = float(last)
                else:
                    last_row = close.iloc[-1]
                    for tk in tickers:
                        if tk in last_row.index:
                            val = last_row[tk]
                            if not np.isnan(val):
                                prices[tk] = float(val)
    except Exception as e:
        print(f"[PaperTrader] Price fetch error: {e}")
    return prices


def get_picks_for_strategy(strategy_name, config):
    try:
        from api_server import _load_picks_cache, _build_picks_response, DEFAULT_PICKS_TICKERS
        cached = _load_picks_cache()
        if not cached:
            cached = _build_picks_response(DEFAULT_PICKS_TICKERS)

        filter_type = config["pick_filter"]
        max_picks = config["max_picks"]

        if filter_type == "day_trades":
            picks = cached.get("day_trades", [])[:max_picks]
        elif filter_type == "all":
            picks = []
            for cat in ["day_trades", "week_trades", "month_trades", "long_term"]:
                picks.extend(cached.get(cat, []))
            picks = sorted(picks, key=lambda x: x.get("total_score", 0), reverse=True)[:max_picks]
        elif filter_type == "ai_best":
            all_picks = cached.get("all_picks", [])
            picks = sorted(all_picks, key=lambda x: x.get("total_score", 0), reverse=True)[:max_picks]
        else:
            picks = []

        return picks
    except Exception as e:
        print(f"[PaperTrader] Error getting picks for {strategy_name}: {e}")
        return []


def compute_position_sizes(picks, available_cash):
    if not picks or available_cash <= 0:
        return {}

    buy_picks = [p for p in picks if p.get("buy_now") and p.get("current_price") and p["current_price"] > 0]
    if not buy_picks:
        return {}

    scores = []
    for p in buy_picks:
        tech = abs(p.get("technical_score", 0))
        fund = abs(p.get("fundamental_score", 0))
        sent = abs(p.get("sentiment_score", 0))
        total = p.get("total_score", 0)
        confidence = max(0.1, (tech + fund + sent + max(total, 0)) / 100)
        scores.append((p["ticker"], confidence, p["current_price"]))

    total_confidence = sum(s[1] for s in scores)
    if total_confidence <= 0:
        return {}

    allocations = {}
    for ticker, conf, price in scores:
        weight = conf / total_confidence
        dollar_amount = available_cash * weight
        shares = dollar_amount / price
        if shares >= 0.001 and dollar_amount >= 1.0:
            allocations[ticker] = {
                "shares": round(shares, 6),
                "dollar_amount": round(dollar_amount, 2),
                "confidence": round(conf, 4),
                "price": price,
            }

    return allocations


def init_simulations():
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            "SELECT id, strategy_name, status FROM simulations WHERE start_date = %s AND end_date = %s",
            (START_DATE, END_DATE)
        )
        existing = {row["strategy_name"]: row for row in cur.fetchall()}

        commit = get_current_commit()

        for name, config in STRATEGY_CONFIGS.items():
            if name in existing:
                continue
            cur.execute(
                """INSERT INTO simulations (strategy_name, start_date, end_date, initial_capital, current_cash, portfolio_value, commit_hash, status)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, 'running')
                   RETURNING id""",
                (name, START_DATE, END_DATE, INITIAL_CAPITAL, INITIAL_CAPITAL, INITIAL_CAPITAL, commit)
            )
            sim_id = cur.fetchone()["id"]
            print(f"[PaperTrader] Created simulation {sim_id} for {config['display_name']}")

        conn.commit()
    finally:
        conn.close()


def get_active_simulations():
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            "SELECT * FROM simulations WHERE start_date = %s AND end_date = %s AND status = 'running'",
            (START_DATE, END_DATE)
        )
        return cur.fetchall()
    finally:
        conn.close()


def get_positions(conn, sim_id):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        "SELECT * FROM positions WHERE simulation_id = %s AND closed_at IS NULL",
        (sim_id,)
    )
    return cur.fetchall()


def execute_buy(conn, sim_id, ticker, shares, price, confidence, reasoning):
    cost = float(shares) * price
    fees = cost * (TRANSACTION_COST_PCT + SLIPPAGE_PCT)
    total = cost + fees

    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute("SELECT current_cash FROM simulations WHERE id = %s FOR UPDATE", (sim_id,))
    sim = cur.fetchone()
    if float(sim["current_cash"]) < total:
        return False

    cur.execute(
        "SELECT id, shares, avg_entry_price FROM positions WHERE simulation_id = %s AND ticker = %s AND closed_at IS NULL",
        (sim_id, ticker)
    )
    existing = cur.fetchone()

    if existing:
        old_shares = float(existing["shares"])
        old_avg = float(existing["avg_entry_price"])
        new_shares = old_shares + float(shares)
        new_avg = ((old_avg * old_shares) + (price * float(shares))) / new_shares
        cur.execute(
            "UPDATE positions SET shares = %s, avg_entry_price = %s, current_price = %s WHERE id = %s",
            (new_shares, round(new_avg, 4), price, existing["id"])
        )
    else:
        cur.execute(
            "INSERT INTO positions (simulation_id, ticker, shares, avg_entry_price, current_price) VALUES (%s, %s, %s, %s, %s)",
            (sim_id, ticker, shares, price, price)
        )

    cur.execute(
        "UPDATE simulations SET current_cash = current_cash - %s, total_trades = total_trades + 1, updated_at = NOW() WHERE id = %s",
        (total, sim_id)
    )

    cur.execute(
        "INSERT INTO trade_log (simulation_id, ticker, action, shares, price, total_value, confidence, reasoning) VALUES (%s, %s, 'BUY', %s, %s, %s, %s, %s)",
        (sim_id, ticker, shares, price, round(total, 2), confidence, reasoning)
    )

    return True


def execute_sell(conn, sim_id, ticker, shares, price, reasoning):
    revenue = float(shares) * price
    fees = revenue * (TRANSACTION_COST_PCT + SLIPPAGE_PCT)
    net = revenue - fees

    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute(
        "SELECT id, shares, avg_entry_price FROM positions WHERE simulation_id = %s AND ticker = %s AND closed_at IS NULL",
        (sim_id, ticker)
    )
    pos = cur.fetchone()
    if not pos:
        return False

    sell_shares = min(float(shares), float(pos["shares"]))
    remaining = float(pos["shares"]) - sell_shares

    if remaining < 0.001:
        cur.execute("UPDATE positions SET shares = 0, closed_at = NOW(), current_price = %s WHERE id = %s", (price, pos["id"]))
    else:
        cur.execute("UPDATE positions SET shares = %s, current_price = %s WHERE id = %s", (remaining, price, pos["id"]))

    cur.execute(
        "UPDATE simulations SET current_cash = current_cash + %s, total_trades = total_trades + 1, updated_at = NOW() WHERE id = %s",
        (net, sim_id)
    )

    cur.execute(
        "INSERT INTO trade_log (simulation_id, ticker, action, shares, price, total_value, confidence, reasoning) VALUES (%s, %s, 'SELL', %s, %s, %s, %s, %s)",
        (sim_id, ticker, sell_shares, price, round(net, 2), None, reasoning)
    )

    return True


def update_portfolio_value(conn, sim_id, prices):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    positions = get_positions(conn, sim_id)

    invested_value = 0.0
    for pos in positions:
        tk = pos["ticker"]
        current_price = prices.get(tk, float(pos.get("current_price") or pos["avg_entry_price"]))
        shares = float(pos["shares"])
        entry = float(pos["avg_entry_price"])
        unrealized = (current_price - entry) * shares
        invested_value += current_price * shares

        cur.execute(
            "UPDATE positions SET current_price = %s, unrealized_pnl = %s WHERE id = %s",
            (current_price, round(unrealized, 2), pos["id"])
        )

    cur.execute("SELECT current_cash FROM simulations WHERE id = %s", (sim_id,))
    cash = float(cur.fetchone()["current_cash"])
    portfolio_val = cash + invested_value
    total_pnl = portfolio_val - INITIAL_CAPITAL
    pnl_pct = (total_pnl / INITIAL_CAPITAL) * 100

    cur.execute(
        "UPDATE simulations SET portfolio_value = %s, total_pnl = %s, updated_at = NOW() WHERE id = %s",
        (round(portfolio_val, 2), round(total_pnl, 2), sim_id)
    )

    cur.execute(
        "INSERT INTO portfolio_snapshots (simulation_id, cash, portfolio_value, total_pnl, pnl_pct, num_positions) VALUES (%s, %s, %s, %s, %s, %s)",
        (sim_id, round(cash, 2), round(portfolio_val, 2), round(total_pnl, 2), round(pnl_pct, 4), len(positions))
    )


def run_strategy_tick(sim, config, prices):
    sim_id = sim["id"]
    strategy_name = sim["strategy_name"]

    conn = get_db()
    try:
        positions = get_positions(conn, sim_id)
        current_tickers = [p["ticker"] for p in positions if float(p["shares"]) > 0]

        picks = get_picks_for_strategy(strategy_name, config)
        pick_tickers = {p["ticker"] for p in picks if p.get("buy_now")}
        pick_map = {p["ticker"]: p for p in picks}

        for pos in positions:
            tk = pos["ticker"]
            if float(pos["shares"]) <= 0:
                continue
            price = prices.get(tk)
            if not price:
                continue

            should_sell = False
            reason = ""

            if tk not in pick_tickers:
                should_sell = True
                reason = f"No longer in picks list for {strategy_name}"

            entry = float(pos["avg_entry_price"])
            pnl_pct = ((price - entry) / entry) * 100 if entry > 0 else 0

            if config.get("max_hold_days"):
                opened = pos["opened_at"]
                if opened:
                    age = (datetime.now(timezone.utc) - opened.replace(tzinfo=timezone.utc)).days
                    if age >= config["max_hold_days"]:
                        should_sell = True
                        reason = f"Max hold period {config['max_hold_days']} days reached"

            if pnl_pct >= 5.0:
                should_sell = True
                reason = f"Take profit at {pnl_pct:.1f}%"
            elif pnl_pct <= -3.0:
                should_sell = True
                reason = f"Stop loss at {pnl_pct:.1f}%"

            if strategy_name == "ai_best" and tk in pick_map:
                pick = pick_map[tk]
                if pick.get("total_score", 0) < 0:
                    should_sell = True
                    reason = f"Score dropped to {pick['total_score']}"

            if should_sell:
                execute_sell(conn, sim_id, tk, pos["shares"], price, reason)

        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT current_cash FROM simulations WHERE id = %s", (sim_id,))
        cash = float(cur.fetchone()["current_cash"])

        buy_picks = [p for p in picks if p.get("buy_now") and p["ticker"] not in current_tickers and p["ticker"] in prices]

        if buy_picks and cash > 5.0:
            for p in buy_picks:
                p["current_price"] = prices.get(p["ticker"], p.get("current_price"))

            allocations = compute_position_sizes(buy_picks, cash * 0.95)

            for ticker, alloc in allocations.items():
                pick = pick_map.get(ticker, {})
                reason = f"Score: {pick.get('total_score', '?')}, Verdict: {pick.get('verdict', '?')}"
                execute_buy(
                    conn, sim_id, ticker,
                    alloc["shares"], alloc["price"],
                    alloc["confidence"], reason
                )

        update_portfolio_value(conn, sim_id, prices)
        conn.commit()

    except Exception as e:
        conn.rollback()
        print(f"[PaperTrader] Strategy {strategy_name} tick error: {e}")
        traceback.print_exc()
    finally:
        conn.close()


def run_tick():
    simulations = get_active_simulations()
    if not simulations:
        return

    all_tickers = set()
    for sim in simulations:
        config = STRATEGY_CONFIGS.get(sim["strategy_name"], {})
        picks = get_picks_for_strategy(sim["strategy_name"], config)
        all_tickers.update(p["ticker"] for p in picks if p.get("ticker"))

    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        for sim in simulations:
            cur.execute(
                "SELECT DISTINCT ticker FROM positions WHERE simulation_id = %s AND closed_at IS NULL",
                (sim["id"],)
            )
            for row in cur.fetchall():
                all_tickers.add(row["ticker"])
    finally:
        conn.close()

    prices = fetch_live_prices(list(all_tickers))
    if not prices:
        print("[PaperTrader] No prices fetched, skipping tick")
        return

    for sim in simulations:
        config = STRATEGY_CONFIGS.get(sim["strategy_name"])
        if config:
            run_strategy_tick(sim, config, prices)

    now_et = datetime.now(US_EASTERN)
    print(f"[PaperTrader] Tick complete at {now_et.strftime('%H:%M:%S ET')} | {len(prices)} prices | {len(simulations)} strategies")


def check_simulation_end():
    now = datetime.now(US_EASTERN)
    end = datetime.strptime(END_DATE, "%Y-%m-%d").replace(tzinfo=US_EASTERN)
    end = end.replace(hour=16, minute=0)
    if now > end:
        conn = get_db()
        try:
            cur = conn.cursor()
            cur.execute(
                "UPDATE simulations SET status = 'completed', updated_at = NOW() WHERE start_date = %s AND end_date = %s AND status = 'running'",
                (START_DATE, END_DATE)
            )
            if cur.rowcount > 0:
                print(f"[PaperTrader] Completed {cur.rowcount} simulations")
            conn.commit()
        finally:
            conn.close()
        return True
    return False


_trader_thread = None
_trader_running = False


def start_paper_trading():
    global _trader_thread, _trader_running
    if _trader_running:
        return

    _trader_running = True

    def loop():
        global _trader_running
        print("[PaperTrader] Background trading started")

        try:
            init_simulations()
        except Exception as e:
            print(f"[PaperTrader] Init error: {e}")
            traceback.print_exc()

        while _trader_running:
            try:
                if check_simulation_end():
                    print("[PaperTrader] All simulations completed, stopping")
                    _trader_running = False
                    break

                if is_market_hours():
                    run_tick()
                    time.sleep(TICK_INTERVAL)
                else:
                    nxt = next_market_open()
                    now = datetime.now(US_EASTERN)
                    wait = (nxt - now).total_seconds()
                    wait = min(wait, 300)
                    print(f"[PaperTrader] Market closed. Next check in {wait:.0f}s")
                    time.sleep(max(wait, 30))

            except Exception as e:
                print(f"[PaperTrader] Loop error: {e}")
                traceback.print_exc()
                time.sleep(60)

    _trader_thread = threading.Thread(target=loop, daemon=True, name="PaperTrader")
    _trader_thread.start()


def stop_paper_trading():
    global _trader_running
    _trader_running = False
    print("[PaperTrader] Stopping...")


def save_model_snapshot(strategy_name, model_config=None, feature_config=None):
    commit = get_current_commit()
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO model_snapshots (commit_hash, strategy_name, model_config, feature_config)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (commit_hash, strategy_name) DO UPDATE
               SET model_config = EXCLUDED.model_config, feature_config = EXCLUDED.feature_config, created_at = NOW()""",
            (commit, strategy_name, json.dumps(model_config or {}), json.dumps(feature_config or {}))
        )
        conn.commit()
        print(f"[PaperTrader] Saved model snapshot for {strategy_name} @ {commit[:8]}")
    finally:
        conn.close()


def load_model_snapshot(strategy_name, commit_hash=None):
    if commit_hash is None:
        commit_hash = get_current_commit()
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            "SELECT * FROM model_snapshots WHERE strategy_name = %s AND commit_hash = %s",
            (strategy_name, commit_hash)
        )
        row = cur.fetchone()
        if row:
            return {
                "model_config": row["model_config"],
                "feature_config": row["feature_config"],
                "commit_hash": row["commit_hash"],
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
            }
        return None
    finally:
        conn.close()
