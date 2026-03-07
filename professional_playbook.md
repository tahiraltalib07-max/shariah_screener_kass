# Hidaya Quant Partners — Professional Playbook

## Executive Summary

Hidaya Quant Partners is an AI-driven quantitative trading research platform purpose-built for the Islamic finance market. The platform integrates machine learning signal generation, NLP-based sentiment analysis, multi-standard Shariah compliance screening, and institutional-grade backtesting into a single, unified research environment. It is designed to serve asset managers, family offices, Shariah advisory boards, and institutional investors seeking systematic, rules-based equity selection that adheres to Islamic financial principles.

This document provides a comprehensive technical and commercial overview of the platform's output metrics, methodology, and competitive positioning.

---

## 1. Market Opportunity

The global Islamic finance industry exceeded $4 trillion in assets in 2023 and is projected to surpass $6 trillion by 2027 (IFSB Stability Report). Shariah-compliant equity investing remains underserved by quantitative and systematic strategies. Most existing offerings rely on manual screening and discretionary portfolio construction. Hidaya Quant Partners addresses this gap by delivering:

- Automated dual-standard Shariah compliance screening (MSCI and AAOIFI)
- ML-driven alpha signal generation with sentiment overlay
- Rigorous walk-forward backtesting with realistic transaction cost modeling
- Transparent, auditable research outputs suitable for regulatory and Shariah board review

---

## 2. Signal Generation Framework

### 2.1 Directional Signals

The platform generates daily directional signals for each constituent in the investment universe:

- **BUY (1)** — the model predicts next-day positive returns with sufficient confidence.
- **SELL (0)** — the model predicts next-day negative returns or confidence falls below the actionable threshold.

Signals are generated at the close of each trading day for execution at the following open, eliminating look-ahead bias.

### 2.2 Signal Distribution Metrics

- **Buy Days (%)** / **Sell Days (%)** — the proportion of the evaluation period during which the model maintained a directional bias. A persistent skew (e.g., 70/30 buy/sell) may indicate regime sensitivity or model bias, which is surfaced for analyst review.
- **Latest Signal** — the most recent directional call and its associated confidence level, reflecting the model's current positioning.

---

## 3. Model Confidence & Position Sizing

### 3.1 Confidence Calibration

Each prediction is accompanied by a posterior probability derived from the model's `predict_proba` output. Raw probabilities are rescaled via a linear transformation:

```
scaled_confidence = max(0.0, min(1.0, (raw_probability - 0.5) * 2.0))
```

This maps the [0.5, 1.0] probability range to a [0.0, 1.0] confidence scale, providing a more intuitive and actionable measure of conviction.

### 3.2 Confidence-Scaled Position Sizing

Capital allocation is proportional to model confidence, implementing a Kelly-inspired fractional sizing approach. Higher-conviction signals receive larger allocations, while marginal signals receive minimal exposure. This mechanism:

- Reduces portfolio volatility by concentrating capital in high-conviction opportunities
- Limits drawdowns from low-confidence, noise-driven signals
- Aligns risk budget with information content

### 3.3 Average Confidence

The mean confidence across all active signals provides a portfolio-level measure of model conviction. Declining average confidence may indicate deteriorating signal quality or a regime change, serving as an early warning indicator for portfolio managers.

---

## 4. Sentiment Analysis Engine

### 4.1 Architecture

The platform employs **FinBERT** (ProsusAI/finbert), a domain-specific BERT model fine-tuned on 50,000+ financial news articles, press releases, and analyst reports. FinBERT achieves state-of-the-art performance on financial sentiment classification tasks, significantly outperforming general-purpose NLP models and lexicon-based approaches.

### 4.2 Sentiment Score

Each news headline is scored on a continuous scale from **-1.0** (strongly negative) to **+1.0** (strongly positive):

