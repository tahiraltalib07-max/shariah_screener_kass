import pandas as pd
import numpy as np
from typing import Dict, Tuple, List
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from sklearn.preprocessing import StandardScaler


FEATURE_COLUMNS = [
    "Daily_Return", "MA_10", "MA_50", "RSI", "Volatility",
    "Mom_5", "Mom_20", "Mom_60",
    "Vol_Change",
    "MA_Cross_10_50", "MA_Cross_Signal",
    "SPY_Volatility", "VIX_Proxy",
    "Rel_Strength_20", "Rel_Strength_60",
    "News_Sentiment", "News_Count",
]

MODEL_CATALOG = {
    "RandomForest": {
        "class": RandomForestClassifier,
        "params": {"n_estimators": 100, "max_depth": 5, "random_state": 42, "n_jobs": -1},
        "needs_scaling": False,
    },
    "GradientBoosting": {
        "class": GradientBoostingClassifier,
        "params": {"n_estimators": 100, "max_depth": 3, "learning_rate": 0.1, "random_state": 42},
        "needs_scaling": False,
    },
    "LogisticRegression": {
        "class": LogisticRegression,
        "params": {"max_iter": 1000, "random_state": 42, "n_jobs": -1},
        "needs_scaling": True,
    },
}


def prepare_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """
    Prepare features (X) and target (y) for a single stock.

    The target variable is binary:
        1 = next day's close is higher than today's close (UP)
        0 = next day's close is lower or equal (DOWN)
    """
    df = df.copy()
    df["Target"] = (df["Close"].shift(-1) > df["Close"]).astype(int)
    df.dropna(inplace=True)

    X = df[FEATURE_COLUMNS]
    y = df["Target"]

    return X, y


def _fit_and_predict(spec, X_train, y_train, X_test):
    """Train a model on X_train/y_train and return predictions + probabilities on X_test."""
    scaler = None
    X_tr = X_train
    X_te = X_test

    if spec["needs_scaling"]:
        scaler = StandardScaler()
        X_tr = pd.DataFrame(scaler.fit_transform(X_train), index=X_train.index, columns=X_train.columns)
        X_te = pd.DataFrame(scaler.transform(X_test), index=X_test.index, columns=X_test.columns)

    model = spec["class"](**spec["params"])
    model.fit(X_tr, y_train)

    y_pred = model.predict(X_te)
    y_proba = model.predict_proba(X_te)

    return model, scaler, y_pred, y_proba


def train_model(X: pd.DataFrame, y: pd.Series, test_size: float = 0.2, model_name: str = "RandomForest"):
    """
    Train a classifier to predict next-day price direction (single split).

    Returns:
        model, X_train, X_test, y_train, y_test, accuracy, report, scaler
    """
    spec = MODEL_CATALOG[model_name]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, shuffle=False
    )

    model, scaler, y_pred, _ = _fit_and_predict(spec, X_train, y_train, X_test)
    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, target_names=["DOWN", "UP"])

    return model, X_train, X_test, y_train, y_test, accuracy, report, scaler


def walk_forward_single(
    X: pd.DataFrame,
    y: pd.Series,
    model_name: str = "RandomForest",
    train_window: int = 252,
    test_window: int = 63,
) -> dict:
    """
    Walk-forward validation for a single stock.

    Slides a training window across the data, training on each window and
    predicting on the next test_window days. Collects all out-of-sample
    predictions and per-fold metrics.

    Args:
        X: Feature matrix
        y: Target vector
        model_name: Key from MODEL_CATALOG
        train_window: Number of days in the training window
        test_window: Number of days in each test period

    Returns:
        Dictionary with:
            model: last trained model (for feature importance display)
            scaler: last scaler used
            X_test: concatenated out-of-sample X
            y_test: concatenated out-of-sample y
            y_pred: concatenated out-of-sample predictions
            y_proba: concatenated out-of-sample probabilities
            accuracy: overall out-of-sample accuracy
            report: classification report on all out-of-sample predictions
            fold_metrics: list of per-fold dicts with accuracy, train/test indices
            n_folds: number of folds executed
    """
    spec = MODEL_CATALOG[model_name]
    n = len(X)

    if n < train_window + test_window:
        raise ValueError(
            f"Not enough data ({n} rows) for walk-forward with "
            f"train_window={train_window} and test_window={test_window}."
        )

    all_X_test = []
    all_y_test = []
    all_y_pred = []
    all_y_proba = []
    fold_metrics = []
    last_model = None
    last_scaler = None

    start = 0
    while start + train_window + test_window <= n:
        train_end = start + train_window
        test_end = min(train_end + test_window, n)

        X_tr = X.iloc[start:train_end]
        y_tr = y.iloc[start:train_end]
        X_te = X.iloc[train_end:test_end]
        y_te = y.iloc[train_end:test_end]

        model, scaler, y_pred, y_proba = _fit_and_predict(spec, X_tr, y_tr, X_te)

        fold_acc = accuracy_score(y_te, y_pred)
        fold_metrics.append({
            "fold": len(fold_metrics) + 1,
            "train_start": X_tr.index[0],
            "train_end": X_tr.index[-1],
            "test_start": X_te.index[0],
            "test_end": X_te.index[-1],
            "accuracy": fold_acc,
            "test_size": len(X_te),
        })

        all_X_test.append(X_te)
        all_y_test.append(y_te)
        all_y_pred.append(pd.Series(y_pred, index=X_te.index))
        all_y_proba.append(y_proba)

        last_model = model
        last_scaler = scaler

        start += test_window

    if not all_X_test:
        return None

    concat_X = pd.concat(all_X_test)
    concat_y = pd.concat(all_y_test)
    concat_pred = pd.concat(all_y_pred)
    concat_proba = np.vstack(all_y_proba)

    overall_acc = accuracy_score(concat_y, concat_pred)
    overall_report = classification_report(concat_y, concat_pred, target_names=["DOWN", "UP"])

    return {
        "model": last_model,
        "scaler": last_scaler,
        "X_test": concat_X,
        "y_test": concat_y,
        "y_pred": concat_pred,
        "y_proba": concat_proba,
        "accuracy": overall_acc,
        "report": overall_report,
        "fold_metrics": fold_metrics,
        "n_folds": len(fold_metrics),
    }


