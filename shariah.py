import yfinance as yf
import pandas as pd
import numpy as np
import time
from typing import Dict, List, Tuple

PROHIBITED_INDUSTRIES = [
    "banks", "diversified banks", "regional banks", "credit services",
    "insurance", "life insurance", "property & casualty insurance",
    "reinsurance", "insurance brokers", "financial conglomerates",
    "asset management", "capital markets",
    "tobacco", "beverages - wineries & distilleries",
    "beverages - brewers", "gambling", "casinos", "resorts & casinos",
    "aerospace & defense", "entertainment", "adult entertainment",
]

PROHIBITED_SECTORS = [
    "financial services",
]

MIXED_ACTIVITY_INDUSTRIES = [
    "discount stores", "grocery stores", "department stores",
    "hypermarkets & super centers", "food distribution",
    "warehouse clubs", "convenience stores", "general merchandise stores",
    "supermarkets", "consumer staples distribution & retail",
]

MIXED_ACTIVITY_SECTORS = []

AAOIFI_EXTRA_PROHIBITED_INDUSTRIES = [
    "hotels", "restaurants", "media", "cinema", "music",
]

STANDARDS = {
    "MSCI": {
        "name": "MSCI Islamic Index Series",
        "denominator": "total_assets",
        "thresholds": {
            "debt": 33.33,
            "cash": 33.33,
            "receivables": 49.0,
        },
        "labels": {
            "debt": "Debt / Total Assets",
            "cash": "Cash & Securities / Total Assets",
            "receivables": "Receivables / Total Assets",
        },
        "non_compliant_revenue": 5.0,
        "extra_prohibited": [],
        "description": (
            "MSCI Islamic Index Series methodology. Uses total assets as denominator. "
            "Debt, cash, and receivables ratios must be below thresholds."
        ),
    },
    "AAOIFI": {
        "name": "AAOIFI Shariah Standards",
        "denominator": "market_cap",
        "thresholds": {
            "debt": 30.0,
            "cash": 30.0,
            "receivables": 30.0,
        },
        "labels": {
            "debt": "Debt / Market Cap",
            "cash": "Cash & Securities / Market Cap",
            "receivables": "Receivables / Market Cap",
        },
        "non_compliant_revenue": 5.0,
        "extra_prohibited": AAOIFI_EXTRA_PROHIBITED_INDUSTRIES,
        "description": (
            "AAOIFI Shariah Standards. Uses market capitalization as denominator. "
            "Stricter thresholds (30%) and broader prohibited industries."
        ),
    },
}


def _safe_get(data: dict, keys: list, default=0):
    for k in keys:
        if k in data and data[k] is not None and not (isinstance(data[k], float) and np.isnan(data[k])):
            return data[k]
    return default


def _get_bs_value(bs: pd.DataFrame, keys: list, default=0.0):
    if bs is None or bs.empty:
        return default
    for k in keys:
        if k in bs.index:
            try:
                val = bs.loc[k]
                if isinstance(val, pd.DataFrame):
                    val = val.iloc[0, 0]
                elif isinstance(val, pd.Series):
                    val = val.iloc[0]
                if pd.notna(val):
                    return float(val)
            except (IndexError, TypeError, ValueError):
                continue
    return default


def screen_business_activity(info: dict, standard: str = "MSCI") -> Tuple[bool, str, List[str], bool]:
    sector = (info.get("sector") or "").lower().strip()
    industry = (info.get("industry") or "").lower().strip()
    flags = []
    is_mixed = False

    for prohibited in PROHIBITED_SECTORS:
        if prohibited in sector:
            flags.append(f"Prohibited sector: {info.get('sector', 'Unknown')}")

    for prohibited in PROHIBITED_INDUSTRIES:
        if prohibited in industry:
            flags.append(f"Prohibited industry: {info.get('industry', 'Unknown')}")

    extra = STANDARDS.get(standard, STANDARDS["MSCI"]).get("extra_prohibited", [])
    for prohibited in extra:
        if prohibited in industry:
            flags.append(f"Prohibited industry ({standard}): {info.get('industry', 'Unknown')}")

    if len(flags) == 0:
        for mixed_ind in MIXED_ACTIVITY_INDUSTRIES:
            if mixed_ind in industry:
                is_mixed = True
                flags.append(
                    f"Mixed-activity industry: {info.get('industry', 'Unknown')} — "
                    "typically sells alcohol, tobacco, and/or non-halal meat products. "
                    "Revenue from prohibited items likely exceeds 5% threshold."
                )
                break
        if not is_mixed:
            for mixed_sec in MIXED_ACTIVITY_SECTORS:
                if mixed_sec in sector:
                    is_mixed = True
                    flags.append(
                        f"Cautionary sector: {info.get('sector', 'Unknown')} — "
                        "companies in this sector may derive revenue from "
                        "selling prohibited products (alcohol, tobacco, pork)."
                    )
                    break

    prohibited_flags = [f for f in flags if "Prohibited" in f]
    compliant = len(prohibited_flags) == 0 and not is_mixed

    if prohibited_flags:
        detail = "; ".join(flags)
    elif is_mixed:
        detail = "; ".join(flags)
    else:
        detail = "No prohibited business activities detected"

    return compliant, detail, flags, is_mixed


