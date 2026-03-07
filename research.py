import pandas as pd
import numpy as np
from typing import Dict, List

from model import (
    MODEL_CATALOG,
    prepare_data,
    train_per_stock,
    train_unified_model,
    walk_forward_per_stock,
    FEATURE_COLUMNS,
)
from strategy import generate_signals_universe
from backtest import run_portfolio_backtest


def run_research_pipeline(
    featured_data: Dict[str, pd.DataFrame],
    model_names: List[str],
    mode: str = "per_stock",
    test_size: float = 0.2,
    initial_capital: float = 10000.0,
    transaction_cost: float = 0.001,
    slippage: float = 0.0005,
    max_exposure: float = 1.0,
    validation: str = "single_split",
    train_window: int = 252,
    test_window: int = 63,
) -> Dict[str, dict]:
    """
    Run the full pipeline (train -> signals -> backtest) for every model in
    model_names and collect comparable performance metrics.

    Args:
        featured_data: Dictionary mapping ticker -> featured DataFrame
        model_names: List of model keys from MODEL_CATALOG
        mode: 'per_stock' or 'unified'
        test_size: Fraction of data reserved for testing (single split only)
        initial_capital: Starting capital for each backtest
        transaction_cost: Per-trade cost fraction
        slippage: Per-trade slippage fraction
        max_exposure: Max fraction of capital invested
        validation: 'single_split' or 'walk_forward'
        train_window: Walk-forward training window in days
        test_window: Walk-forward test window in days

    Returns:
        Dictionary mapping model_name -> dict with:
            model_results, signals, portfolio, accuracy
    """
    results = {}

    for name in model_names:
        if name not in MODEL_CATALOG:
            continue

        if validation == "walk_forward":
            model_results = walk_forward_per_stock(
                featured_data, model_name=name,
                train_window=train_window, test_window=test_window,
            )
            signal_mode = "walk_forward"
        elif mode == "per_stock":
            model_results = train_per_stock(featured_data, test_size, model_name=name)
            signal_mode = "per_stock"
        else:
            model_results = train_unified_model(featured_data, test_size, model_name=name)
            signal_mode = "unified"

        signals = generate_signals_universe(
            model_results, featured_data, mode=signal_mode,
        )

        if not signals:
            continue

        portfolio = run_portfolio_backtest(
            featured_data, signals,
            initial_capital=initial_capital,
            transaction_cost=transaction_cost,
            slippage=slippage,
            max_exposure=max_exposure,
        )

        if validation == "walk_forward" or mode == "per_stock":
            stock_results = {k: v for k, v in model_results.items() if k != "_skipped"}
            accuracies = [v["accuracy"] for v in stock_results.values()]
            avg_accuracy = np.mean(accuracies) if accuracies else 0.0
        else:
            avg_accuracy = model_results["accuracy"]

        results[name] = {
            "model_results": model_results,
            "signals": signals,
            "portfolio": portfolio,
            "accuracy": avg_accuracy,
            "validation": validation,
        }

    return results


def build_leaderboard(research_results: Dict[str, dict]) -> pd.DataFrame:
    """
    Build a leaderboard DataFrame from research pipeline results,
    ranked by Sharpe ratio descending.
    """
    rows = []
    for model_name, data in research_results.items():
        port = data["portfolio"]

        row = {
            "Model": model_name,
            "Accuracy (%)": data["accuracy"] * 100,
            "Return (%)": port["total_return"],
            "Max Drawdown (%)": port["max_drawdown"],
            "Win Rate (%)": port["win_rate"],
            "Sharpe Ratio": port["sharpe_ratio"],
            "Trades": port["total_trades"],
            "Costs ($)": port["total_costs"],
        }

        if data.get("validation") == "walk_forward":
            stock_results = {k: v for k, v in data["model_results"].items() if k != "_skipped"}
            folds = []
            for v in stock_results.values():
                folds.append(v.get("n_folds", 0))
            row["Folds"] = int(np.mean(folds)) if folds else 0

        rows.append(row)

    lb = pd.DataFrame(rows)
    lb = lb.sort_values("Sharpe Ratio", ascending=False).reset_index(drop=True)
    lb.index = lb.index + 1
    lb.index.name = "Rank"
    return lb
