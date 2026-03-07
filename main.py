import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np

from data_loader import download_universe_data
from features import add_features_universe
from model import (
    train_per_stock, train_unified_model, walk_forward_per_stock,
    FEATURE_COLUMNS, MODEL_CATALOG,
)
from strategy import generate_signals_universe
from backtest import run_portfolio_backtest
from research import run_research_pipeline, build_leaderboard
from news_loader import (
    fetch_universe_news, build_news_sentiment_df, aggregate_daily_sentiment,
    build_daily_sentiment,
)
from shariah import assess_shariah_compliance, STANDARDS as SHARIAH_STANDARDS
from picks import rank_picks

COLORS = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
    "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
]


def parse_classification_report(report_text: str):
    lines = report_text.strip().split("\n")
    rows = []
    for line in lines:
        parts = line.split()
        if len(parts) == 5:
            try:
                label = parts[0]
                precision, recall, f1, support = (
                    float(parts[1]), float(parts[2]), float(parts[3]), int(parts[4])
                )
                rows.append({
                    "Class": label,
                    "Precision": precision,
                    "Recall": recall,
                    "F1-Score": f1,
                    "Support": support,
                })
            except ValueError:
                continue
        elif len(parts) == 6 and parts[0] in ("macro", "weighted"):
            try:
                label = f"{parts[0]} {parts[1]}"
                precision, recall, f1, support = (
                    float(parts[2]), float(parts[3]), float(parts[4]), int(parts[5])
                )
                rows.append({
                    "Class": label,
                    "Precision": precision,
                    "Recall": recall,
                    "F1-Score": f1,
                    "Support": support,
                })
            except ValueError:
                continue
    if not rows:
        return None
    df = pd.DataFrame(rows).set_index("Class")
    return df


def render_classification_report(report_text: str):
    df = parse_classification_report(report_text)
    if df is not None:
        st.dataframe(
            df.style.format({
                "Precision": "{:.2f}",
                "Recall": "{:.2f}",
                "F1-Score": "{:.2f}",
                "Support": "{:,.0f}",
            }).background_gradient(subset=["F1-Score"], cmap="RdYlGn", vmin=0, vmax=1),
            width="stretch",
        )
    else:
        st.code(report_text, language="text")