def screen_financial_ratios(info: dict, bs: pd.DataFrame, standard: str = "MSCI") -> Dict:
    std = STANDARDS.get(standard, STANDARDS["MSCI"])

    total_debt = _safe_get(info, ["totalDebt"], 0)
    if total_debt == 0:
        total_debt = _get_bs_value(bs, ["Total Debt", "Net Debt", "Long Term Debt"], 0)

    total_cash = _get_bs_value(
        bs,
        ["Cash Cash Equivalents And Short Term Investments",
         "Cash And Cash Equivalents", "Cash Financial"],
        0,
    )
    if total_cash == 0:
        total_cash = _safe_get(info, ["totalCash"], 0)

    receivables = _get_bs_value(
        bs,
        ["Receivables", "Accounts Receivable", "Other Receivables"],
        0,
    )

    if std["denominator"] == "market_cap":
        denominator = _safe_get(info, ["marketCap"], 0)
        denom_label = "Market Cap"
        if denominator <= 0:
            denominator = _safe_get(info, ["enterpriseValue"], 0)
        if denominator <= 0:
            return {
                "available": False,
                "error": "Market capitalization not available",
                "ratios": {},
                "flags": [],
                "denominator_type": "market_cap",
            }
    else:
        denominator = _safe_get(info, ["totalAssets"], 0)
        denom_label = "Total Assets"
        if denominator == 0:
            denominator = _get_bs_value(bs, ["Total Assets"], 0)
        if denominator <= 0:
            return {
                "available": False,
                "error": "Total assets not available",
                "ratios": {},
                "flags": [],
                "denominator_type": "total_assets",
            }

    debt_ratio = (total_debt / denominator) * 100
    cash_ratio = (total_cash / denominator) * 100
    recv_ratio = (receivables / denominator) * 100

    thresholds = std["thresholds"]
    labels = std["labels"]
    flags = []

    if debt_ratio >= thresholds["debt"]:
        flags.append(f"{labels['debt']} {debt_ratio:.1f}% >= {thresholds['debt']}%")
    if cash_ratio >= thresholds["cash"]:
        flags.append(f"{labels['cash']} {cash_ratio:.1f}% >= {thresholds['cash']}%")
    if recv_ratio >= thresholds["receivables"]:
        flags.append(f"{labels['receivables']} {recv_ratio:.1f}% >= {thresholds['receivables']}%")

    return {
        "available": True,
        "ratios": {
            labels["debt"]: debt_ratio,
            labels["cash"]: cash_ratio,
            labels["receivables"]: recv_ratio,
        },
        "thresholds": {
            labels["debt"]: thresholds["debt"],
            labels["cash"]: thresholds["cash"],
            labels["receivables"]: thresholds["receivables"],
        },
        "raw": {
            "total_debt": total_debt,
            "denominator": denominator,
            "denominator_label": denom_label,
            "total_cash": total_cash,
            "receivables": receivables,
        },
        "flags": flags,
        "denominator_type": std["denominator"],
    }


