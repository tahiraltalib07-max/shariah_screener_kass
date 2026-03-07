import pandas as pd
import numpy as np
from typing import Dict


def scale_confidence(raw_confidence: float) -> float:
    return max(0.0, min(1.0, (raw_confidence - 0.5) * 2.0))


def sentiment_adjust_weight(base_weight: float, sentiment: float) -> float:
    if sentiment >= 0.5:
        boost = 1.0 + 0.3 * sentiment
        return min(1.0, base_weight * boost)
    elif sentiment >= 0.0:
        return base_weight
    elif sentiment >= -0.5:
        reduction = 1.0 + 0.4 * sentiment
        return max(0.0, base_weight * reduction)
    else:
        return 0.0


def run_backtest(
    df: pd.DataFrame,
    signals: pd.DataFrame,
    initial_capital: float = 10000.0,
    transaction_cost: float = 0.001,
    slippage: float = 0.0005,
    max_exposure: float = 1.0,
) -> dict:
    bt = df.loc[signals.index].copy()
    bt["Signal"] = signals["Signal"].values
    bt["Confidence"] = signals["Confidence"].values

    has_sentiment = "News_Sentiment" in bt.columns

    n = len(bt)
    cash = np.zeros(n)
    position_value = np.zeros(n)
    portfolio_value = np.zeros(n)
    shares_held = np.zeros(n)
    strategy_return = np.zeros(n)
    trade_costs = np.zeros(n)
    scaled_conf_arr = np.zeros(n)

    prices = bt["Close"].values
    sigs = bt["Signal"].values
    confs = bt["Confidence"].values
    sentiments = bt["News_Sentiment"].values if has_sentiment else np.zeros(n)

    cost_rate = transaction_cost + slippage
    cash[0] = initial_capital
    total_trades = 0

    for i in range(n):
        price = prices[i]

        if i > 0:
            shares_held[i] = shares_held[i - 1]
            cash[i] = cash[i - 1]

        position_value[i] = shares_held[i] * price
        current_portfolio = cash[i] + position_value[i]

        sc = scale_confidence(confs[i])
        sc = sentiment_adjust_weight(sc, sentiments[i])
        scaled_conf_arr[i] = sc

        if sentiments[i] <= -0.5 and sigs[i] == 1:
            sigs[i] = 0

        if sigs[i] == 1:
            target_notional = sc * max_exposure * current_portfolio
            target_notional = min(target_notional, max_exposure * current_portfolio)

            current_position = position_value[i]
            delta = target_notional - current_position

            if abs(delta) > 1.0:
                if delta > 0:
                    max_buy = cash[i] / (1 + cost_rate) if cost_rate < 1 else cash[i]
                    trade_amount = min(delta, max_buy)
                    if trade_amount > 0:
                        cost = trade_amount * cost_rate
                        new_shares = trade_amount / price
                        cash[i] -= (trade_amount + cost)
                        shares_held[i] += new_shares
                        trade_costs[i] += cost
                        total_trades += 1
                else:
                    sell_amount = min(abs(delta), position_value[i])
                    if sell_amount > 0:
                        shares_to_sell = sell_amount / price
                        cost = sell_amount * cost_rate
                        cash[i] += sell_amount - cost
                        shares_held[i] -= shares_to_sell
                        trade_costs[i] += cost
                        total_trades += 1

        elif sigs[i] == 0 and shares_held[i] > 0:
            sell_notional = shares_held[i] * price
            cost = sell_notional * cost_rate
            cash[i] += sell_notional - cost
            shares_held[i] = 0
            trade_costs[i] += cost
            total_trades += 1

        position_value[i] = shares_held[i] * price
        portfolio_value[i] = cash[i] + position_value[i]

        if i > 0 and portfolio_value[i - 1] > 0:
            strategy_return[i] = (portfolio_value[i] / portfolio_value[i - 1]) - 1

    bt["Cash"] = cash
    bt["Shares"] = shares_held
    bt["Position_Value"] = position_value
    bt["Portfolio_Value"] = portfolio_value
    bt["Strategy_Return"] = strategy_return
    bt["Trade_Costs"] = trade_costs
    bt["Scaled_Confidence"] = scaled_conf_arr
    bt["Cumulative_Return"] = portfolio_value / initial_capital

    total_return = (portfolio_value[-1] / initial_capital - 1) * 100

    running_max = np.maximum.accumulate(portfolio_value)
    drawdowns = np.where(running_max > 0, (portfolio_value - running_max) / running_max, 0)
    max_drawdown = drawdowns.min() * 100

    positive_days = np.sum(strategy_return > 0)
    negative_days = np.sum(strategy_return < 0)
    total_active = positive_days + negative_days
    win_rate = (positive_days / total_active * 100) if total_active > 0 else 0.0

    mean_daily = strategy_return.mean()
    std_daily = strategy_return.std()
    sharpe_ratio = (mean_daily / std_daily) * np.sqrt(252) if std_daily != 0 else 0.0

    return {
        "backtest_df": bt,
        "total_return": total_return,
        "max_drawdown": max_drawdown,
        "win_rate": win_rate,
        "sharpe_ratio": sharpe_ratio,
        "total_trades": total_trades,
        "total_costs": trade_costs.sum(),
    }