TICKER_OPTIONS = [
    "AAPL - Apple Inc.",
    "MSFT - Microsoft Corp.",
    "GOOGL - Alphabet Inc.",
    "GOOG - Alphabet Inc. (Class C)",
    "AMZN - Amazon.com Inc.",
    "META - Meta Platforms Inc.",
    "TSLA - Tesla Inc.",
    "NVDA - NVIDIA Corp.",
    "BRK-B - Berkshire Hathaway",
    "JPM - JPMorgan Chase",
    "V - Visa Inc.",
    "JNJ - Johnson & Johnson",
    "WMT - Walmart Inc.",
    "PG - Procter & Gamble",
    "MA - Mastercard Inc.",
    "UNH - UnitedHealth Group",
    "HD - Home Depot",
    "DIS - Walt Disney Co.",
    "BAC - Bank of America",
    "ADBE - Adobe Inc.",
    "CRM - Salesforce Inc.",
    "NFLX - Netflix Inc.",
    "CMCSA - Comcast Corp.",
    "PFE - Pfizer Inc.",
    "TMO - Thermo Fisher",
    "CSCO - Cisco Systems",
    "PEP - PepsiCo Inc.",
    "ABT - Abbott Labs",
    "AVGO - Broadcom Inc.",
    "COST - Costco Wholesale",
    "MRK - Merck & Co.",
    "NKE - Nike Inc.",
    "T - AT&T Inc.",
    "INTC - Intel Corp.",
    "VZ - Verizon Communications",
    "AMD - Advanced Micro Devices",
    "QCOM - Qualcomm Inc.",
    "TXN - Texas Instruments",
    "LOW - Lowe's Companies",
    "SBUX - Starbucks Corp.",
    "INTU - Intuit Inc.",
    "ISRG - Intuitive Surgical",
    "GILD - Gilead Sciences",
    "MDLZ - Mondelez International",
    "ADP - Automatic Data Processing",
    "BKNG - Booking Holdings",
    "PYPL - PayPal Holdings",
    "REGN - Regeneron Pharma",
    "VRTX - Vertex Pharma",
    "AMAT - Applied Materials",
    "LRCX - Lam Research",
    "PLTR - Palantir Technologies",
    "SNOW - Snowflake Inc.",
    "UBER - Uber Technologies",
    "LYFT - Lyft Inc.",
    "SQ - Block Inc. (Square)",
    "SHOP - Shopify Inc.",
    "COIN - Coinbase Global",
    "HOOD - Robinhood Markets",
    "SOFI - SoFi Technologies",
    "RIVN - Rivian Automotive",
    "LCID - Lucid Group",
    "NIO - NIO Inc.",
    "XPEV - XPeng Inc.",
    "LI - Li Auto Inc.",
    "MARA - Marathon Digital",
    "RIOT - Riot Platforms",
    "MSTR - MicroStrategy",
    "NET - Cloudflare Inc.",
    "CRWD - CrowdStrike Holdings",
    "ZS - Zscaler Inc.",
    "DDOG - Datadog Inc.",
    "MDB - MongoDB Inc.",
    "PANW - Palo Alto Networks",
    "FTNT - Fortinet Inc.",
    "OKTA - Okta Inc.",
    "TWLO - Twilio Inc.",
    "TTD - The Trade Desk",
    "ROKU - Roku Inc.",
    "SNAP - Snap Inc.",
    "PINS - Pinterest Inc.",
    "RBLX - Roblox Corp.",
    "U - Unity Software",
    "ABNB - Airbnb Inc.",
    "DASH - DoorDash Inc.",
    "DKNG - DraftKings Inc.",
    "ENPH - Enphase Energy",
    "SEDG - SolarEdge Technologies",
    "FSLR - First Solar Inc.",
    "RUN - Sunrun Inc.",
    "PLUG - Plug Power Inc.",
    "BE - Bloom Energy",
    "CEG - Constellation Energy",
    "VST - Vistra Corp.",
    "ARM - Arm Holdings",
    "SMCI - Super Micro Computer",
    "ON - ON Semiconductor",
    "MRVL - Marvell Technology",
    "MU - Micron Technology",
    "KLAC - KLA Corp.",
    "SNPS - Synopsys Inc.",
    "CDNS - Cadence Design Systems",
    "ASML - ASML Holding",
    "TSM - Taiwan Semiconductor (ADR)",
    "DELL - Dell Technologies",
    "HPE - Hewlett Packard Enterprise",
    "IBM - IBM Corp.",
    "ORCL - Oracle Corp.",
    "NOW - ServiceNow Inc.",
    "WDAY - Workday Inc.",
    "HUBS - HubSpot Inc.",
    "ZM - Zoom Video Communications",
    "DOCU - DocuSign Inc.",
    "TEAM - Atlassian Corp.",
    "BILL - BILL Holdings",
    "VEEV - Veeva Systems",
    "SPLK - Splunk Inc.",
    "LLY - Eli Lilly & Co.",
    "NVO - Novo Nordisk (ADR)",
    "ABBV - AbbVie Inc.",
    "BMY - Bristol-Myers Squibb",
    "AMGN - Amgen Inc.",
    "MRNA - Moderna Inc.",
    "BNTX - BioNTech SE (ADR)",
    "DNA - Ginkgo Bioworks",
    "CRSP - CRISPR Therapeutics",
    "EDIT - Editas Medicine",
    "NTLA - Intellia Therapeutics",
    "CI - Cigna Group",
    "ELV - Elevance Health",
    "HUM - Humana Inc.",
    "CVS - CVS Health Corp.",
    "WBA - Walgreens Boots Alliance",
    "GS - Goldman Sachs",
    "MS - Morgan Stanley",
    "C - Citigroup Inc.",
    "WFC - Wells Fargo & Co.",
    "USB - U.S. Bancorp",
    "SCHW - Charles Schwab Corp.",
    "BLK - BlackRock Inc.",
    "AXP - American Express",
    "COF - Capital One Financial",
    "SPGI - S&P Global Inc.",
    "MCO - Moody's Corp.",
    "ICE - Intercontinental Exchange",
    "CME - CME Group Inc.",
    "BX - Blackstone Inc.",
    "KKR - KKR & Co.",
    "APO - Apollo Global Management",
    "XOM - Exxon Mobil Corp.",
    "CVX - Chevron Corp.",
    "COP - ConocoPhillips",
    "SLB - Schlumberger Ltd.",
    "EOG - EOG Resources",
    "OXY - Occidental Petroleum",
    "DVN - Devon Energy",
    "HAL - Halliburton Co.",
    "MPC - Marathon Petroleum",
    "PSX - Phillips 66",
    "VLO - Valero Energy",
    "LNG - Cheniere Energy",
    "FANG - Diamondback Energy",
    "NEE - NextEra Energy",
    "DUK - Duke Energy Corp.",
    "SO - Southern Company",
    "D - Dominion Energy",
    "AEP - American Electric Power",
    "SRE - Sempra",
    "ED - Consolidated Edison",
    "CAT - Caterpillar Inc.",
    "DE - Deere & Company",
    "HON - Honeywell International",
    "RTX - RTX Corp. (Raytheon)",
    "LMT - Lockheed Martin",
    "NOC - Northrop Grumman",
    "GD - General Dynamics",
    "BA - Boeing Co.",
    "GE - GE Aerospace",
    "MMM - 3M Company",
    "UNP - Union Pacific Corp.",
    "CSX - CSX Corp.",
    "FDX - FedEx Corp.",
    "UPS - United Parcel Service",
    "DAL - Delta Air Lines",
    "UAL - United Airlines Holdings",
    "LUV - Southwest Airlines",
    "AAL - American Airlines",
    "MAR - Marriott International",
    "HLT - Hilton Worldwide",
    "WYNN - Wynn Resorts",
    "LVS - Las Vegas Sands",
    "MGM - MGM Resorts International",
    "MCD - McDonald's Corp.",
    "YUM - Yum! Brands",
    "CMG - Chipotle Mexican Grill",
    "SBUX - Starbucks Corp.",
    "DPZ - Domino's Pizza",
    "KO - Coca-Cola Co.",
    "MNST - Monster Beverage",
    "STZ - Constellation Brands",
    "KHC - Kraft Heinz Co.",
    "GIS - General Mills",
    "K - Kellogg Co.",
    "HSY - Hershey Co.",
    "CL - Colgate-Palmolive",
    "KMB - Kimberly-Clark",
    "EL - Estee Lauder",
    "LULU - Lululemon Athletica",
    "TJX - TJX Companies",
    "ROST - Ross Stores",
    "TGT - Target Corp.",
    "DLTR - Dollar Tree",
    "DG - Dollar General",
    "F - Ford Motor Co.",
    "GM - General Motors",
    "TM - Toyota Motor (ADR)",
    "HMC - Honda Motor (ADR)",
    "RACE - Ferrari N.V.",
    "AMT - American Tower Corp.",
    "PLD - Prologis Inc.",
    "CCI - Crown Castle International",
    "EQIX - Equinix Inc.",
    "O - Realty Income Corp.",
    "PSA - Public Storage",
    "SPG - Simon Property Group",
    "WELL - Welltower Inc.",
    "AVB - AvalonBay Communities",
    "BHP - BHP Group (ADR)",
    "RIO - Rio Tinto (ADR)",
    "VALE - Vale S.A. (ADR)",
    "FCX - Freeport-McMoRan",
    "NEM - Newmont Corp.",
    "GOLD - Barrick Gold",
    "WPM - Wheaton Precious Metals",
    "ALB - Albemarle Corp.",
    "MP - MP Materials",
    "SPY - SPDR S&P 500 ETF",
    "QQQ - Invesco QQQ Trust",
    "IWM - iShares Russell 2000",
    "DIA - SPDR Dow Jones ETF",
    "VTI - Vanguard Total Stock Market",
    "VOO - Vanguard S&P 500 ETF",
    "EFA - iShares MSCI EAFE",
    "EEM - iShares MSCI Emerging Markets",
    "VWO - Vanguard FTSE Emerging Markets",
    "VEA - Vanguard FTSE Developed Markets",
    "IEMG - iShares Core MSCI Emerging Markets",
    "ACWI - iShares MSCI ACWI",
    "VT - Vanguard Total World Stock",
    "XLF - Financial Select Sector SPDR",
    "XLK - Technology Select Sector SPDR",
    "XLE - Energy Select Sector SPDR",
    "XLV - Health Care Select Sector SPDR",
    "XLI - Industrial Select Sector SPDR",
    "XLP - Consumer Staples SPDR",
    "XLY - Consumer Discretionary SPDR",
    "XLU - Utilities Select Sector SPDR",
    "XLRE - Real Estate Select Sector SPDR",
    "XLC - Communication Services SPDR",
    "XLB - Materials Select Sector SPDR",
    "GLD - SPDR Gold Shares",
    "IAU - iShares Gold Trust",
    "SLV - iShares Silver Trust",
    "GDX - VanEck Gold Miners ETF",
    "GDXJ - VanEck Junior Gold Miners ETF",
    "TLT - iShares 20+ Year Treasury",
    "IEF - iShares 7-10 Year Treasury",
    "SHY - iShares 1-3 Year Treasury",
    "BND - Vanguard Total Bond Market",
    "AGG - iShares Core US Aggregate Bond",
    "TIPS - iShares TIPS Bond ETF",
    "HYG - iShares High Yield Corporate Bond",
    "JNK - SPDR Bloomberg High Yield Bond",
    "LQD - iShares Investment Grade Bond",
    "VNQ - Vanguard Real Estate ETF",
    "ARKK - ARK Innovation ETF",
    "ARKW - ARK Next Generation Internet ETF",
    "ARKG - ARK Genomic Revolution ETF",
    "ARKF - ARK Fintech Innovation ETF",
    "ARKQ - ARK Autonomous Technology ETF",
    "SOXX - iShares Semiconductor ETF",
    "SMH - VanEck Semiconductor ETF",
    "SOXL - Direxion Semiconductor Bull 3X",
    "SOXS - Direxion Semiconductor Bear 3X",
    "TQQQ - ProShares UltraPro QQQ (3X Bull)",
    "SQQQ - ProShares UltraPro Short QQQ (3X Bear)",
    "UPRO - ProShares UltraPro S&P 500 (3X Bull)",
    "SPXU - ProShares UltraPro Short S&P 500 (3X Bear)",
    "LABU - Direxion Biotech Bull 3X",
    "LABD - Direxion Biotech Bear 3X",
    "TNA - Direxion Small Cap Bull 3X",
    "TZA - Direxion Small Cap Bear 3X",
    "FAS - Direxion Financial Bull 3X",
    "FAZ - Direxion Financial Bear 3X",
    "NUGT - Direxion Gold Miners Bull 2X",
    "DUST - Direxion Gold Miners Bear 2X",
    "UVXY - ProShares Ultra VIX Short-Term Futures",
    "SVXY - ProShares Short VIX Short-Term Futures",
    "VXX - iPath Series B S&P 500 VIX",
    "KWEB - KraneShares CSI China Internet ETF",
    "FXI - iShares China Large-Cap ETF",
    "MCHI - iShares MSCI China ETF",
    "EWJ - iShares MSCI Japan ETF",
    "EWZ - iShares MSCI Brazil ETF",
    "EWY - iShares MSCI South Korea ETF",
    "INDA - iShares MSCI India ETF",
    "EWT - iShares MSCI Taiwan ETF",
    "EWG - iShares MSCI Germany ETF",
    "EWU - iShares MSCI United Kingdom ETF",
    "ERUS - iShares MSCI Russia ETF",
    "TUR - iShares MSCI Turkey ETF",
    "KSA - iShares MSCI Saudi Arabia ETF",
    "UAE - iShares MSCI UAE ETF",
    "QAT - iShares MSCI Qatar ETF",
    "CNYA - iShares MSCI China A ETF",
    "HACK - ETFMG Prime Cyber Security ETF",
    "BOTZ - Global X Robotics & AI ETF",
    "AIQ - Global X Artificial Intelligence ETF",
    "ROBO - ROBO Global Robotics ETF",
    "WCLD - WisdomTree Cloud Computing ETF",
    "SKYY - First Trust Cloud Computing ETF",
    "CLOU - Global X Cloud Computing ETF",
    "BLOK - Amplify Transformational Data Sharing ETF",
    "BITO - ProShares Bitcoin Strategy ETF",
    "GBTC - Grayscale Bitcoin Trust",
    "IBIT - iShares Bitcoin Trust ETF",
    "ETHE - Grayscale Ethereum Trust",
    "MSOS - AdvisorShares Pure US Cannabis ETF",
    "MJ - ETFMG Alternative Harvest ETF",
    "TAN - Invesco Solar ETF",
    "ICLN - iShares Global Clean Energy ETF",
    "QCLN - First Trust NASDAQ Clean Edge Green Energy",
    "LIT - Global X Lithium & Battery Tech ETF",
    "URA - Global X Uranium ETF",
    "COPX - Global X Copper Miners ETF",
    "JETS - US Global Jets ETF",
    "ITA - iShares US Aerospace & Defense ETF",
    "XBI - SPDR S&P Biotech ETF",
    "IBB - iShares Biotechnology ETF",
    "XHB - SPDR S&P Homebuilders ETF",
    "ITB - iShares US Home Construction ETF",
    "XRT - SPDR S&P Retail ETF",
    "KRE - SPDR S&P Regional Banking ETF",
    "KBE - SPDR S&P Bank ETF",
    "OIH - VanEck Oil Services ETF",
    "XOP - SPDR S&P Oil & Gas Exploration ETF",
    "AMLP - Alerian MLP ETF",
    "SCHD - Schwab US Dividend Equity ETF",
    "VIG - Vanguard Dividend Appreciation ETF",
    "DVY - iShares Select Dividend ETF",
    "HDV - iShares Core High Dividend ETF",
    "DGRO - iShares Core Dividend Growth ETF",
    "NOBL - ProShares S&P 500 Dividend Aristocrats",
    "RSP - Invesco S&P 500 Equal Weight ETF",
    "MTUM - iShares MSCI USA Momentum Factor ETF",
    "QUAL - iShares MSCI USA Quality Factor ETF",
    "USMV - iShares MSCI USA Min Vol Factor ETF",
    "VFIAX - Vanguard 500 Index Fund",
    "VTSAX - Vanguard Total Stock Market Index",
    "FXAIX - Fidelity 500 Index Fund",
    "SWPPX - Schwab S&P 500 Index Fund",
    "VBTLX - Vanguard Total Bond Market Index",
    "VGTSX - Vanguard Total Intl Stock Index",
    "VIGAX - Vanguard Growth Index Fund",
    "VVIAX - Vanguard Value Index Fund",
    "VWELX - Vanguard Wellington Fund",
    "PRGFX - T. Rowe Price Growth Stock Fund",
]

TIMEFRAME_LABELS = {
    "1 Day": "1d",
    "5 Days": "5d",
    "1 Week": "5d",
    "1 Month": "1mo",
    "3 Months": "3mo",
    "6 Months": "6mo",
    "Year to Date": "ytd",
    "1 Year": "1y",
    "2 Years": "2y",
    "3 Years": "3y",
    "5 Years": "5y",
    "10 Years": "10y",
    "20 Years": "20y",
    "Max": "max",
}

st.set_page_config(page_title="Hidaya Quant Partners", layout="wide")
st.markdown("<h1 style='text-align:center;'>Hidaya Quant Partners</h1>", unsafe_allow_html=True)

