# Hidaya Quant Partners — The Playbook

Welcome! This guide explains every number, chart, and term you'll see in the Hidaya Quant Partners research engine. It's written so you can understand it, remember it, and teach it to someone else.

---

## The Big Picture

This engine looks at stocks (pieces of companies you can buy), downloads their price history, reads the news about them, and uses machine learning (a computer that learns patterns from data) to predict whether each stock will go **up** or **down** in the future. Then it pretends to trade based on those guesses and shows you how it would have done.

Think of it like a sports analyst who studies every game a team has played, reads the news, and then predicts who will win tomorrow — except this analyst is a computer, and the "games" are stock prices.

---

## Part 1: Signals

### What is a Signal?

A signal is the engine's recommendation for a stock on a given day. There are only two:

- **BUY** — the engine thinks the stock price will go up tomorrow, so it suggests buying.
- **SELL** — the engine thinks the stock price will go down tomorrow, so it suggests selling (or not buying).

### Buy Days % / Sell Days %

Out of all the days the engine looked at, what percentage of those days did it say BUY vs SELL?

Example: If Buy Days is 60% and Sell Days is 40%, that means the engine said "buy" on 6 out of every 10 days.

### Latest Signal

The most recent recommendation. "BUY (72% conf)" means the engine's latest call is to buy, and it's 72% sure about it.

---

## Part 2: Model Confidence

### What is Confidence?

When the engine makes a prediction (BUY or SELL), it also tells you how sure it is. This is called **confidence**, and it's shown as a percentage from 0% to 100%.

- **High confidence (70%+)** — the engine is pretty sure about its prediction.
- **Medium confidence (50–70%)** — the engine leans one way but isn't very certain.
- **Low confidence (below 50%)** — the engine is basically guessing.

### How Confidence Affects Trading

The engine doesn't put the same amount of money into every trade. If it's very confident, it invests more. If it's not confident, it invests less. This is called **confidence-scaled position sizing** — a fancy way of saying "bet bigger when you're more sure."

### Average Confidence

The average of all the confidence scores across every day. If average confidence is 65%, the engine was moderately sure about most of its calls.

---

## Part 3: Sentiment Score

### What is Sentiment?

Sentiment means "feeling" or "mood." The engine reads news headlines about each stock and figures out whether the news sounds positive, negative, or neutral.

It uses a specialized AI called **FinBERT** (a computer brain trained specifically to understand financial news) to score each headline.

### The Sentiment Score

This is a number from **-1.0 to +1.0**:

- **+1.0** — extremely positive news ("Company smashes earnings records!")
- **0.0** — neutral news ("Company holds annual meeting")
- **-1.0** — extremely negative news ("Company faces massive fraud charges!")

### How Sentiment Affects Trading

- **Positive sentiment (above +0.5)**: The engine gets a confidence boost — it invests up to 30% more than it normally would.
- **Mildly negative sentiment (-0.5 to 0)**: The engine gets cautious and reduces how much it invests.
- **Strongly negative sentiment (below -0.5)**: The engine overrides BUY signals and forces a SELL. Even if the math says "buy," really bad news makes it back off entirely.

### Daily Sentiment Score

The average sentiment across all news headlines for a stock on a given day. You can see these in the "Daily Signals" tab of the news section.

---

## Part 4: Model Performance Metrics

### Accuracy

Out of all the predictions the engine made, what percentage were correct?