| Range | Classification | Example Trigger |
|-------|---------------|-----------------|
| +0.5 to +1.0 | Strongly Positive | Earnings beat, upgrade, strategic acquisition |
| +0.1 to +0.5 | Mildly Positive | Favorable guidance, partnership announcement |
| -0.1 to +0.1 | Neutral | Routine filing, conference attendance |
| -0.5 to -0.1 | Mildly Negative | Margin pressure, analyst concern |
| -1.0 to -0.5 | Strongly Negative | Regulatory action, fraud allegation, downgrade |

### 4.3 Sentiment-Adjusted Position Sizing

Sentiment scores are integrated into the position sizing algorithm as a multiplicative overlay:

| Sentiment Range | Adjustment | Rationale |
|----------------|------------|-----------|
| Above +0.5 | Up to +30% weight boost | Positive news reinforces quantitative signal |
| 0.0 to +0.5 | No adjustment | Neutral zone; defer to model output |
| -0.5 to 0.0 | Proportional weight reduction | Caution warranted; reduce exposure |
| Below -0.5 | Weight zeroed; BUY overridden to SELL | Material adverse event; defensive posture |

### 4.4 Data Leakage Prevention

All sentiment features are shifted by one trading day (`t-1`) before model ingestion, ensuring the model trains and predicts exclusively on information available prior to the decision point. This is a critical compliance requirement for any production deployment.

### 4.5 Daily Sentiment Aggregation

Headline-level scores are aggregated to a daily per-ticker sentiment measure, producing a time series of market sentiment that can be analyzed independently or as a model feature.

---

## 5. Model Performance Analytics

### 5.1 Directional Accuracy

The percentage of correctly classified trading days (up vs. down). Benchmark context:

| Accuracy | Interpretation |
|----------|---------------|
| 50% | Random baseline; no predictive value |
| 52–55% | Marginal edge; potentially profitable with proper sizing and cost control |
| 55–60% | Statistically significant edge in equity direction prediction |
| 60%+ | Strong predictive performance; rare in liquid, efficient markets |

### 5.2 Classification Report

A per-class performance breakdown following standard machine learning evaluation methodology:

- **Precision** — positive predictive value. Of all days the model predicted "UP," the fraction that were actually up. High precision minimizes false entry signals and unnecessary transaction costs.
- **Recall** (Sensitivity) — true positive rate. Of all actual up days, the fraction the model correctly identified. High recall minimizes missed opportunities and ensures participation in rallies.
- **F1-Score** — the harmonic mean of precision and recall, providing a balanced performance measure. Particularly valuable when class distributions are imbalanced (more up days than down, or vice versa).
- **Support** — sample size per class. Essential for assessing statistical reliability of reported metrics.

### 5.3 Feature Importance Analysis

The platform surfaces the relative contribution of each input feature to the model's decision function. For tree-based models (Random Forest, Gradient Boosting), this is measured via Gini impurity reduction. For Logistic Regression, coefficient magnitudes are reported.

This transparency is critical for:
- Model interpretability and auditability (regulatory and Shariah board requirements)
- Identifying regime-dependent feature relevance
- Diagnosing potential overfitting to non-stationary features

---

## 6. Portfolio Backtest Framework

### 6.1 Simulation Architecture

The backtester implements a coordinated multi-asset portfolio simulation with:

- Shared cash pool across all positions (not independent per-security silos)
- Daily rebalancing driven by signal changes
- Realistic transaction cost modeling (configurable, default 10 bps)
- Slippage modeling (configurable, default 5 bps)
- Hard exposure cap with proportional trim-down when aggregate positions exceed the limit

### 6.2 Cumulative Return (%)

Total portfolio return over the evaluation period, inclusive of all transaction costs and slippage. Reported as a percentage of initial capital.

### 6.3 Maximum Drawdown (%)

The largest peak-to-trough decline in portfolio value during the evaluation period. This is the primary downside risk metric and a key input for:

- Risk budgeting and capital adequacy planning
- Investor suitability assessment
- Leverage constraint calibration

Industry context: Institutional allocators typically require maximum drawdown below 15–20% for moderate-risk strategies.

### 6.4 Win Rate (%)

The proportion of round-trip trades that generated positive returns. While informative, win rate must be interpreted alongside average win size vs. average loss size (payoff ratio). A 40% win rate can be highly profitable if average wins are substantially larger than average losses.