def run_portfolio_backtest(
    featured_data: Dict[str, pd.DataFrame],
    signals_dict: Dict[str, pd.DataFrame],
    initial_capital: float = 10000.0,
    transaction_cost: float = 0.001,
    slippage: float = 0.0005,
    max_exposure: float = 1.0,
) -> dict:
    tickers = list(signals_dict.keys())
    n_assets = len(tickers)
    if n_assets == 0:
        raise ValueError("No signals to backtest.")

    common_dates = None
    ticker_bt_data = {}
    for ticker in tickers:
        df = featured_data[ticker]
        sig = signals_dict[ticker]
        bt = df.loc[sig.index].copy()
        bt["Signal"] = sig["Signal"].values
        bt["Confidence"] = sig["Confidence"].values
        bt = bt[~bt.index.duplicated(keep="last")]
        ticker_bt_data[ticker] = bt
        dates = set(bt.index)
        common_dates = dates if common_dates is None else common_dates.intersection(dates)

    common_dates = sorted(common_dates)
    n_days = len(common_dates)

    cost_rate = transaction_cost + slippage

    cash = initial_capital
    shares = {tk: 0.0 for tk in tickers}

    records = []
    per_stock_trades = {tk: 0 for tk in tickers}
    per_stock_costs = {tk: 0.0 for tk in tickers}

    for day_idx, date in enumerate(common_dates):
        prices = {}
        sigs_today = {}
        confs_today = {}
        sentiments_today = {}
        for tk in tickers:
            row = ticker_bt_data[tk].loc[date]
            prices[tk] = float(row["Close"])
            sigs_today[tk] = int(row["Signal"])
            confs_today[tk] = float(row["Confidence"])
            sentiments_today[tk] = float(row["News_Sentiment"]) if "News_Sentiment" in row.index else 0.0

        position_values = {tk: shares[tk] * prices[tk] for tk in tickers}
        total_invested = sum(position_values.values())
        portfolio_val = cash + total_invested

        for tk in tickers:
            if sentiments_today[tk] <= -0.5 and sigs_today[tk] == 1:
                sigs_today[tk] = 0

        sell_tickers = [tk for tk in tickers if sigs_today[tk] == 0 and shares[tk] > 0]
        for tk in sell_tickers:
            sell_notional = shares[tk] * prices[tk]
            cost = sell_notional * cost_rate
            cash += sell_notional - cost
            shares[tk] = 0.0
            per_stock_trades[tk] += 1
            per_stock_costs[tk] += cost

        position_values = {tk: shares[tk] * prices[tk] for tk in tickers}
        total_invested = sum(position_values.values())
        portfolio_val = cash + total_invested

        if portfolio_val > 0 and total_invested > max_exposure * portfolio_val:
            excess = total_invested - max_exposure * portfolio_val
            held_tickers = [tk for tk in tickers if shares[tk] > 0]
            if held_tickers:
                for tk in held_tickers:
                    proportion = position_values[tk] / total_invested
                    trim = excess * proportion
                    shares_to_sell = trim / prices[tk]
                    shares_to_sell = min(shares_to_sell, shares[tk])
                    sell_notional = shares_to_sell * prices[tk]
                    cost = sell_notional * cost_rate
                    cash += sell_notional - cost
                    shares[tk] -= shares_to_sell
                    per_stock_trades[tk] += 1
                    per_stock_costs[tk] += cost
                position_values = {tk: shares[tk] * prices[tk] for tk in tickers}
                total_invested = sum(position_values.values())
                portfolio_val = cash + total_invested

        buy_tickers = [tk for tk in tickers if sigs_today[tk] == 1]
        raw_weights = {}
        for tk in buy_tickers:
            base_w = scale_confidence(confs_today[tk])
            raw_weights[tk] = sentiment_adjust_weight(base_w, sentiments_today[tk])

        total_raw = sum(raw_weights.values())
        current_exposure = total_invested / portfolio_val if portfolio_val > 0 else 0.0
        available_exposure = max(0.0, max_exposure - current_exposure)

        if total_raw > 0:
            if total_raw <= available_exposure:
                final_weights = raw_weights
            else:
                scale_factor = available_exposure / total_raw
                final_weights = {tk: w * scale_factor for tk, w in raw_weights.items()}
        else:
            final_weights = {}

        for tk, weight in final_weights.items():
            target_notional = weight * portfolio_val
            current_position = position_values.get(tk, 0.0)
            delta = target_notional - current_position

            if abs(delta) > 1.0:
                if delta > 0:
                    max_buy = cash / (1 + cost_rate) if cost_rate < 1 else cash
                    trade_amount = min(delta, max_buy)
                    if trade_amount > 0:
                        cost = trade_amount * cost_rate
                        new_shares = trade_amount / prices[tk]
                        cash -= (trade_amount + cost)
                        shares[tk] += new_shares
                        per_stock_trades[tk] += 1
                        per_stock_costs[tk] += cost
                else:
                    sell_amount = min(abs(delta), shares[tk] * prices[tk])
                    if sell_amount > 0:
                        shares_to_sell = sell_amount / prices[tk]
                        cost = sell_amount * cost_rate
                        cash += sell_amount - cost
                        shares[tk] -= shares_to_sell
                        per_stock_trades[tk] += 1
                        per_stock_costs[tk] += cost

        position_values = {tk: shares[tk] * prices[tk] for tk in tickers}
        total_invested = sum(position_values.values())
        portfolio_val = cash + total_invested

        record = {"Date": date, "Cash": cash, "Total_Value": portfolio_val, "Total_Invested": total_invested}
        for tk in tickers:
            record[f"{tk}_Shares"] = shares[tk]
            record[f"{tk}_Position"] = position_values[tk]
            record[f"{tk}_Signal"] = sigs_today[tk]
            record[f"{tk}_Confidence"] = confs_today[tk]
            record[f"{tk}_Scaled_Conf"] = sentiment_adjust_weight(
                scale_confidence(confs_today[tk]), sentiments_today[tk]
            )
            if final_weights.get(tk) is not None:
                record[f"{tk}_Weight"] = final_weights[tk]
            else:
                record[f"{tk}_Weight"] = 0.0
        records.append(record)

    portfolio_df = pd.DataFrame(records).set_index("Date")

    portfolio_df["Portfolio_Return"] = portfolio_df["Total_Value"].pct_change().fillna(0)
    portfolio_df["Exposure_Pct"] = np.where(
        portfolio_df["Total_Value"] > 0,
        portfolio_df["Total_Invested"] / portfolio_df["Total_Value"] * 100,
        0,
    )

    for tk in tickers:
        portfolio_df[f"{tk}_Value"] = portfolio_df[f"{tk}_Position"] + (
            portfolio_df["Cash"] / n_assets
        )

    total_return = (portfolio_df["Total_Value"].iloc[-1] / initial_capital - 1) * 100

    running_max = portfolio_df["Total_Value"].cummax()
    drawdowns = (portfolio_df["Total_Value"] - running_max) / running_max
    max_drawdown = drawdowns.min() * 100

    trading_returns = portfolio_df["Portfolio_Return"]
    positive = (trading_returns > 0).sum()
    negative = (trading_returns < 0).sum()
    total_active = positive + negative
    win_rate = (positive / total_active * 100) if total_active > 0 else 0.0

    mean_daily = trading_returns.mean()
    std_daily = trading_returns.std()
    sharpe_ratio = (mean_daily / std_daily) * np.sqrt(252) if std_daily != 0 else 0.0

    total_trades = sum(per_stock_trades.values())
    total_costs = sum(per_stock_costs.values())

    per_stock = {}
    for tk in tickers:
        pos_col = f"{tk}_Position"
        sig_col = f"{tk}_Signal"
        conf_col = f"{tk}_Confidence"
        sc_col = f"{tk}_Scaled_Conf"
        val_col = f"{tk}_Value"
        w_col = f"{tk}_Weight"

        bt_df = pd.DataFrame({
            "Close": [ticker_bt_data[tk].loc[d, "Close"] for d in common_dates],
            "Signal": portfolio_df[sig_col].values,
            "Confidence": portfolio_df[conf_col].values,
            "Scaled_Confidence": portfolio_df[sc_col].values,
            "Weight": portfolio_df[w_col].values,
            "Position_Value": portfolio_df[pos_col].values,
            "Portfolio_Value": portfolio_df[val_col].values,
        }, index=common_dates)

        bt_df["Strategy_Return"] = bt_df["Portfolio_Value"].pct_change().fillna(0)

        start_val = bt_df["Portfolio_Value"].iloc[0]
        end_val = bt_df["Portfolio_Value"].iloc[-1]
        tk_return = (end_val / start_val - 1) * 100 if start_val > 0 else 0.0

        rm = bt_df["Portfolio_Value"].cummax()
        dd = ((bt_df["Portfolio_Value"] - rm) / rm).min() * 100

        ret = bt_df["Strategy_Return"]
        pos_d = (ret > 0).sum()
        neg_d = (ret < 0).sum()
        act = pos_d + neg_d
        wr = (pos_d / act * 100) if act > 0 else 0.0

        m = ret.mean()
        s = ret.std()
        sr = (m / s) * np.sqrt(252) if s != 0 else 0.0

        per_stock[tk] = {
            "backtest_df": bt_df,
            "total_return": tk_return,
            "max_drawdown": dd,
            "win_rate": wr,
            "sharpe_ratio": sr,
            "total_trades": per_stock_trades[tk],
            "total_costs": per_stock_costs[tk],
        }

    exposure = {tk: initial_capital / n_assets for tk in tickers}

    return {
        "per_stock": per_stock,
        "portfolio_df": portfolio_df,
        "total_return": total_return,
        "max_drawdown": max_drawdown,
        "win_rate": win_rate,
        "sharpe_ratio": sharpe_ratio,
        "exposure": exposure,
        "total_trades": total_trades,
        "total_costs": total_costs,
    }