def compute_compliance_score(
    activity_compliant: bool, ratio_result: Dict, standard: str = "MSCI", is_mixed: bool = False
) -> Tuple[float, str]:
    if not activity_compliant and not is_mixed:
        return 0.0, "Non-Compliant"

    if not ratio_result.get("available", False):
        if is_mixed:
            return 20.0, "Non-Compliant"
        return 50.0, "Insufficient Data"

    std = STANDARDS.get(standard, STANDARDS["MSCI"])
    thresholds = std["thresholds"]
    labels = std["labels"]
    ratios = ratio_result["ratios"]

    score = 100.0

    if is_mixed:
        score -= 50.0

    debt_pct = ratios.get(labels["debt"], 0)
    cash_pct = ratios.get(labels["cash"], 0)
    recv_pct = ratios.get(labels["receivables"], 0)

    t_debt = thresholds["debt"]
    t_cash = thresholds["cash"]
    t_recv = thresholds["receivables"]

    if debt_pct >= t_debt:
        overshoot = min((debt_pct - t_debt) / t_debt, 1.0)
        score -= 40 * (0.5 + 0.5 * overshoot)
    else:
        score -= max(0, (debt_pct / t_debt) * 10)

    if cash_pct >= t_cash:
        overshoot = min((cash_pct - t_cash) / t_cash, 1.0)
        score -= 30 * (0.5 + 0.5 * overshoot)
    else:
        score -= max(0, (cash_pct / t_cash) * 5)

    if recv_pct >= t_recv:
        overshoot = min((recv_pct - t_recv) / t_recv, 1.0)
        score -= 30 * (0.5 + 0.5 * overshoot)
    else:
        score -= max(0, (recv_pct / t_recv) * 5)

    score = max(0.0, min(100.0, score))

    if is_mixed:
        verdict = "Non-Compliant"
        score = min(score, 35.0)
    elif score >= 80:
        verdict = "Compliant"
    elif score >= 60:
        verdict = "Marginally Compliant"
    elif score >= 40:
        verdict = "Questionable (Consult Islamic Scholar)"
    else:
        verdict = "Non-Compliant"

    return round(score, 1), verdict


def _fetch_ticker_data(symbol: str, max_retries: int = 3):
    for attempt in range(max_retries):
        try:
            tk = yf.Ticker(symbol)
            info = tk.info or {}
            if not info or info.get("trailingPegRatio") is None and len(info) < 5:
                bs = pd.DataFrame()
                try:
                    bs = tk.balance_sheet
                except Exception:
                    pass
                if not info and bs.empty:
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt * 1.5)
                        continue
                return info, bs
            bs = pd.DataFrame()
            try:
                bs = tk.balance_sheet
            except Exception:
                pass
            return info, bs
        except Exception as e:
            err_str = str(e).lower()
            if "rate" in err_str or "too many" in err_str or "429" in err_str:
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt * 2)
                    continue
            return {}, pd.DataFrame()
    return {}, pd.DataFrame()


def assess_shariah_compliance(tickers: List[str], standard: str = "MSCI") -> Dict[str, Dict]:
    std = STANDARDS.get(standard, STANDARDS["MSCI"])
    results = {}
    for i, symbol in enumerate(tickers):
        try:
            info, bs = _fetch_ticker_data(symbol)

            if not info:
                results[symbol] = {
                    "score": 0,
                    "verdict": "Error",
                    "activity": {"compliant": False, "detail": "Failed to fetch data", "flags": []},
                    "financials": {"available": False, "error": "Failed to fetch data", "ratios": {}, "flags": [], "denominator_type": std["denominator"]},
                    "sector": "Unknown",
                    "industry": "Unknown",
                    "standard": standard,
                }
                continue

            activity_ok, activity_detail, activity_flags, is_mixed = screen_business_activity(info, standard)
            ratio_result = screen_financial_ratios(info, bs, standard)
            score, verdict = compute_compliance_score(activity_ok, ratio_result, standard, is_mixed=is_mixed)

            results[symbol] = {
                "score": score,
                "verdict": verdict,
                "activity": {
                    "compliant": activity_ok,
                    "detail": activity_detail,
                    "flags": activity_flags,
                    "is_mixed": is_mixed,
                },
                "financials": ratio_result,
                "sector": info.get("sector", "Unknown"),
                "industry": info.get("industry", "Unknown"),
                "standard": standard,
            }
        except Exception:
            results[symbol] = {
                "score": 0,
                "verdict": "Error",
                "activity": {"compliant": False, "detail": "Failed to fetch data", "flags": []},
                "financials": {"available": False, "error": "Failed to fetch data", "ratios": {}, "flags": [], "denominator_type": std["denominator"]},
                "sector": "Unknown",
                "industry": "Unknown",
                "standard": standard,
            }

        if (i + 1) < len(tickers):
            time.sleep(1.0)

    return results