with st.sidebar:
    st.header("Configuration")
    selected_tickers = st.multiselect(
        "Search & Select Tickers (max 10)",
        options=TICKER_OPTIONS,
        default=[],
        max_selections=10,
        help="Type to search. Maximum 10 tickers allowed.",
    )
    custom_tickers = st.text_input(
        "Or enter custom tickers (comma-separated)",
        value="",
        help="Add tickers not in the list above (counts toward the 10-ticker limit)",
    )

    st.header("Model Settings")
    timeframe_label = st.selectbox("Timeframe", list(TIMEFRAME_LABELS.keys()), index=7)
    period = TIMEFRAME_LABELS[timeframe_label]

    model_mode = st.radio("Training Mode", ["Per-Stock Models", "Unified Model"])
    validation_mode = st.radio("Validation Method", ["Single Split", "Walk-Forward"])

    if validation_mode == "Walk-Forward":
        train_window = st.slider("Train Window (days)", 63, 504, 252,
                                 help="Rolling training window size in trading days")
        test_window = st.slider("Test Window (days)", 21, 126, 63,
                                help="Out-of-sample test window size in trading days")
        test_size = 0.2
    else:
        test_size = st.slider("Test Split (%)", 10, 40, 20) / 100
        train_window = 252
        test_window = 63

    st.header("Backtest Settings")
    initial_capital = st.number_input("Initial Capital ($)", value=10000, step=1000, min_value=1000)
    transaction_cost = st.number_input(
        "Transaction Cost (%)", value=0.10, step=0.01, format="%.2f",
        help="Cost per trade as a percentage of trade value",
    ) / 100
    slippage = st.number_input(
        "Slippage (%)", value=0.05, step=0.01, format="%.2f",
        help="Price slippage per trade as a percentage",
    ) / 100
    max_exposure = st.slider(
        "Max Portfolio Exposure (%)", 10, 100, 100,
        help="Maximum fraction of capital that can be invested at once",
    ) / 100

    st.header("Shariah Compliance")
    shariah_standard = st.selectbox(
        "Screening Standard",
        options=list(SHARIAH_STANDARDS.keys()),
        format_func=lambda x: SHARIAH_STANDARDS[x]["name"],
        help="MSCI uses total assets as denominator (33.33%/33.33%/49%). "
             "AAOIFI uses market cap as denominator (30%/30%/30%) with stricter activity screening.",
    )

    run_button = st.button("Run Pipeline", type="primary", width="stretch")
    run_research = st.button("Run Research Pipeline", width="stretch")


MAX_TICKERS = 10
tickers_from_select = [opt.split(" - ")[0].strip() for opt in selected_tickers]
tickers_from_custom = [t.strip().upper() for t in custom_tickers.split(",") if t.strip()]
tickers = list(dict.fromkeys(tickers_from_select + tickers_from_custom))

if len(tickers) > MAX_TICKERS:
    st.sidebar.info(f"To keep things running smoothly, only the first {MAX_TICKERS} of your {len(tickers)} selections will be analyzed.")
    tickers = tickers[:MAX_TICKERS]


def download_and_prepare():
    if not tickers:
        st.error("Please enter at least one ticker symbol.")
        st.stop()

    n = len(tickers)
    progress_bar = st.progress(0, text=f"Downloading data for {n} ticker(s)...")

    def on_ticker_progress(ticker, done, total):
        pct = min(done / total, 1.0)
        progress_bar.progress(pct, text=f"Downloaded {ticker} ({done}/{total})")

    raw_data, download_errors, spy_df = download_universe_data(
        tickers, period, progress_callback=on_ticker_progress,
    )
    progress_bar.progress(1.0, text=f"Downloaded {len(raw_data)}/{n} tickers")

    if download_errors:
        with st.expander(f"{len(download_errors)} ticker(s) failed to download", expanded=False):
            for sym, err in download_errors:
                st.warning(f"**{sym}**: {err}")

    if not raw_data:
        st.error("No data downloaded. Please check your ticker symbols.")
        st.stop()

    spy_note = "" if not spy_df.empty else " (SPY benchmark unavailable)"
    st.success(f"Downloaded data for **{len(raw_data)}** tickers{spy_note}")

    progress_bar.progress(0.0, text="Fetching news & scoring sentiment...")
    ticker_list = list(raw_data.keys())
    news_df = fetch_universe_news(ticker_list)
    progress_bar.progress(0.5, text="Running FinBERT sentiment analysis...")
    news_df = build_news_sentiment_df(news_df)
    sentiment_data = aggregate_daily_sentiment(news_df)
    daily_sentiment_df = build_daily_sentiment(news_df)
    progress_bar.progress(1.0, text="Sentiment analysis complete")

    st.session_state["news_df"] = news_df
    st.session_state["daily_sentiment_df"] = daily_sentiment_df
    st.session_state["sentiment_data"] = sentiment_data

    progress_bar.progress(0.0, text="Engineering features...")
    featured_data = add_features_universe(
        raw_data, spy_df=spy_df, sentiment_data=sentiment_data,
    )
    progress_bar.progress(1.0, text="Features ready")

    if not featured_data:
        st.error("No tickers had enough data for feature engineering.")
        st.stop()

    st.session_state["raw_data"] = raw_data
    st.session_state["featured_data"] = featured_data
    progress_bar.empty()

    return featured_data, raw_data, spy_df


def render_fold_metrics(model_results: dict):
    stock_results = {k: v for k, v in model_results.items() if k != "_skipped"}

    all_folds = []
    for ticker, info in stock_results.items():
        if "fold_metrics" not in info:
            continue
        for fm in info["fold_metrics"]:
            all_folds.append({
                "Ticker": ticker,
                "Fold": fm["fold"],
                "Train Start": fm["train_start"],
                "Train End": fm["train_end"],
                "Test Start": fm["test_start"],
                "Test End": fm["test_end"],
                "Accuracy": fm["accuracy"],
                "Test Size": fm["test_size"],
            })

    if not all_folds:
        return

    folds_df = pd.DataFrame(all_folds)

    st.subheader("Walk-Forward Fold Performance")

    avg_by_fold = folds_df.groupby("Fold")["Accuracy"].mean()
    fig_folds, ax_folds = plt.subplots(figsize=(10, 3))
    fold_pcts = [v * 100 for v in avg_by_fold.values]
    ax_folds.bar(avg_by_fold.index, fold_pcts, color="#1976D2", alpha=0.8)
    ax_folds.axhline(50, color="red", linestyle="--", linewidth=0.8, label="Random (50%)")
    ax_folds.set_xlabel("Fold")
    ax_folds.set_ylabel("Avg Accuracy (%)")
    ax_folds.set_title("Average Accuracy Across Stocks per Fold")
    ax_folds.legend()
    plt.tight_layout()
    st.pyplot(fig_folds)

    with st.expander("Fold Details", expanded=False):
        display_df = folds_df.copy()
        display_df["Accuracy"] = display_df["Accuracy"] * 100
        display_df.index = display_df.index + 1
        st.dataframe(
            display_df.style.format({"Accuracy": "{:.1f}%"}),
            width="stretch",
        )

    n_folds_list = [info.get("n_folds", 0) for info in stock_results.values() if "n_folds" in info]
    avg_acc_list = [info["accuracy"] for info in stock_results.values()]

    fc1, fc2 = st.columns(2)
    fc1.metric("Average Folds per Stock", f"{np.mean(n_folds_list):.0f}" if n_folds_list else "0")
    fc2.metric("Overall OOS Accuracy", f"{np.mean(avg_acc_list):.2%}" if avg_acc_list else "N/A")


def render_model_details(model_results: dict, model_name: str = ""):
    stock_results = {k: v for k, v in model_results.items() if k != "_skipped"}
    if not stock_results:
        return

    first_info = next(iter(stock_results.values()))
    model = first_info.get("model")
    if model is None:
        return

    if hasattr(model, "feature_importances_"):
        importances = pd.Series(
            model.feature_importances_, index=FEATURE_COLUMNS
        ).sort_values(ascending=True)
        fig_imp, ax_imp = plt.subplots(figsize=(5, 4))
        importances.plot.barh(ax=ax_imp, color="#4CAF50")
        ax_imp.set_xlabel("Importance")
        ax_imp.set_title(f"Feature Importance{' — ' + model_name if model_name else ''}")
        plt.tight_layout()
        st.pyplot(fig_imp)
    elif hasattr(model, "coef_"):
        coefs = pd.Series(
            model.coef_[0], index=FEATURE_COLUMNS
        ).sort_values(ascending=True)
        fig_imp, ax_imp = plt.subplots(figsize=(5, 4))
        colors = ["#D32F2F" if v < 0 else "#4CAF50" for v in coefs]
        coefs.plot.barh(ax=ax_imp, color=colors)
        ax_imp.set_xlabel("Coefficient")
        ax_imp.set_title(f"Feature Coefficients{' — ' + model_name if model_name else ''}")
        plt.tight_layout()
        st.pyplot(fig_imp)