### 6.5 Sharpe Ratio

The annualized ratio of excess return to return volatility:

```
Sharpe = (Annualized Return - Risk-Free Rate) / Annualized Volatility
```

This is the industry-standard risk-adjusted performance measure.

| Sharpe Ratio | Interpretation | Institutional Benchmark |
|-------------|---------------|------------------------|
| < 0 | Negative returns; strategy destroys value | Below minimum threshold |
| 0.0 – 0.5 | Marginal risk-adjusted returns | Below institutional standards |
| 0.5 – 1.0 | Acceptable risk-adjusted returns | Typical for long-only equity strategies |
| 1.0 – 2.0 | Strong risk-adjusted returns | Competitive with top-quartile managers |
| 2.0+ | Exceptional risk-adjusted returns | Rare; warrants scrutiny for overfitting |

### 6.6 Transaction Cost & Slippage Accounting

All performance metrics are reported net of configurable transaction costs and slippage. Total costs are disclosed separately to enable sensitivity analysis. This level of transparency is essential for institutional due diligence and prevents overstated gross-of-cost returns.

---

## 7. Capital Allocation & Exposure Management

### 7.1 Capital Allocation

Initial capital is distributed across the investment universe using equal-weight allocation, subsequently adjusted by confidence-scaled sizing on each rebalance. Allocation data is reported per security.

### 7.2 Portfolio Weight (%)

Each security's share of total invested capital, dynamically adjusted based on signal confidence and sentiment overlay.

### 7.3 Exposure Management

- **Gross Exposure** — total capital deployed as a percentage of NAV.
- **Max Exposure Cap** — a hard constraint (configurable, default 100%) preventing the portfolio from exceeding a specified investment level. When aggregate position sizing exceeds the cap, all positions are proportionally trimmed.
- **Cash Reserve** — uninvested capital, available for new opportunities or as a risk buffer during periods of low model conviction.

### 7.4 Exposure Time Series

The platform generates a time series of cash vs. invested capital and portfolio exposure percentage, enabling visualization of the strategy's market participation over time. Periods of high cash indicate the model lacked conviction, which can be correlated with market regime analysis.

---

## 8. Composite Score & Trade Recommendation

### 8.1 Composite Score Methodology

The platform produces a per-security and portfolio-level composite recommendation score (0–100) by blending four orthogonal factors:

| Factor | Weight | Data Source | Rationale |
|--------|--------|-------------|-----------|
| Model Confidence | 35% | ML prediction probability | Primary alpha signal strength |
| Backtest Momentum | 25% | Historical simulation return | Empirical validation of signal profitability |
| News Sentiment | 20% | FinBERT NLP scores | Qualitative information not captured by price features |
| Win Rate | 20% | Historical trade outcomes | Consistency and reliability of the signal |

### 8.2 Recommendation Verdicts

| Composite Score | Verdict | Suggested Action |
|----------------|---------|-----------------|
| 65–100% | **Strong Buy** | High conviction across all dimensions; full position sizing |
| 55–65% | **Buy** | Favorable on balance; standard position sizing |
| 45–55% | **Hold** | Mixed signals; maintain existing positions, avoid new entry |
| 35–45% | **Sell** | Unfavorable balance; reduce or exit positions |
| 0–35% | **Strong Sell** | Significant deterioration across multiple dimensions; immediate exit |

---

## 9. Shariah Compliance Framework

### 9.1 Dual-Standard Screening

The platform implements two globally recognized Shariah screening methodologies, selectable by the user:

#### MSCI Islamic Index Series

The industry-standard methodology used by MSCI for its Islamic Index family, which serves as the benchmark for approximately $70 billion in Shariah-compliant assets.

- **Denominator**: Total Assets (book value)
- **Financial Ratio Thresholds**:

| Ratio | Threshold | Screening Objective |
|-------|-----------|-------------------|
| Total Debt / Total Assets | < 33.33% | Limits reliance on interest-bearing (riba) financing |
| Cash & Interest-Bearing Securities / Total Assets | < 33.33% | Limits exposure to interest-generating deposits |
| Accounts Receivable / Total Assets | < 49.0% | Limits potential gharar (uncertainty) in revenue composition |