- **60% accuracy** — the engine got it right 6 out of 10 times.
- **50% accuracy** — no better than flipping a coin.
- **Above 55%** — generally considered useful in stock prediction (it's a hard problem!).

### Classification Report

This is a detailed scorecard that breaks down how well the engine predicted each outcome (UP vs DOWN). It has four columns:

- **Precision** — when the engine said "UP," how often was it actually right? High precision means fewer false alarms.
- **Recall** — out of all the days the stock actually went up, how many did the engine correctly catch? High recall means it didn't miss many opportunities.
- **F1-Score** — a single number that combines precision and recall. Think of it as an overall grade (0 to 1, higher is better). It balances "don't cry wolf" (precision) with "don't miss the real thing" (recall).
- **Support** — how many days fell into each category. This just tells you the sample size.

### Feature Importance

The engine uses about 17 different clues (called "features") to make its predictions — things like how fast the price has been moving, how volatile the stock is, what the news sentiment is, etc.

The **feature importance chart** shows which clues the engine relied on the most. A tall bar means that feature was very influential in the engine's decisions. This helps you understand *why* the engine makes the calls it does.

---

## Part 5: Portfolio Backtest Results

A **backtest** is a "what if" simulation. The engine pretends it started with a certain amount of money (say $10,000) in the past and traded according to its signals. Then it measures how that pretend portfolio would have performed.

### Cumulative Return (%)

How much total profit (or loss) the portfolio made, as a percentage.

- **+15%** means $10,000 grew to $11,500.
- **-5%** means $10,000 shrunk to $9,500.

### Max Drawdown (%)

The biggest drop from a peak to a bottom during the simulation. This measures the worst-case pain you would have experienced.

- **-10% drawdown** means at some point, the portfolio fell 10% from its highest value before recovering.
- Lower drawdown is better — it means the ride was smoother.

Think of it like a roller coaster. Cumulative return tells you where you ended up. Drawdown tells you how scary the biggest drop was along the way.

### Win Rate (%)

Out of all completed trades, what percentage made money?

- **60% win rate** — 6 out of 10 trades were profitable.
- A win rate above 50% is generally good, but it's not the whole picture — you also need to know how *much* each winning trade made vs how *much* each losing trade lost.

### Sharpe Ratio

This is arguably the most important number in the whole report. It measures **return relative to risk**.

- It answers: "For every unit of risk I took, how much return did I get?"
- **Above 1.0** — good. You're being rewarded nicely for the risk you're taking.
- **Above 2.0** — very good. Strong returns with relatively low volatility.
- **Below 0** — bad. You're losing money.
- **Around 0 to 0.5** — mediocre. The returns aren't really worth the risk.

Simple analogy: Imagine two students both scored 90% on a test. But one studied for 2 hours and the other studied for 20 hours. The first student has a much better "Sharpe ratio" — same result, less effort (risk). In investing, Sharpe ratio tells you who's getting the best results for the least amount of stress.

### Total Trades

How many buy and sell transactions the engine executed during the simulation.

### Total Transaction Costs

Every trade has a small fee (like a toll booth). This number shows the total fees paid across all trades. Too many trades can eat into your profits through these costs.

---

## Part 6: Capital Allocation & Exposure

### Allocated Capital ($)

How much money was assigned to each stock at the start. The engine splits your total capital across all the stocks you selected.

### Weight (%)

What percentage of the total portfolio each stock represents.

Example: If you have $10,000 and AAPL gets $3,333, its weight is 33.3%.

### Portfolio Exposure (%)

How much of your total capital is actually invested at any given time, as opposed to sitting as cash.

- **100% exposure** — all your money is invested.
- **50% exposure** — half your money is invested, half is cash.
- **Max Exposure** — the ceiling you set in the sidebar. The engine will never invest more than this percentage, even if it's confident about every stock.

### Cash vs Invested Chart

This chart shows two lines over time:
- **Cash** (blue) — money sitting on the sidelines.
- **Invested** (orange) — money actively in the market.

When the engine sees lots of BUY signals, invested goes up and cash goes down. When it sees SELL signals, it pulls money out and cash goes up.

---

## Part 7: Trade Recommendation Summary

This section at the bottom gives you a final verdict for each stock and the overall portfolio.

### Composite Score (%)

A blended score from 0 to 100 that combines four factors:

| Factor | Weight | What It Measures |
|--------|--------|-----------------|
| Model Confidence | 35% | How sure the engine is about its predictions |
| Backtest Momentum | 25% | How well the stock performed in the simulation |
| News Sentiment | 20% | Whether recent news is positive or negative |
| Win Rate | 20% | How often trades on this stock were profitable |

### Verdict

Based on the composite score:

| Score Range | Verdict | What It Means |
|-------------|---------|---------------|
| 65% and above | **Strong Buy** | Everything looks great — high confidence, good returns, positive news |
| 55% to 65% | **Buy** | Most signals are positive |
| 45% to 55% | **Hold** | Mixed signals — not clearly good or bad |
| 35% to 45% | **Sell** | More negative than positive |
| Below 35% | **Strong Sell** | Multiple red flags — low confidence, poor returns, bad news |

---

## Part 8: Shariah Compliance Assessment

This section checks whether each stock meets Islamic investing guidelines. You can choose between two standards:

### MSCI Islamic Index Series

- Used by major global index providers.
- Compares financial ratios against **total assets** (everything a company owns).
- Thresholds:
  - Debt / Total Assets must be below 33.33%
  - Cash & Interest-Bearing Securities / Total Assets must be below 33.33%
  - Receivables / Total Assets must be below 49%

### AAOIFI Shariah Standard No. 21

- Set by the Accounting and Auditing Organization for Islamic Financial Institutions.
- Compares financial ratios against **market capitalization** (the total value of all the company's shares).
- Stricter thresholds:
  - Debt / Market Cap must be below 30%
  - Cash & Interest-Bearing Securities / Market Cap must be below 30%
  - Receivables / Market Cap must be below 30%
- Also screens out more industries (hotels, restaurants, media, cinema, music).

### Business Activity Screen

Checks what the company actually does. Companies involved in alcohol, tobacco, gambling, weapons, pork, adult entertainment, or conventional banking/insurance are automatically flagged as **Non-Compliant** regardless of their financial numbers.

### Financial Ratio Screen

Checks the company's balance sheet. The idea: a Shariah-compliant company should not carry too much debt, hold too much cash in interest-bearing accounts, or have too many receivables (money owed to them, which can involve interest).

Each ratio gets a progress bar showing how close the company is to the threshold. Green means it passes; red means it fails.

### Compliance Score and Verdict

| Score Range | Verdict | Meaning |
|-------------|---------|---------|
| 80% and above | **Compliant** | Passes all screens comfortably |
| 60% to 80% | **Marginally Compliant** | Passes but is close to the limits |
| 40% to 60% | **Questionable** | Fails one or more screens |
| Below 40% | **Non-Compliant** | Fails significantly or is in a prohibited industry |

---

## Part 9: Research Pipeline & Leaderboard

When you click "Run Research Pipeline," the engine trains **all three models** (Random Forest, Gradient Boosting, Logistic Regression) and races them against each other.

### The Models (in Plain English)

- **Random Forest** — imagine asking 100 different people to each make a prediction using slightly different information. Then you go with the majority vote. That's Random Forest — a "forest" of decision-makers.
- **Gradient Boosting** — imagine a student who takes a test, checks which questions they got wrong, studies those topics harder, takes the test again, and repeats. Each round focuses on fixing previous mistakes.
- **Logistic Regression** — the simplest of the three. It draws a straight line to separate "UP days" from "DOWN days" based on the features. Simple but fast and sometimes surprisingly effective.

### Leaderboard

A table ranking all models by their Sharpe Ratio (best risk-adjusted returns at the top). It also shows each model's accuracy, return, drawdown, win rate, number of trades, and costs so you can compare them side by side.

### Walk-Forward Validation

Instead of training on the first 80% of data and testing on the last 20% (which can be misleading), walk-forward validation slides a window through time:

1. Train on the first year of data.
2. Test on the next 3 months.
3. Slide forward — now train on months 4–15, test on months 16–18.
4. Repeat until you've gone through all the data.

This is more realistic because it mimics how you'd actually use the engine — always training on the past and predicting the future, never peeking ahead.

### Fold

Each train-then-test window is called a "fold." If you have 5 years of data with a 1-year training window and 3-month test window, you'll get roughly 16 folds. The engine shows you the accuracy for each fold so you can see if performance is consistent or if it only worked during certain time periods.

---

## Part 10: Charts Explained

### Buy/Sell Signal Chart
Shows the stock's price over time with colored markers:
- **Green triangles pointing up** = BUY signals
- **Red triangles pointing down** = SELL signals
- Bigger markers = higher confidence

### Portfolio Value Chart
A line showing how your total portfolio value changed over time. Ideally, this line goes up and to the right.

### Drawdown Chart
Shows how far the portfolio has fallen from its peak at any point in time. The deeper the dip, the worse the temporary loss. You want this chart to be as shallow as possible.

### Strategy vs Buy & Hold
Compares the engine's trading strategy against simply buying and holding the stocks. If the strategy line is above the buy & hold line, the engine added value. If it's below, you would have been better off just holding.

### Cumulative Returns Comparison (Research Pipeline)
When comparing multiple models, this chart shows all their cumulative returns on the same graph so you can visually see which model performed best.

---

## Quick Reference Card

| Term | One-Line Explanation |
|------|---------------------|
| Signal | BUY or SELL recommendation for a stock on a given day |
| Confidence | How sure the engine is about its prediction (0–100%) |
| Sentiment Score | How positive or negative the news is (-1.0 to +1.0) |
| Accuracy | Percentage of correct predictions |
| Sharpe Ratio | Return divided by risk — higher is better |
| Max Drawdown | Biggest peak-to-bottom drop — lower (closer to 0) is better |
| Win Rate | Percentage of trades that made money |
| Cumulative Return | Total profit or loss as a percentage |
| Exposure | How much of your money is actually invested vs sitting as cash |
| Composite Score | Blended rating combining confidence, momentum, sentiment, and win rate |
| Shariah Compliant | Passes both business activity and financial ratio screens |
| Walk-Forward | A realistic way to test the engine by sliding through time |
| Feature Importance | Which data points the engine relies on most for predictions |
| Backtest | A "what if" simulation using historical data |

---

*Remember: This is a research and educational tool. Past performance in a backtest does not guarantee future results. Always do your own research and consult qualified advisors before making real investment decisions.*