def render_portfolio_results(portfolio_results, initial_cap, max_exp):
    st.subheader("Portfolio Backtest Results")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Cumulative Return", f"{portfolio_results['total_return']:.2f}%")
    m2.metric("Max Drawdown", f"{portfolio_results['max_drawdown']:.2f}%")
    m3.metric("Win Rate", f"{portfolio_results['win_rate']:.1f}%")
    m4.metric("Sharpe Ratio", f"{portfolio_results['sharpe_ratio']:.2f}")

    t1, t2 = st.columns(2)
    t1.metric("Total Trades", portfolio_results["total_trades"])
    t2.metric("Total Transaction Costs", f"${portfolio_results['total_costs']:.2f}")

    st.subheader("Capital Allocation & Exposure")
    exposure_data = {k: [v] for k, v in portfolio_results["exposure"].items()}
    exposure_df = pd.DataFrame.from_dict(exposure_data, orient="index")
    exposure_df.columns = ["Allocated Capital ($)"]
    exposure_df["Weight (%)"] = exposure_df["Allocated Capital ($)"] / initial_cap * 100
    final_values = {t: r["backtest_df"]["Portfolio_Value"].iloc[-1]
                    for t, r in portfolio_results["per_stock"].items()}
    exposure_df["Final Value ($)"] = pd.Series(final_values)
    exposure_df["Return (%)"] = (exposure_df["Final Value ($)"] / exposure_df["Allocated Capital ($)"] - 1) * 100
    exposure_df["Trades"] = pd.Series({t: r["total_trades"] for t, r in portfolio_results["per_stock"].items()})
    exposure_df["Costs ($)"] = pd.Series({t: r["total_costs"] for t, r in portfolio_results["per_stock"].items()})
    st.dataframe(exposure_df.style.format({
        "Allocated Capital ($)": "${:,.2f}", "Weight (%)": "{:.1f}%",
        "Final Value ($)": "${:,.2f}", "Return (%)": "{:.2f}%",
        "Trades": "{:,.0f}", "Costs ($)": "${:,.2f}",
    }), width="stretch")

    port_df = portfolio_results["portfolio_df"]

    st.subheader("Cash & Exposure Over Time")
    fig_ce, (ax_cash, ax_exp) = plt.subplots(2, 1, figsize=(14, 5), sharex=True)
    ax_cash.plot(port_df.index, port_df["Cash"], color="#1976D2", linewidth=1.2, label="Cash")
    ax_cash.plot(port_df.index, port_df["Total_Invested"], color="#FF5722", linewidth=1.2, label="Invested")
    ax_cash.set_ylabel("Value ($)")
    ax_cash.set_title("Cash vs Invested Capital")
    ax_cash.legend()
    ax_exp.plot(port_df.index, port_df["Exposure_Pct"], color="#9C27B0", linewidth=1.2)
    ax_exp.axhline(max_exp * 100, color="red", linestyle="--", linewidth=0.8, label=f"Max Exposure ({max_exp:.0%})")
    ax_exp.set_ylabel("Exposure (%)")
    ax_exp.set_title("Portfolio Exposure")
    ax_exp.legend()
    ax_exp.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig_ce.autofmt_xdate()
    plt.tight_layout()
    st.pyplot(fig_ce)

    st.subheader("Portfolio Value Over Time")
    fig1, ax1 = plt.subplots(figsize=(14, 4))
    ax1.plot(port_df.index, port_df["Total_Value"], linewidth=1.5, color="#1976D2", label="Portfolio Value")
    ax1.axhline(initial_cap, color="gray", linestyle="--", linewidth=0.8, label="Initial Capital")
    ax1.set_ylabel("Portfolio Value ($)")
    ax1.set_title("Portfolio Value Over Time")
    ax1.legend()
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig1.autofmt_xdate()
    plt.tight_layout()
    st.pyplot(fig1)

    st.subheader("Drawdown")
    running_max = port_df["Total_Value"].cummax()
    drawdown = (port_df["Total_Value"] - running_max) / running_max * 100
    fig2, ax2 = plt.subplots(figsize=(14, 3))
    ax2.fill_between(port_df.index, drawdown, 0, color="#D32F2F", alpha=0.4)
    ax2.plot(port_df.index, drawdown, color="#D32F2F", linewidth=0.8)
    ax2.set_ylabel("Drawdown (%)")
    ax2.set_title("Portfolio Drawdown")
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig2.autofmt_xdate()
    plt.tight_layout()
    st.pyplot(fig2)

    per_stock = portfolio_results["per_stock"]
    st.subheader("Per-Stock Performance")
    for ticker_name, result in per_stock.items():
        with st.expander(f"{ticker_name} — Return: {result['total_return']:.2f}% | Sharpe: {result['sharpe_ratio']:.2f}"):
            bdf = result["backtest_df"]

            fig3, ax3 = plt.subplots(figsize=(12, 3))
            ax3.plot(bdf.index, bdf["Close"], linewidth=0.8, color="#555", alpha=0.7, label="Price")
            buy_mask = bdf["Signal"] == 1
            sell_mask = bdf["Signal"] == 0
            if buy_mask.any():
                sizes = bdf.loc[buy_mask, "Confidence"] * 60 + 10
                ax3.scatter(bdf.index[buy_mask], bdf.loc[buy_mask, "Close"],
                            marker="^", color="#4CAF50", s=sizes, alpha=0.7, label="BUY", zorder=5)
            if sell_mask.any():
                sizes = bdf.loc[sell_mask, "Confidence"] * 60 + 10
                ax3.scatter(bdf.index[sell_mask], bdf.loc[sell_mask, "Close"],
                            marker="v", color="#D32F2F", s=sizes, alpha=0.7, label="SELL", zorder=5)
            ax3.set_title(f"{ticker_name} — Buy/Sell Signals")
            ax3.set_ylabel("Price ($)")
            ax3.legend()
            ax3.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
            fig3.autofmt_xdate()
            plt.tight_layout()
            st.pyplot(fig3)

            fig4, ax4 = plt.subplots(figsize=(12, 3))
            weight_col = "Position_Weight" if "Position_Weight" in bdf.columns else "Scaled_Confidence"
            ax4.fill_between(bdf.index, bdf[weight_col], color="#1976D2", alpha=0.4)
            ax4.plot(bdf.index, bdf[weight_col], color="#1976D2", linewidth=0.8)
            ax4.set_ylabel("Weight" if weight_col == "Position_Weight" else "Scaled Confidence")
            ax4.set_title(f"{ticker_name} — {'Position Weight' if weight_col == 'Position_Weight' else 'Scaled Confidence'} Over Time")
            ax4.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
            fig4.autofmt_xdate()
            plt.tight_layout()
            st.pyplot(fig4)

    st.subheader("Strategy vs Buy & Hold")
    fig5, ax5 = plt.subplots(figsize=(14, 4))
    strategy_ret = (1 + port_df["Portfolio_Return"]).cumprod()
    ax5.plot(port_df.index, strategy_ret, label="Strategy", color="#1976D2", linewidth=1.5)

    for idx, (ticker_name, result) in enumerate(per_stock.items()):
        bdf = result["backtest_df"]
        bh_ret = bdf["Close"] / bdf["Close"].iloc[0]
        ax5.plot(bdf.index, bh_ret, label=f"{ticker_name} B&H",
                 color=COLORS[idx % len(COLORS)], linewidth=0.8, alpha=0.6, linestyle="--")

    ax5.set_ylabel("Cumulative Return")
    ax5.set_title("Strategy vs Buy & Hold")
    ax5.legend()
    ax5.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig5.autofmt_xdate()
    plt.tight_layout()
    st.pyplot(fig5)