#### AAOIFI Shariah Standard No. 21

The standard promulgated by the Accounting and Auditing Organization for Islamic Financial Institutions, widely adopted across the GCC, Southeast Asia, and by Shariah advisory boards globally.

- **Denominator**: Market Capitalization (reflects fair market value, not book value)
- **Financial Ratio Thresholds**:

| Ratio | Threshold | Screening Objective |
|-------|-----------|-------------------|
| Total Debt / Market Cap | < 30% | Stricter leverage constraint vs. MSCI |
| Cash & Interest-Bearing Securities / Market Cap | < 30% | Stricter liquidity purity constraint |
| Accounts Receivable / Market Cap | < 30% | Stricter receivables purity constraint |

- **Extended Business Activity Screen**: AAOIFI additionally excludes hotels, restaurants, media, cinema, and music industries.

### 9.2 Business Activity Screen (Qualitative)

Both standards exclude companies with primary business activities in:

- Conventional banking, insurance, and financial services (riba-based)
- Alcohol production and distribution
- Tobacco manufacturing
- Gambling and casino operations
- Weapons and defense manufacturing
- Pork-related products
- Adult entertainment

Companies failing the business activity screen receive an automatic Non-Compliant designation regardless of financial ratios.

### 9.3 Financial Ratio Screen (Quantitative)

For companies passing the business activity screen, three financial ratios are computed from the most recent annual filing data (sourced via yfinance from SEC/exchange filings). Each ratio is displayed with its value, threshold, and pass/fail status, along with a visual progress indicator.

### 9.4 Compliance Score & Verdict

A continuous compliance score (0–100) is computed based on the distance of each ratio from its threshold:

| Score Range | Verdict | Institutional Interpretation |
|-------------|---------|------------------------------|
| 80–100 | **Compliant** | Comfortably within all thresholds; eligible for inclusion |
| 60–80 | **Marginally Compliant** | Within thresholds but approaching limits; monitor quarterly |
| 40–60 | **Questionable** | One or more ratios at or above threshold; requires Shariah board review |
| 0–40 | **Non-Compliant** | Fails screening; ineligible for Shariah-compliant portfolios |

---

## 10. Research Pipeline & Model Comparison

### 10.1 Multi-Model Tournament

The research pipeline simultaneously trains, validates, and backtests all three models in the catalog:

| Model | Algorithm Class | Key Characteristics |
|-------|----------------|-------------------|
| **Random Forest** | Bagged ensemble of decision trees | Robust to overfitting; handles non-linear relationships; provides feature importance |
| **Gradient Boosting** | Sequential boosted decision trees | Higher potential accuracy; captures complex interactions; requires careful regularization |
| **Logistic Regression** | Generalized linear model | Highly interpretable; fast training; requires feature scaling; provides coefficient analysis |

### 10.2 Leaderboard

Models are ranked by Sharpe Ratio (primary), with secondary metrics displayed for comprehensive evaluation:

- Accuracy (%), Return (%), Max Drawdown (%), Win Rate (%), Sharpe Ratio, Trade Count, Total Costs

The leaderboard enables rapid identification of the optimal model for the given universe, timeframe, and market regime.

### 10.3 Walk-Forward Validation

The platform implements anchored walk-forward validation to mitigate overfitting and provide realistic out-of-sample performance estimates:

- **Training Window**: Default 252 trading days (1 year); configurable
- **Test Window**: Default 63 trading days (1 quarter); configurable
- **Step Size**: Equal to the test window (non-overlapping out-of-sample periods)
- **Process**: The training window slides forward, and the model is retrained on each new window before generating predictions on the subsequent test window

This methodology ensures that:
1. The model is never evaluated on data it has seen during training
2. Performance reflects the model's ability to adapt to evolving market conditions
3. Fold-by-fold accuracy decomposition reveals temporal stability or decay of the signal