def train_per_stock(
    featured_data: Dict[str, pd.DataFrame],
    test_size: float = 0.2,
    model_name: str = "RandomForest",
) -> dict:
    """Train a separate model for each stock (single split)."""
    results = {}
    skipped = []
    for ticker, df in featured_data.items():
        X, y = prepare_data(df)
        if len(X) < 50:
            skipped.append(ticker)
            continue
        model, X_train, X_test, y_train, y_test, acc, rep, scaler = train_model(
            X, y, test_size, model_name=model_name
        )
        results[ticker] = {
            "model": model,
            "scaler": scaler,
            "X_train": X_train,
            "X_test": X_test,
            "y_train": y_train,
            "y_test": y_test,
            "accuracy": acc,
            "report": rep,
        }
    results["_skipped"] = skipped
    return results


def walk_forward_per_stock(
    featured_data: Dict[str, pd.DataFrame],
    model_name: str = "RandomForest",
    train_window: int = 252,
    test_window: int = 63,
) -> dict:
    """
    Run walk-forward validation per stock.

    Returns a dict in the same shape as train_per_stock so the rest of the
    pipeline (signal generation, backtesting) works without changes.
    """
    results = {}
    skipped = []

    for ticker, df in featured_data.items():
        X, y = prepare_data(df)
        min_required = train_window + test_window
        if len(X) < min_required:
            skipped.append(ticker)
            continue

        wf = walk_forward_single(X, y, model_name, train_window, test_window)

        if wf is None:
            skipped.append(ticker)
            continue

        results[ticker] = {
            "model": wf["model"],
            "scaler": wf["scaler"],
            "X_test": wf["X_test"],
            "y_test": wf["y_test"],
            "accuracy": wf["accuracy"],
            "report": wf["report"],
            "fold_metrics": wf["fold_metrics"],
            "n_folds": wf["n_folds"],
            "y_pred": wf["y_pred"],
            "y_proba": wf["y_proba"],
        }

    results["_skipped"] = skipped
    return results


def train_unified_model(
    featured_data: Dict[str, pd.DataFrame],
    test_size: float = 0.2,
    model_name: str = "RandomForest",
) -> dict:
    """Train a single model across all stocks (single split)."""
    spec = MODEL_CATALOG[model_name]
    frames = []
    skipped = []

    for ticker, df in featured_data.items():
        X, y = prepare_data(df)
        if len(X) < 50:
            skipped.append(ticker)
            continue
        combined = X.copy()
        combined["_target"] = y
        combined["_ticker"] = ticker
        combined.index = pd.MultiIndex.from_arrays(
            [pd.Series([ticker] * len(combined), name="Ticker"), combined.index],
            names=["Ticker", "Date"],
        )
        frames.append(combined)

    if not frames:
        raise ValueError("Not enough data across the universe to train a model.")

    all_data = pd.concat(frames)
    all_data = all_data.sort_index(level="Date")

    all_y = all_data["_target"]
    ticker_col = all_data["_ticker"]
    all_X = all_data.drop(columns=["_target", "_ticker"])

    n = len(all_X)
    split_idx = int(n * (1 - test_size))
    X_train = all_X.iloc[:split_idx]
    X_test = all_X.iloc[split_idx:]
    y_train = all_y.iloc[:split_idx]
    y_test = all_y.iloc[split_idx:]

    model, scaler, y_pred, _ = _fit_and_predict(spec, X_train, y_train, X_test)
    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, target_names=["DOWN", "UP"])

    test_tickers = ticker_col.iloc[split_idx:]
    per_stock_splits = {}
    for ticker in test_tickers.unique():
        mask = test_tickers == ticker
        chunk = X_test.loc[mask].copy()
        chunk.index = chunk.index.droplevel("Ticker")
        per_stock_splits[ticker] = chunk

    return {
        "model": model,
        "scaler": scaler,
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
        "accuracy": accuracy,
        "report": report,
        "per_stock_splits": per_stock_splits,
        "_skipped": skipped,
    }