def render_trade_summary(signals_dict, featured_data, portfolio_results):
    st.markdown("---")
    st.subheader("Trade Recommendation Summary")

    per_stock = portfolio_results["per_stock"]
    summary_rows = []

    for tk in signals_dict:
        sig_df = signals_dict[tk]
        if sig_df.empty:
            continue

        total_days = len(sig_df)
        buy_days = int((sig_df["Signal"] == 1).sum())
        sell_days = total_days - buy_days
        buy_pct = buy_days / total_days * 100 if total_days > 0 else 0
        sell_pct = sell_days / total_days * 100 if total_days > 0 else 0

        avg_conf = float(sig_df["Confidence"].mean())
        latest_signal = int(sig_df["Signal"].iloc[-1])
        latest_conf = float(sig_df["Confidence"].iloc[-1])

        feat_df = featured_data.get(tk)
        latest_sentiment = 0.0
        if feat_df is not None and "News_Sentiment" in feat_df.columns:
            latest_sentiment = float(feat_df["News_Sentiment"].iloc[-1])

        tk_result = per_stock.get(tk, {})
        tk_return = tk_result.get("total_return", 0.0)
        tk_sharpe = tk_result.get("sharpe_ratio", 0.0)
        tk_win_rate = tk_result.get("win_rate", 0.0)

        model_score = min(100, max(0, avg_conf * 100))
        momentum_score = min(100, max(0, 50 + tk_return * 0.5))
        sentiment_score_val = min(100, max(0, 50 + latest_sentiment * 50))
        win_score = tk_win_rate

        composite = (
            model_score * 0.35
            + momentum_score * 0.25
            + sentiment_score_val * 0.20
            + win_score * 0.20
        )
        composite = min(100, max(0, composite))

        if composite >= 65:
            verdict = "Strong Buy"
        elif composite >= 55:
            verdict = "Buy"
        elif composite >= 45:
            verdict = "Hold"
        elif composite >= 35:
            verdict = "Sell"
        else:
            verdict = "Strong Sell"

        summary_rows.append({
            "ticker": tk,
            "buy_pct": buy_pct,
            "sell_pct": sell_pct,
            "latest_signal": "BUY" if latest_signal == 1 else "SELL",
            "latest_conf": latest_conf,
            "avg_conf": avg_conf,
            "sentiment": latest_sentiment,
            "backtest_return": tk_return,
            "win_rate": tk_win_rate,
            "sharpe": tk_sharpe,
            "composite": composite,
            "verdict": verdict,
        })

    if not summary_rows:
        st.info("No trade data available for summary.")
        return

    summary_rows.sort(key=lambda r: r["composite"], reverse=True)

    overall_buy = np.mean([r["buy_pct"] for r in summary_rows])
    overall_sell = np.mean([r["sell_pct"] for r in summary_rows])
    overall_composite = np.mean([r["composite"] for r in summary_rows])

    if overall_composite >= 65:
        overall_verdict = "Strong Buy"
        verdict_color = "#2E7D32"
    elif overall_composite >= 55:
        overall_verdict = "Buy"
        verdict_color = "#4CAF50"
    elif overall_composite >= 45:
        overall_verdict = "Hold"
        verdict_color = "#FF9800"
    elif overall_composite >= 35:
        overall_verdict = "Sell"
        verdict_color = "#E64A19"
    else:
        overall_verdict = "Strong Sell"
        verdict_color = "#C62828"

    st.markdown(
        f"<div style='text-align:center; padding:20px; border-radius:10px; "
        f"border:2px solid {verdict_color}; margin-bottom:20px;'>"
        f"<h2 style='color:{verdict_color}; margin:0;'>{overall_verdict}</h2>"
        f"<p style='font-size:1.2em; margin:5px 0;'>Overall Portfolio Score: <b>{overall_composite:.1f}%</b></p>"
        f"<p style='margin:5px 0;'>Buy Signals: <b>{overall_buy:.1f}%</b> · "
        f"Sell Signals: <b>{overall_sell:.1f}%</b></p>"
        f"</div>",
        unsafe_allow_html=True,
    )

    for row in summary_rows:
        if row["verdict"] in ("Strong Buy", "Buy"):
            v_color = "#4CAF50"
            bar_bg = "#E8F5E9"
        elif row["verdict"] == "Hold":
            v_color = "#FF9800"
            bar_bg = "#FFF3E0"
        else:
            v_color = "#D32F2F"
            bar_bg = "#FFEBEE"

        st.markdown(
            f"<div style='padding:12px 16px; border-radius:8px; background:{bar_bg}; "
            f"margin-bottom:8px; border-left:4px solid {v_color};'>"
            f"<div style='display:flex; justify-content:space-between; align-items:center;'>"
            f"<div>"
            f"<span style='font-size:1.3em; font-weight:bold;'>{row['ticker']}</span> "
            f"<span style='font-size:1.1em; color:{v_color}; font-weight:bold;'>{row['verdict']}</span>"
            f"</div>"
            f"<div style='text-align:right;'>"
            f"<span style='font-size:1.3em; font-weight:bold; color:{v_color};'>"
            f"{row['composite']:.1f}%</span>"
            f"</div>"
            f"</div>"
            f"<div style='margin-top:6px; font-size:0.9em; color:#555;'>"
            f"Latest: <b>{row['latest_signal']}</b> ({row['latest_conf']:.1%} conf) · "
            f"Buy Days: <b>{row['buy_pct']:.1f}%</b> · "
            f"Sell Days: <b>{row['sell_pct']:.1f}%</b> · "
            f"Sentiment: <b>{row['sentiment']:+.3f}</b> · "
            f"Return: <b>{row['backtest_return']:+.2f}%</b> · "
            f"Win Rate: <b>{row['win_rate']:.1f}%</b> · "
            f"Sharpe: <b>{row['sharpe']:.2f}</b>"
            f"</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown("")
    st.caption(
        "Composite score blends model confidence (35%), backtest momentum (25%), "
        "news sentiment (20%), and historical win rate (20%). "
        "This is a research tool — not financial advice."
    )


def render_shariah_compliance(tickers: list, standard: str = "MSCI"):
    std = SHARIAH_STANDARDS.get(standard, SHARIAH_STANDARDS["MSCI"])
    st.markdown("---")
    st.subheader("Shariah Compliance Assessment")
    st.caption(f"**Standard: {std['name']}** — {std['description']}")

    with st.spinner("Screening tickers for Shariah compliance..."):
        results = assess_shariah_compliance(tickers, standard=standard)

    if not results:
        st.info("No compliance data available.")
        return

    verdict_colors = {
        "Compliant": "#2E7D32",
        "Marginally Compliant": "#FF9800",
        "Questionable (Consult Islamic Scholar)": "#E64A19",
        "Non-Compliant": "#C62828",
        "Insufficient Data": "#757575",
        "Error": "#757575",
    }
    verdict_icons = {
        "Compliant": "✅",
        "Marginally Compliant": "⚠️",
        "Questionable (Consult Islamic Scholar)": "🔶",
        "Non-Compliant": "❌",
        "Insufficient Data": "❓",
        "Error": "❓",
    }
    verdict_bg = {
        "Compliant": "#E8F5E9",
        "Marginally Compliant": "#FFF3E0",
        "Questionable (Consult Islamic Scholar)": "#FBE9E7",
        "Non-Compliant": "#FFEBEE",
        "Insufficient Data": "#F5F5F5",
        "Error": "#F5F5F5",
    }

    compliant_count = sum(1 for r in results.values() if r["verdict"] == "Compliant")
    marginal_count = sum(1 for r in results.values() if r["verdict"] == "Marginally Compliant")
    non_compliant_count = sum(1 for r in results.values() if r["verdict"] in ("Non-Compliant", "Questionable (Consult Islamic Scholar)"))
    total = len(results)

    sc1, sc2, sc3 = st.columns(3)
    sc1.metric("Compliant", f"{compliant_count}/{total}")
    sc2.metric("Marginal", f"{marginal_count}/{total}")
    sc3.metric("Non-Compliant", f"{non_compliant_count}/{total}")

    denom_short = "MCap" if std["denominator"] == "market_cap" else "Assets"
    debt_col = f"Debt/{denom_short} (%)"
    cash_col = f"Cash/{denom_short} (%)"
    recv_col = f"Recv/{denom_short} (%)"

    summary_rows = []
    for symbol, data in results.items():
        row = {
            "Ticker": symbol,
            "Sector": data.get("sector", "Unknown"),
            "Industry": data.get("industry", "Unknown"),
            "Score": data["score"],
            "Verdict": data["verdict"],
        }
        if data["financials"].get("available"):
            ratios = data["financials"]["ratios"]
            ratio_vals = list(ratios.values())
            row[debt_col] = ratio_vals[0] if len(ratio_vals) > 0 else None
            row[cash_col] = ratio_vals[1] if len(ratio_vals) > 1 else None
            row[recv_col] = ratio_vals[2] if len(ratio_vals) > 2 else None
        else:
            row[debt_col] = None
            row[cash_col] = None
            row[recv_col] = None
        summary_rows.append(row)

    summary_df = pd.DataFrame(summary_rows)
    summary_df = summary_df.sort_values("Score", ascending=False).reset_index(drop=True)
    summary_df.index = summary_df.index + 1

    def fmt_ratio(x):
        return f"{x:.1f}" if pd.notna(x) else "N/A"

    st.dataframe(
        summary_df.style.format({
            "Score": "{:.1f}",
            debt_col: fmt_ratio,
            cash_col: fmt_ratio,
            recv_col: fmt_ratio,
        }).background_gradient(subset=["Score"], cmap="RdYlGn", vmin=0, vmax=100),
        width="stretch",
    )

    for symbol in sorted(results.keys()):
        data = results[symbol]
        v = data["verdict"]
        color = verdict_colors.get(v, "#757575")
        icon = verdict_icons.get(v, "")
        bg = verdict_bg.get(v, "#F5F5F5")

        with st.expander(f"{icon} {symbol} — {v} (Score: {data['score']:.1f}%)"):
            st.markdown(
                f"<div style='padding:10px; border-radius:8px; background:{bg}; "
                f"border-left:4px solid {color}; margin-bottom:12px;'>"
                f"<span style='font-size:1.3em; font-weight:bold;'>{symbol}</span> "
                f"<span style='font-size:1.1em; color:{color}; font-weight:bold;'>"
                f"{icon} {v}</span>"
                f"<span style='float:right; font-size:1.3em; font-weight:bold; color:{color};'>"
                f"{data['score']:.1f}%</span>"
                f"</div>",
                unsafe_allow_html=True,
            )

            d1, d2 = st.columns(2)
            with d1:
                st.markdown("**Business Activity Screen**")
                if data["activity"]["compliant"]:
                    st.success(data["activity"]["detail"])
                elif data["activity"].get("is_mixed"):
                    st.error("Non-Compliant — Mixed-Activity Business")
                    for flag in data["activity"]["flags"]:
                        st.warning(flag)
                else:
                    for flag in data["activity"]["flags"]:
                        st.error(flag)

                st.markdown(f"**Sector:** {data.get('sector', 'Unknown')}")
                st.markdown(f"**Industry:** {data.get('industry', 'Unknown')}")

            with d2:
                st.markdown(f"**Financial Ratio Screen** (vs. {'Market Cap' if std['denominator'] == 'market_cap' else 'Total Assets'})")
                fin = data["financials"]
                if fin.get("available"):
                    ratios = fin["ratios"]
                    fin_thresholds = fin.get("thresholds", {})

                    for label, val in ratios.items():
                        threshold = fin_thresholds.get(label, 0)
                        ok = val < threshold if threshold > 0 else True
                        status = "✅" if ok else "❌"
                        bar_color = "#4CAF50" if ok else "#D32F2F"
                        fill_pct = min(val / threshold * 100, 100) if threshold > 0 else 0
                        st.markdown(
                            f"**{label}**: {val:.1f}% / {threshold:.1f}% {status}"
                            f"<div style='background:#e0e0e0; border-radius:4px; height:8px; margin:4px 0 8px 0;'>"
                            f"<div style='background:{bar_color}; width:{fill_pct:.0f}%; "
                            f"height:8px; border-radius:4px;'></div></div>",
                            unsafe_allow_html=True,
                        )

                    if fin["flags"]:
                        for flag in fin["flags"]:
                            st.warning(flag)
                    else:
                        st.success("All financial ratios within limits")
                else:
                    st.warning(fin.get("error", "Financial data not available"))

    denom_label = "Market Cap" if std["denominator"] == "market_cap" else "Total Assets"
    st.caption(
        f"{std['name']} screens: (1) Business activities — excludes conventional finance, "
        "alcohol, tobacco, gambling, weapons, pork, and adult entertainment"
        + ("; plus hotels, restaurants, media, cinema, music (AAOIFI)" if standard == "AAOIFI" else "")
        + f"; (2) Financial ratios vs. {denom_label} — "
        + ", ".join(f"{std['labels'][k]} < {std['thresholds'][k]}%" for k in ["debt", "cash", "receivables"])
        + ". This is a screening tool for research purposes only."
    )


def render_news_sentiment():
    news_df = st.session_state.get("news_df")
    daily_sentiment_df = st.session_state.get("daily_sentiment_df")

    if news_df is None or news_df.empty:
        st.info("No news data available. Run the pipeline first to fetch news and sentiment data.")
        return

    n_articles = len(news_df)

    st.subheader("News Sentiment Overview")

    sent_summary = news_df.groupby("ticker")["sentiment_score"].agg(["mean", "count", "min", "max"])
    sent_summary.columns = ["Avg Sentiment", "Articles", "Min", "Max"]

    sm1, sm2, sm3 = st.columns(3)
    sm1.metric("Total Headlines", n_articles)
    sm2.metric("Tickers with News", len(sent_summary))
    overall_sent = news_df["sentiment_score"].mean()
    sm3.metric(
        "Overall Sentiment",
        f"{overall_sent:+.3f}",
        delta="Bullish" if overall_sent > 0.05 else ("Bearish" if overall_sent < -0.05 else "Neutral"),
        delta_color="normal" if overall_sent > 0.05 else ("inverse" if overall_sent < -0.05 else "off"),
    )

    fig_sent, ax_sent = plt.subplots(figsize=(10, 3))
    bar_colors = ["#4CAF50" if v >= 0 else "#D32F2F" for v in sent_summary["Avg Sentiment"]]
    bars = ax_sent.bar(sent_summary.index, sent_summary["Avg Sentiment"], color=bar_colors, alpha=0.85, edgecolor="white", linewidth=0.5)
    ax_sent.axhline(0, color="gray", linewidth=0.8)
    ax_sent.set_ylabel("Avg Sentiment Score")
    ax_sent.set_title("Sentiment by Ticker")
    for bar, count in zip(bars, sent_summary["Articles"]):
        ax_sent.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + (0.01 if bar.get_height() >= 0 else -0.03),
            f"{int(count)}",
            ha="center", va="bottom" if bar.get_height() >= 0 else "top",
            fontsize=8, color="#555",
        )
    ax_sent.set_ylim(
        min(-0.15, sent_summary["Avg Sentiment"].min() - 0.05),
        max(0.15, sent_summary["Avg Sentiment"].max() + 0.08),
    )
    plt.tight_layout()
    st.pyplot(fig_sent)

    news_tickers_in_data = sorted(news_df["ticker"].unique())
    ticker_tabs = st.tabs(["All Headlines"] + news_tickers_in_data + ["Daily Signals"])

    with ticker_tabs[0]:
        for _, row in news_df.iterrows():
            score = row["sentiment_score"]
            if score >= 0.3:
                badge = "🟢"
            elif score >= 0.0:
                badge = "🟡"
            elif score >= -0.3:
                badge = "🟠"
            else:
                badge = "🔴"

            ts_str = row["timestamp"].strftime("%b %d, %Y %H:%M") if pd.notna(row["timestamp"]) else "Unknown date"
            source = row.get("source", "Unknown")
            url = row.get("url", "")

            headline_text = f"[{row['headline']}]({url})" if url else row["headline"]

            st.markdown(
                f"{badge} **{row['ticker']}** — {headline_text}  \n"
                f"<sub>{ts_str} · {source} · Score: {score:+.3f}</sub>",
                unsafe_allow_html=True,
            )
        st.caption(f"Showing {n_articles} headlines sorted by date (newest first)")

    for tab_idx, tk in enumerate(news_tickers_in_data):
        with ticker_tabs[tab_idx + 1]:
            tk_news = news_df[news_df["ticker"] == tk]
            tk_avg = tk_news["sentiment_score"].mean()
            tk_count = len(tk_news)

            c1, c2, c3 = st.columns(3)
            c1.metric("Headlines", tk_count)
            c2.metric("Avg Sentiment", f"{tk_avg:+.3f}")
            most_pos = tk_news.loc[tk_news["sentiment_score"].idxmax()]
            c3.metric("Most Positive", f"{most_pos['sentiment_score']:+.3f}")

            for _, row in tk_news.iterrows():
                score = row["sentiment_score"]
                if score >= 0.3:
                    badge = "🟢"
                elif score >= 0.0:
                    badge = "🟡"
                elif score >= -0.3:
                    badge = "🟠"
                else:
                    badge = "🔴"

                ts_str = row["timestamp"].strftime("%b %d, %Y %H:%M") if pd.notna(row["timestamp"]) else "Unknown date"
                source = row.get("source", "Unknown")
                url = row.get("url", "")

                headline_text = f"[{row['headline']}]({url})" if url else row["headline"]

                st.markdown(
                    f"{badge} {headline_text}  \n"
                    f"<sub>{ts_str} · {source} · Score: {score:+.3f}</sub>",
                    unsafe_allow_html=True,
                )

    with ticker_tabs[-1]:
        if daily_sentiment_df is not None and not daily_sentiment_df.empty:
            display_daily = daily_sentiment_df.copy()
            display_daily["daily_sentiment_score"] = display_daily["daily_sentiment_score"].round(4)
            display_daily.index = range(1, len(display_daily) + 1)
            st.dataframe(display_daily, width="stretch")
        else:
            st.info("No daily sentiment data available.")

    st.subheader("Engineered Features Preview")
    featured_data = st.session_state.get("featured_data")
    if featured_data:
        feat_tabs = st.tabs(list(featured_data.keys()))
        for tab, (tk, df) in zip(feat_tabs, featured_data.items()):
            with tab:
                st.dataframe(df.tail(10), width="stretch")