### 10.4 Fold-Level Analytics

Each fold's accuracy is reported individually, enabling analysis of signal consistency across market regimes. A stable fold accuracy series suggests a robust, regime-agnostic signal. Declining fold accuracy may indicate concept drift or structural market changes that require model retraining or feature engineering adjustments.

---

## 11. Visualization Suite

| Chart | Purpose | Key Interpretation |
|-------|---------|--------------------|
| **Buy/Sell Signal Overlay** | Price chart with directional markers sized by confidence | Visual assessment of signal timing and conviction |
| **Portfolio Value** | NAV time series | Growth trajectory and volatility profile |
| **Drawdown** | Peak-to-trough decline time series | Severity and duration of loss periods |
| **Strategy vs. Buy & Hold** | Comparative cumulative return | Value-add of the systematic strategy over passive allocation |
| **Cash vs. Invested** | Capital deployment over time | Market participation and cash drag analysis |
| **Exposure (%)** | Portfolio leverage utilization | Risk budget consumption and headroom |
| **Cumulative Returns Comparison** | Multi-model overlay | Visual model selection and regime analysis |
| **Walk-Forward Fold Accuracy** | Bar chart of per-fold accuracy | Signal stability and temporal robustness |

---

## 12. Technical Glossary

| Term | Definition |
|------|-----------|
| **Alpha** | Returns attributable to the strategy's skill, above the market benchmark |
| **Backtest** | Historical simulation of a trading strategy using past market data |
| **Composite Score** | Weighted blend of confidence, momentum, sentiment, and win rate (0–100) |
| **Confidence** | Model posterior probability rescaled to [0, 1]; drives position sizing |
| **Cumulative Return** | Total percentage gain or loss over the evaluation period |
| **Drawdown** | Peak-to-trough portfolio decline; measures downside risk |
| **Exposure** | Fraction of total capital currently deployed in positions |
| **F1-Score** | Harmonic mean of precision and recall; balanced classification metric |
| **Feature Importance** | Relative contribution of each input variable to model predictions |
| **Fold** | A single train/test partition in walk-forward validation |
| **Max Drawdown** | The largest drawdown observed during the evaluation period |
| **Precision** | Positive predictive value; fraction of positive predictions that were correct |
| **Recall** | Sensitivity; fraction of actual positives correctly identified |
| **Sentiment Score** | FinBERT-derived polarity measure [-1.0, +1.0] |
| **Sharpe Ratio** | Annualized excess return per unit of volatility |
| **Shariah Compliant** | Passes both qualitative (business activity) and quantitative (financial ratio) screens |
| **Signal** | Directional recommendation: BUY (1) or SELL (0) |
| **Slippage** | Execution cost from adverse price movement between signal and fill |
| **Walk-Forward** | Rolling out-of-sample validation methodology |
| **Win Rate** | Fraction of completed trades that generated positive returns |

---

## 13. Risk Disclosures

1. **Backtested performance is hypothetical.** It does not represent actual trading and may not reflect the impact of material economic and market factors on decision-making. Past simulated performance is not indicative of future results.

2. **Model risk.** Machine learning models may degrade in performance due to concept drift, regime changes, or structural breaks in the underlying data-generating process. Continuous monitoring and periodic retraining are required.

3. **Data limitations.** News sentiment is derived from publicly available headlines via yfinance; coverage may be incomplete, lagged, or biased toward large-cap equities. Shariah compliance screening uses the most recent annual filing data, which may not reflect intra-year changes.

4. **Execution assumptions.** Backtests assume instantaneous execution at close prices with configurable but fixed transaction costs and slippage. Real-world execution may differ materially due to liquidity constraints, market impact, and timing delays.

5. **Shariah screening is indicative.** The platform provides rule-based screening for research purposes. Final Shariah compliance determination should be made by a qualified Shariah supervisory board in accordance with the applicable regulatory framework.

---

*Hidaya Quant Partners is a product of KASS Ventures. This document is intended for qualified investors and institutional counterparties. It does not constitute an offer to sell or a solicitation of an offer to buy any securities.*
