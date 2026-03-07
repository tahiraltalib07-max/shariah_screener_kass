import pandas as pd
import numpy as np
from typing import Dict, Optional


def generate_signals(model, X: pd.DataFrame, scaler=None) -> pd.DataFrame:
    """
    Generate BUY / SELL signals with model confidence for a single stock.

    Args:
        model: trained classifier with .predict() and .predict_proba()
        X: feature matrix for the prediction period
        scaler: optional StandardScaler to transform X before prediction

    Returns:
        DataFrame with columns: Signal (1=BUY, 0=SELL), Confidence (0.5-1.0)
    """
    X_pred = X
    if scaler is not None:
        X_pred = pd.DataFrame(
            scaler.transform(X), index=X.index, columns=X.columns
        )

    predictions = model.predict(X_pred)
    probabilities = model.predict_proba(X_pred)

    confidence = np.where(
        predictions == 1,
        probabilities[:, 1],
        probabilities[:, 0],
    )

    result = pd.DataFrame(
        {"Signal": predictions, "Confidence": confidence},
        index=X.index,
    )
    return result


def signals_from_predictions(y_pred: pd.Series, y_proba: np.ndarray) -> pd.DataFrame:
    """
    Build a signals DataFrame from pre-computed predictions and probabilities.

    Used by walk-forward validation where predictions are already collected
    across multiple folds.

    Args:
        y_pred: Series of predictions (0/1) with DatetimeIndex
        y_proba: 2D array of class probabilities, shape (n, 2)

    Returns:
        DataFrame with Signal and Confidence columns
    """
    predictions = y_pred.values.astype(int)

    if len(predictions) != len(y_proba):
        raise ValueError(
            f"Prediction/probability length mismatch: {len(predictions)} vs {len(y_proba)}"
        )

    confidence = np.where(
        predictions == 1,
        y_proba[:, 1],
        y_proba[:, 0],
    )

    return pd.DataFrame(
        {"Signal": predictions, "Confidence": confidence},
        index=y_pred.index,
    )


def generate_signals_universe(
    models: Dict,
    featured_data: Dict[str, pd.DataFrame],
    mode: str = "per_stock",
) -> Dict[str, pd.DataFrame]:
    """
    Generate BUY / SELL signals with confidence for every stock in the universe.

    Supports per_stock, unified, and walk_forward modes.

    Args:
        models: Model results dict (shape depends on mode)
        featured_data: Dictionary mapping ticker -> featured DataFrame
        mode: 'per_stock', 'unified', or 'walk_forward'

    Returns:
        Dictionary mapping ticker -> DataFrame with Signal and Confidence columns
    """
    signals = {}

    if mode == "per_stock":
        for ticker, info in models.items():
            if ticker == "_skipped":
                continue
            sig = generate_signals(info["model"], info["X_test"], scaler=info.get("scaler"))
            signals[ticker] = sig

    elif mode == "unified":
        model = models["model"]
        scaler = models.get("scaler")
        for ticker, X_test_chunk in models["per_stock_splits"].items():
            sig = generate_signals(model, X_test_chunk, scaler=scaler)
            signals[ticker] = sig

    elif mode == "walk_forward":
        for ticker, info in models.items():
            if ticker == "_skipped":
                continue
            sig = signals_from_predictions(info["y_pred"], info["y_proba"])
            signals[ticker] = sig

    return signals