DEFAULT_PICKS_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "JPM", "V", "JNJ",
    "BRK-B", "UNH", "LLY", "XOM", "HD", "PG", "COST", "ABBV", "CRM", "NFLX",
    "AMD", "QCOM", "INTC", "BA", "DIS", "PYPL", "UBER", "SQ", "SHOP", "COIN",
    "SPY", "QQQ", "DIA", "IWM", "VTI", "VOO", "ARKK", "XLF", "XLE", "XLK",
    "VFIAX", "VTSAX", "FXAIX", "SWPPX", "VBTLX",
]

HORIZON_BUCKETS = {
    "Day Trade": {"max_days": 3, "label": "Day Trade (1–3 days)", "description": "Quick momentum plays — get in and out within a few trading days."},
    "Week Trade": {"max_days": 14, "label": "Week Trade (3–14 days)", "description": "Short-term swing trades — ride a trend for one to two weeks."},
    "Month Trade": {"max_days": 90, "label": "Month Trade (2–12 weeks)", "description": "Medium-term positions — hold through catalysts or earnings."},
    "Long-Term": {"max_days": 9999, "label": "Long-Term (3+ months)", "description": "Buy and hold — strong fundamentals support multi-month or multi-year positions."},
}


def _render_pick_card(pick, rank=None, expanded=False):
    verdict_colors = {
        "Strong Buy": "#1B5E20", "Buy": "#2E7D32", "Lean Buy": "#558B2F",
        "Hold": "#F57F17", "Lean Sell": "#E65100", "Sell": "#B71C1C",
    }
    v_color = verdict_colors.get(pick["verdict"], "#555")
    try:
        price_str = f"${float(pick['current_price']):.2f}" if pick["current_price"] else "N/A"
    except (TypeError, ValueError):
        price_str = "N/A"
    try:
        target_str = f"${float(pick['target_price']):.2f}" if pick["target_price"] else "N/A"
    except (TypeError, ValueError):
        target_str = "N/A"

    prefix = f"#{rank} " if rank else ""
    with st.expander(
        f"{prefix}{pick['ticker']} — {pick['name']} | {pick['verdict']} (Score: {pick['total_score']})",
        expanded=expanded,
    ):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Current Price", price_str)
        c2.metric("Analyst Target", target_str)
        try:
            cp = float(pick["current_price"]) if pick["current_price"] else 0
            tp = float(pick["target_price"]) if pick["target_price"] else 0
            if cp > 0 and tp > 0:
                upside = (tp / cp - 1) * 100
                c3.metric("Upside", f"{upside:+.1f}%")
            else:
                c3.metric("Upside", "N/A")
        except (TypeError, ValueError):
            c3.metric("Upside", "N/A")
        c4.metric("Sector", pick["sector"])

        st.markdown(f"**Verdict:** <span style='color:{v_color}; font-weight:bold; font-size:1.1em;'>{pick['verdict']}</span>", unsafe_allow_html=True)

        t1, t2, t3 = st.columns(3)
        buy_now = pick.get("buy_now", False)
        t1.metric("Buy Now?", "Yes" if buy_now else "No")
        t2.metric("Suggested Hold", pick.get("horizon", "N/A"))
        hold_min = pick.get("hold_days_min", 0)
        hold_max = pick.get("hold_days_max", 0)
        t3.metric("Hold Duration", f"{hold_min}–{hold_max} trading days" if hold_max > 0 else "N/A")

        st.markdown(f"**Exit Strategy:** {pick.get('exit_strategy', 'N/A')}")

        exit_reasons = pick.get("exit_reasons", [])
        if exit_reasons:
            with st.expander("Why this holding period?", expanded=False):
                for reason in exit_reasons:
                    st.markdown(f"- {reason}")

        st.markdown("---")

        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("Technical Score", f"{pick['technical_score']}/50")
        sc2.metric("Fundamental Score", f"{pick['fundamental_score']}/50")
        sc3.metric("Sentiment Score", f"{pick['sentiment_score']}/25")
        sh_s = pick.get("shariah_score")
        sh_v = pick.get("shariah_verdict", "N/A")
        if sh_s is not None:
            if sh_s >= 80:
                sh_color = "#2E7D32"
            elif sh_s >= 60:
                sh_color = "#E65100"
            elif sh_s >= 40:
                sh_color = "#BF360C"
            else:
                sh_color = "#C62828"
            sc4.markdown(
                f"**Shariah Compliance**<br>"
                f"<span style='font-size:1.4em; font-weight:bold; color:{sh_color};'>{sh_s:.0f}%</span><br>"
                f"<span style='font-size:0.85em; color:{sh_color};'>{sh_v}</span>",
                unsafe_allow_html=True,
            )
        else:
            sc4.metric("Shariah", "N/A")

        st.markdown("**Evidence & Reasoning**")

        tech_reasons = [r for r in pick["reasons"] if r["category"] == "Technical"]
        fund_reasons = [r for r in pick["reasons"] if r["category"] == "Fundamental"]
        sent_reasons = [r for r in pick["reasons"] if r["category"] == "Sentiment"]

        if tech_reasons:
            st.markdown("**Technical Analysis**")
            for r in tech_reasons:
                st.markdown(f"- **{r['signal']}**: {r['detail']}")

        if fund_reasons:
            st.markdown("**Fundamental Analysis**")
            for r in fund_reasons:
                st.markdown(f"- **{r['signal']}**: {r['detail']}")

        fund = pick.get("fundamentals", {})
        details_parts = []
        if fund.get("pe_ratio"):
            details_parts.append(f"P/E: {fund['pe_ratio']:.1f}")
        if fund.get("roe"):
            details_parts.append(f"ROE: {fund['roe']:.1%}")
        if fund.get("revenue_growth"):
            details_parts.append(f"Rev Growth: {fund['revenue_growth']:.1%}")
        if fund.get("profit_margin"):
            details_parts.append(f"Margin: {fund['profit_margin']:.1%}")
        if fund.get("debt_to_equity"):
            details_parts.append(f"D/E: {fund['debt_to_equity']:.0f}%")
        if details_parts:
            st.caption("Key Metrics: " + " | ".join(details_parts))

        if sent_reasons:
            st.markdown("**News Sentiment**")
            for r in sent_reasons:
                st.markdown(f"- **{r['signal']}**: {r['detail']}")

        articles = pick.get("articles", [])
        if articles:
            st.markdown("**Supporting News Articles**")
            for art in articles:
                sent_val = art.get("sentiment_score", 0)
                if sent_val >= 0.3:
                    badge = "🟢"
                elif sent_val >= 0:
                    badge = "🟡"
                elif sent_val >= -0.3:
                    badge = "🟠"
                else:
                    badge = "🔴"

                ts = art.get("timestamp")
                ts_str = ""
                if ts and pd.notna(ts):
                    try:
                        ts_str = pd.Timestamp(ts).strftime("%b %d, %Y")
                    except Exception:
                        ts_str = ""

                url = art.get("url", "")
                headline = art.get("headline", "")
                source = art.get("source", "")

                headline_link = f"[{headline}]({url})" if url else headline
                parts = [f"{badge} {headline_link}"]
                sub_parts = []
                if source:
                    sub_parts.append(source)
                if ts_str:
                    sub_parts.append(ts_str)
                sub_parts.append(f"Sentiment: {sent_val:+.3f}")
                parts.append(f"<sub>{' · '.join(sub_parts)}</sub>")
                st.markdown("  \n".join(parts), unsafe_allow_html=True)


def _bucket_pick(pick):
    hold_max = pick.get("hold_days_max", 0)
    if hold_max <= 3:
        return "Day Trade"
    elif hold_max <= 14:
        return "Week Trade"
    elif hold_max <= 90:
        return "Month Trade"
    else:
        return "Long-Term"


def _shariah_color(val):
    if not isinstance(val, (int, float)) or pd.isna(val):
        return "background-color: #F5F5F5; color: #757575"
    if val >= 80:
        return "background-color: #E8F5E9; color: #2E7D32"
    elif val >= 60:
        return "background-color: #FFF3E0; color: #E65100"
    elif val >= 40:
        return "background-color: #FBE9E7; color: #BF360C"
    else:
        return "background-color: #FFEBEE; color: #C62828"


def _build_horizon_table(picks_list, horizon_name, top_n=10):
    rows = []
    for i, p in enumerate(picks_list[:top_n]):
        row = {
            "#": i + 1,
            "Ticker": p["ticker"],
            "Company": p["name"],
            "Price": p["current_price"],
            "Target": p["target_price"],
            "Verdict": p["verdict"],
            "Hold": p.get("horizon", "N/A"),
            "Score": p["total_score"],
        }
        try:
            cp = float(p["current_price"]) if p["current_price"] else 0
            tp = float(p["target_price"]) if p["target_price"] else 0
            row["Upside %"] = (tp / cp - 1) * 100 if cp > 0 and tp > 0 else None
        except (TypeError, ValueError):
            row["Upside %"] = None
        sh_score = p.get("shariah_score")
        sh_verdict = p.get("shariah_verdict", "N/A")
        row["Shariah"] = sh_score if sh_score is not None else None
        row["Shariah Status"] = sh_verdict
        rows.append(row)
    if not rows:
        return None
    df = pd.DataFrame(rows)
    df = df.set_index("#")
    return df


def render_todays_picks():
    pick_tickers = DEFAULT_PICKS_TICKERS

    with st.spinner(f"Analyzing {len(pick_tickers)} tickers for today's picks..."):
        picks_list = rank_picks(pick_tickers)

    if not picks_list:
        st.warning("Could not generate picks. Try running the pipeline with different tickers.")
        return

    buy_picks = [p for p in picks_list if p.get("buy_now")]
    avoid_picks = [p for p in picks_list if not p.get("buy_now")]

    bucketed = {}
    for bk in HORIZON_BUCKETS:
        bucketed[bk] = []
    for p in buy_picks:
        bucket = _bucket_pick(p)
        bucketed[bucket].append(p)

    from datetime import datetime
    st.subheader("Market Snapshot")
    st.caption(f"Analysis date: {datetime.now().strftime('%B %d, %Y')} | {len(pick_tickers)} tickers analyzed")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Tickers Analyzed", len(pick_tickers))
    m2.metric("Day Trades", len(bucketed["Day Trade"]) + len(bucketed["Week Trade"]))
    m3.metric("Month Trades", len(bucketed["Month Trade"]))
    m4.metric("Long-Term Buys", len(bucketed["Long-Term"]))

    table_fmt = {
        "Price": "${:.2f}",
        "Target": "${:.2f}",
        "Score": "{:.0f}",
        "Upside %": "{:+.1f}%",
        "Shariah": "{:.0f}%",
    }

    def _style_table(df):
        return df.style.format(table_fmt, na_rep="N/A").map(
            _shariah_color, subset=["Shariah"]
        )

    st.markdown("---")
    st.subheader("Top 10 Day Trades")
    st.caption("Short-term momentum plays — day trades (1–3 days) and swing trades (3–14 days). Get in and out quickly.")
    day_picks = bucketed["Day Trade"] + bucketed["Week Trade"]
    day_df = _build_horizon_table(day_picks, "Day Trade")
    if day_df is not None:
        st.dataframe(_style_table(day_df), width="stretch")
        with st.expander("Detailed Day Trade Cards", expanded=False):
            for idx, pick in enumerate(day_picks[:10]):
                _render_pick_card(pick, rank=idx + 1, expanded=(idx < 2))
    else:
        st.info("No day trade picks found among the analyzed tickers right now.")

    st.markdown("---")
    st.subheader("Top 10 Month Trades")
    st.caption("Medium-term positions (2–12 weeks) — hold through catalysts, earnings, or trend continuation.")
    month_picks = bucketed["Month Trade"]
    month_df = _build_horizon_table(month_picks, "Month Trade")
    if month_df is not None:
        st.dataframe(_style_table(month_df), width="stretch")
        with st.expander("Detailed Month Trade Cards", expanded=False):
            for idx, pick in enumerate(month_picks[:10]):
                _render_pick_card(pick, rank=idx + 1, expanded=(idx < 2))
    else:
        st.info("No month trade picks found among the analyzed tickers right now.")

    st.markdown("---")
    st.subheader("Top 10 Long-Term Investments")
    st.caption("Buy and hold (3–12+ months) — strong fundamentals, analyst upside, and growth trajectory support long positions.")
    long_picks = bucketed["Long-Term"]
    long_df = _build_horizon_table(long_picks, "Long-Term")
    if long_df is not None:
        st.dataframe(_style_table(long_df), width="stretch")
        with st.expander("Detailed Long-Term Investment Cards", expanded=False):
            for idx, pick in enumerate(long_picks[:10]):
                _render_pick_card(pick, rank=idx + 1, expanded=(idx < 2))
    else:
        st.info("No long-term investment picks found among the analyzed tickers right now.")

    if avoid_picks:
        st.markdown("---")
        st.subheader("Avoid / Hold")
        st.caption("These do not currently meet buy criteria based on the combined technical, fundamental, and sentiment analysis.")
        for pick in avoid_picks:
            with st.expander(f"{pick['ticker']} — {pick['name']} | {pick['verdict']} (Score: {pick['total_score']})"):
                try:
                    st.markdown(f"**Current Price:** ${float(pick['current_price']):.2f}" if pick["current_price"] else "**Price:** N/A")
                except (TypeError, ValueError):
                    st.markdown("**Price:** N/A")
                st.markdown(f"**Should you buy?** No. {pick.get('exit_strategy', '')}")
                for r in pick["reasons"][:5]:
                    st.markdown(f"- **{r['signal']}** ({r['category']}): {r['detail']}")

    st.markdown("---")
    st.caption(
        "This analysis combines technical indicators (RSI, moving averages, momentum, volume), "
        "fundamental data (P/E, PEG, ROE, revenue growth, analyst targets from Yahoo Finance), "
        "and FinBERT-scored news sentiment. Scores are weighted: Technical (max 50), "
        "Fundamental (max 50), Sentiment (max 25). "
        "This is for research purposes only and does not constitute financial advice."
    )


page_tab1, page_tab2, page_tab3 = st.tabs(["Research & Analysis", "News & Sentiment", "Today's Picks"])

featured_data = None
raw_data = {}
spy_df = pd.DataFrame()

if run_research or run_button:
    featured_data, raw_data, spy_df = download_and_prepare()
    st.session_state["pipeline_ran"] = True
    st.session_state["pipeline_mode"] = "research" if run_research else "basic"

pipeline_ran = st.session_state.get("pipeline_ran", False)
pipeline_mode = st.session_state.get("pipeline_mode", None)

if featured_data is None:
    featured_data = st.session_state.get("featured_data")
if not raw_data:
    raw_data = st.session_state.get("raw_data", {})

with page_tab1:
    if run_research:
        use_mode = "unified" if model_mode == "Unified Model" else "per_stock"
        use_validation = "walk_forward" if validation_mode == "Walk-Forward" else "single_split"

        model_names = list(MODEL_CATALOG.keys())
        wf_label = f" (Walk-Forward: {train_window}d train / {test_window}d test)" if use_validation == "walk_forward" else ""

        with st.spinner(f"Running research pipeline across {len(model_names)} models{wf_label}..."):
            research_kwargs = {
                "featured_data": featured_data,
                "model_names": model_names,
                "mode": use_mode,
                "initial_capital": initial_capital,
                "transaction_cost": transaction_cost,
                "slippage": slippage,
                "max_exposure": max_exposure,
                "validation": use_validation,
            }
            if use_validation == "walk_forward":
                research_kwargs["train_window"] = train_window
                research_kwargs["test_window"] = test_window
            else:
                research_kwargs["test_size"] = test_size

            research_results = run_research_pipeline(**research_kwargs)

        if not research_results:
            st.error("No models produced valid results.")
            st.stop()

        leaderboard = build_leaderboard(research_results)
        best_model = leaderboard.iloc[0]["Model"]
        best_data = research_results[best_model]

        st.session_state["research_results"] = research_results
        st.session_state["leaderboard"] = leaderboard
        st.session_state["best_model"] = best_model
        st.session_state["best_signals"] = best_data["signals"]
        st.session_state["best_portfolio"] = best_data["portfolio"]
        st.session_state["tab1_tickers"] = tickers
        st.session_state["tab1_model_mode"] = model_mode
        st.session_state["tab1_shariah_standard"] = shariah_standard
        st.session_state["tab1_initial_capital"] = initial_capital
        st.session_state["tab1_max_exposure"] = max_exposure

    elif run_button:
        use_unified = model_mode == "Unified Model"
        use_wf = validation_mode == "Walk-Forward"

        if use_wf:
            if use_unified:
                st.info("Walk-forward validation uses per-stock models (unified walk-forward is not supported).")
            with st.spinner(f"Running walk-forward validation ({train_window}d train / {test_window}d test)..."):
                model_results = walk_forward_per_stock(
                    featured_data, model_name="RandomForest",
                    train_window=train_window, test_window=test_window,
                )
            signal_mode = "walk_forward"
        elif use_unified:
            with st.spinner("Training unified model..."):
                model_results = train_unified_model(featured_data, test_size)
            signal_mode = "unified"
        else:
            with st.spinner("Training per-stock models..."):
                model_results = train_per_stock(featured_data, test_size)
            signal_mode = "per_stock"

        with st.spinner("Generating signals & running backtest..."):
            signals_dict = generate_signals_universe(
                model_results, featured_data, mode=signal_mode,
            )
            portfolio_results = run_portfolio_backtest(
                featured_data, signals_dict,
                initial_capital=initial_capital,
                transaction_cost=transaction_cost,
                slippage=slippage,
                max_exposure=max_exposure,
            )

        st.session_state["basic_model_results"] = model_results
        st.session_state["basic_signals"] = signals_dict
        st.session_state["basic_portfolio"] = portfolio_results
        st.session_state["basic_model_mode"] = model_mode
        st.session_state["basic_validation_mode"] = validation_mode
        st.session_state["tab1_tickers"] = tickers
        st.session_state["tab1_shariah_standard"] = shariah_standard
        st.session_state["tab1_initial_capital"] = initial_capital
        st.session_state["tab1_max_exposure"] = max_exposure

    if pipeline_ran and pipeline_mode == "research" and st.session_state.get("research_results"):
        research_results = st.session_state["research_results"]
        leaderboard = st.session_state["leaderboard"]
        best_model = st.session_state["best_model"]
        saved_tickers = st.session_state.get("tab1_tickers", tickers)
        saved_model_mode = st.session_state.get("tab1_model_mode", model_mode)
        saved_shariah = st.session_state.get("tab1_shariah_standard", shariah_standard)
        saved_capital = st.session_state.get("tab1_initial_capital", initial_capital)
        saved_exposure = st.session_state.get("tab1_max_exposure", max_exposure)

        best_data = research_results[best_model]
        render_trade_summary(best_data["signals"], featured_data, best_data["portfolio"])
        render_shariah_compliance(saved_tickers, standard=saved_shariah)

        with st.expander("Raw Data Preview", expanded=False):
            rd = st.session_state.get("raw_data", {})
            for ticker_name, df in rd.items():
                st.markdown(f"**{ticker_name}** — {len(df)} rows")
                st.dataframe(df.tail(10), width="stretch")

        st.subheader("Strategy Leaderboard")
        format_dict = {
            "Accuracy (%)": "{:.2f}%",
            "Return (%)": "{:.2f}%",
            "Max Drawdown (%)": "{:.2f}%",
            "Win Rate (%)": "{:.1f}%",
            "Sharpe Ratio": "{:.3f}",
            "Trades": "{:,.0f}",
            "Costs ($)": "${:,.2f}",
        }
        if "Folds" in leaderboard.columns:
            format_dict["Folds"] = "{:.0f}"
        st.dataframe(
            leaderboard.style.format(format_dict).background_gradient(
                subset=["Sharpe Ratio"], cmap="RdYlGn"
            ),
            width="stretch",
        )

        st.subheader("Portfolio Value Comparison")
        fig_comp, ax_comp = plt.subplots(figsize=(14, 5))
        for idx, (name, data) in enumerate(research_results.items()):
            port_df = data["portfolio"]["portfolio_df"]
            ax_comp.plot(port_df.index, port_df["Total_Value"],
                         label=name, color=COLORS[idx % len(COLORS)], linewidth=1.5)
        ax_comp.axhline(saved_capital, color="gray", linestyle="--", linewidth=0.8, label="Initial Capital")
        ax_comp.set_ylabel("Portfolio Value ($)")
        ax_comp.set_title("Portfolio Value — All Strategies")
        ax_comp.legend()
        ax_comp.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        fig_comp.autofmt_xdate()
        plt.tight_layout()
        st.pyplot(fig_comp)

        st.subheader("Cumulative Returns Comparison")
        fig_ret, ax_ret = plt.subplots(figsize=(14, 4))
        for idx, (name, data) in enumerate(research_results.items()):
            port_df = data["portfolio"]["portfolio_df"]
            cum_ret = (1 + port_df["Portfolio_Return"]).cumprod()
            ax_ret.plot(port_df.index, cum_ret,
                        label=name, color=COLORS[idx % len(COLORS)], linewidth=1.5)
        ax_ret.set_ylabel("Cumulative Return")
        ax_ret.set_title("Cumulative Returns — All Strategies")
        ax_ret.legend()
        ax_ret.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        fig_ret.autofmt_xdate()
        plt.tight_layout()
        st.pyplot(fig_ret)

        st.subheader("Detailed Strategy Results")
        strategy_tabs = st.tabs(list(research_results.keys()))
        for tab, (name, data) in zip(strategy_tabs, research_results.items()):
            with tab:
                badge = " (Best)" if name == best_model else ""
                st.markdown(f"### {name}{badge}")

                mr = data["model_results"]
                skipped = mr.get("_skipped", [])
                if skipped:
                    st.warning(f"Skipped: {', '.join(skipped)}")

                if data.get("validation") == "walk_forward":
                    render_fold_metrics(mr)
                    render_model_details(mr, name)
                elif saved_model_mode == "Unified Model":
                    st.metric("Test Accuracy", f"{data['accuracy']:.2%}")
                    col1, col2 = st.columns(2)
                    with col1:
                        st.caption("Classification Report")
                        render_classification_report(mr["report"])
                    with col2:
                        render_model_details({"_unified": {"model": mr["model"]}}, name)
                else:
                    stock_results = {k: v for k, v in mr.items() if k != "_skipped"}
                    for tk, info in stock_results.items():
                        with st.expander(f"{tk} — Accuracy: {info['accuracy']:.2%}"):
                            st.metric("Test Accuracy", f"{info['accuracy']:.2%}")
                            c1, c2 = st.columns(2)
                            with c1:
                                st.caption("Classification Report")
                                render_classification_report(info["report"])
                            with c2:
                                render_model_details({tk: info}, tk)

                render_portfolio_results(data["portfolio"], saved_capital, saved_exposure)

    elif pipeline_ran and pipeline_mode == "basic" and st.session_state.get("basic_model_results"):
        model_results = st.session_state["basic_model_results"]
        signals_dict = st.session_state["basic_signals"]
        portfolio_results = st.session_state["basic_portfolio"]
        saved_model_mode = st.session_state.get("basic_model_mode", model_mode)
        saved_validation_mode = st.session_state.get("basic_validation_mode", validation_mode)
        saved_tickers = st.session_state.get("tab1_tickers", tickers)
        saved_shariah = st.session_state.get("tab1_shariah_standard", shariah_standard)
        saved_capital = st.session_state.get("tab1_initial_capital", initial_capital)
        saved_exposure = st.session_state.get("tab1_max_exposure", max_exposure)

        render_trade_summary(signals_dict, featured_data, portfolio_results)
        render_shariah_compliance(saved_tickers, standard=saved_shariah)

        with st.expander("Raw Data Preview", expanded=False):
            rd = st.session_state.get("raw_data", {})
            for ticker_name, df in rd.items():
                st.markdown(f"**{ticker_name}** — {len(df)} rows")
                st.dataframe(df.tail(10), width="stretch")

        skipped = model_results.get("_skipped", [])
        if skipped:
            st.warning(f"Skipped due to insufficient data: **{', '.join(skipped)}**")

        st.subheader("Model Performance")

        use_wf = saved_validation_mode == "Walk-Forward"
        use_unified = saved_model_mode == "Unified Model"

        if use_wf:
            render_fold_metrics(model_results)
            stock_results = {k: v for k, v in model_results.items() if k != "_skipped"}
            for ticker_name, info in stock_results.items():
                with st.expander(f"{ticker_name} — OOS Accuracy: {info['accuracy']:.2%} ({info['n_folds']} folds)"):
                    st.metric("Out-of-Sample Accuracy", f"{info['accuracy']:.2%}")
                    c1, c2 = st.columns(2)
                    with c1:
                        st.caption("Classification Report")
                        render_classification_report(info["report"])
                    with c2:
                        render_model_details({ticker_name: info})
        elif use_unified:
            st.metric("Unified Test Accuracy", f"{model_results['accuracy']:.2%}")
            col1, col2 = st.columns(2)
            with col1:
                st.caption("Classification Report")
                render_classification_report(model_results["report"])
            with col2:
                render_model_details({"_unified": {"model": model_results["model"]}}, "Unified")
        else:
            stock_results = {k: v for k, v in model_results.items() if k != "_skipped"}
            for ticker_name, info in stock_results.items():
                with st.expander(f"{ticker_name} — Accuracy: {info['accuracy']:.2%}"):
                    st.metric("Test Accuracy", f"{info['accuracy']:.2%}")
                    c1, c2 = st.columns(2)
                    with c1:
                        st.caption("Classification Report")
                        render_classification_report(info["report"])
                    with c2:
                        render_model_details({ticker_name: info}, ticker_name)

        render_portfolio_results(portfolio_results, saved_capital, saved_exposure)

    else:
        st.markdown(
            "<div style='text-align:center; margin-top:60px;'>"
            "<h2>Investing in a Halal Way</h2>"
            "<p style='font-size:0.9em; color:#888;'>A KASS Ventures Creation</p>"
            "</div>",
            unsafe_allow_html=True,
        )

with page_tab2:
    if pipeline_ran:
        render_news_sentiment()
    else:
        st.markdown(
            "<div style='text-align:center; margin-top:60px;'>"
            "<p style='font-size:1.1em; color:#888;'>Run the pipeline to see news headlines, sentiment analysis, and engineered features.</p>"
            "</div>",
            unsafe_allow_html=True,
        )

with page_tab3:
    render_todays_picks()
