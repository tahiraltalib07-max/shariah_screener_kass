"use client";

import { useState } from "react";
import { Search, X, ChevronDown, ChevronUp, Play, Info } from "lucide-react";

const POPULAR_TICKERS = [
  { symbol: "AAPL", name: "Apple" },
  { symbol: "MSFT", name: "Microsoft" },
  { symbol: "GOOGL", name: "Alphabet" },
  { symbol: "AMZN", name: "Amazon" },
  { symbol: "NVDA", name: "NVIDIA" },
  { symbol: "META", name: "Meta" },
  { symbol: "TSLA", name: "Tesla" },
  { symbol: "JPM", name: "JPMorgan" },
  { symbol: "V", name: "Visa" },
  { symbol: "JNJ", name: "Johnson & Johnson" },
  { symbol: "BRK-B", name: "Berkshire" },
  { symbol: "UNH", name: "UnitedHealth" },
  { symbol: "LLY", name: "Eli Lilly" },
  { symbol: "XOM", name: "ExxonMobil" },
  { symbol: "HD", name: "Home Depot" },
];

const TIMEFRAMES = [
  { label: "1 Month", value: "1mo", description: "Recent trends only" },
  { label: "3 Months", value: "3mo", description: "Short-term patterns" },
  { label: "6 Months", value: "6mo", description: "Medium-term analysis" },
  { label: "1 Year", value: "1y", description: "Recommended default" },
  { label: "2 Years", value: "2y", description: "Extended history" },
  { label: "5 Years", value: "5y", description: "Full market cycles" },
];

interface AnalysisSetupProps {
  onRun: (config: {
    tickers: string[];
    timeframe: string;
    modelMode: string;
    validation: string;
    capital: number;
    shariahStandard: string;
  }) => void;
}

export default function AnalysisSetup({ onRun }: AnalysisSetupProps) {
  const [selectedTickers, setSelectedTickers] = useState<string[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [customTicker, setCustomTicker] = useState("");
  const [timeframe, setTimeframe] = useState("1y");
  const [modelMode, setModelMode] = useState("per_stock");
  const [validation, setValidation] = useState("single");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [capital, setCapital] = useState(100000);
  const [shariahStandard, setShariahStandard] = useState("MSCI");

  const filteredTickers = POPULAR_TICKERS.filter(
    (t) =>
      (t.symbol.toLowerCase().includes(searchQuery.toLowerCase()) ||
        t.name.toLowerCase().includes(searchQuery.toLowerCase())) &&
      !selectedTickers.includes(t.symbol)
  );

  const addTicker = (symbol: string) => {
    if (selectedTickers.length >= 10) return;
    if (!selectedTickers.includes(symbol)) {
      setSelectedTickers([...selectedTickers, symbol]);
    }
    setSearchQuery("");
  };

  const removeTicker = (symbol: string) => {
    setSelectedTickers(selectedTickers.filter((t) => t !== symbol));
  };

  const addCustomTicker = () => {
    const t = customTicker.trim().toUpperCase();
    if (t && !selectedTickers.includes(t) && selectedTickers.length < 10) {
      setSelectedTickers([...selectedTickers, t]);
      setCustomTicker("");
    }
  };

  const handleRun = () => {
    onRun({
      tickers: selectedTickers,
      timeframe,
      modelMode,
      validation,
      capital,
      shariahStandard,
    });
  };

  return (
    <div className="max-w-4xl mx-auto space-y-10">
      <div>
        <div className="flex items-center gap-3 mb-1">
          <span className="flex items-center justify-center w-8 h-8 rounded-full bg-[var(--accent)] text-black text-sm font-bold">1</span>
          <h2 className="text-xl font-semibold">Pick Your Stocks</h2>
        </div>
        <p className="text-sm text-[var(--muted)] ml-11 mb-6">
          Select up to 10 stocks to analyze. Click a ticker to add it, or type a custom symbol below.
        </p>

        <div className="ml-11">
          <div className="relative mb-4">
            <Search size={16} className="absolute left-3 top-3 text-[var(--muted)]" />
            <input
              type="text"
              placeholder="Search by ticker or company name..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-10 pr-4 py-2.5 bg-[var(--card)] border border-[var(--card-border)] rounded-xl text-sm focus:outline-none focus:border-[var(--accent)] transition-colors"
            />
          </div>

          {selectedTickers.length > 0 && (
            <div className="mb-4">
              <p className="text-xs text-[var(--muted)] mb-2">Selected ({selectedTickers.length}/10)</p>
              <div className="flex flex-wrap gap-2">
                {selectedTickers.map((ticker) => (
                  <span
                    key={ticker}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-[var(--accent)]/15 text-[var(--accent)] rounded-lg text-sm font-medium"
                  >
                    {ticker}
                    <button onClick={() => removeTicker(ticker)} className="hover:text-white transition-colors">
                      <X size={14} />
                    </button>
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-3 sm:grid-cols-5 gap-2 mb-4">
            {(searchQuery ? filteredTickers : POPULAR_TICKERS.filter((t) => !selectedTickers.includes(t.symbol))).map((ticker) => (
              <button
                key={ticker.symbol}
                onClick={() => addTicker(ticker.symbol)}
                disabled={selectedTickers.length >= 10}
                className="flex flex-col items-center p-3 bg-[var(--card)] border border-[var(--card-border)] rounded-xl hover:border-[var(--accent)] transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <span className="text-sm font-semibold">{ticker.symbol}</span>
                <span className="text-[10px] text-[var(--muted)] mt-0.5">{ticker.name}</span>
              </button>
            ))}
          </div>

          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Custom ticker (e.g. SOFI)"
              value={customTicker}
              onChange={(e) => setCustomTicker(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && addCustomTicker()}
              className="flex-1 px-4 py-2.5 bg-[var(--card)] border border-[var(--card-border)] rounded-xl text-sm focus:outline-none focus:border-[var(--accent)] transition-colors"
            />
            <button
              onClick={addCustomTicker}
              disabled={!customTicker.trim() || selectedTickers.length >= 10}
              className="px-5 py-2.5 bg-[var(--card-border)] rounded-xl text-sm font-medium hover:bg-[var(--muted)]/30 transition-colors disabled:opacity-40"
            >
              Add
            </button>
          </div>

          {selectedTickers.length >= 10 && (
            <p className="text-xs text-[var(--orange)] mt-2">Maximum 10 tickers reached</p>
          )}
        </div>
      </div>

      <div className={selectedTickers.length === 0 ? "opacity-40 pointer-events-none" : ""}>
        <div className="flex items-center gap-3 mb-1">
          <span className="flex items-center justify-center w-8 h-8 rounded-full bg-[var(--accent)] text-black text-sm font-bold">2</span>
          <h2 className="text-xl font-semibold">Configure Analysis</h2>
        </div>
        <p className="text-sm text-[var(--muted)] ml-11 mb-6">
          Choose how you want the models to analyze your selected stocks.
        </p>

        <div className="ml-11 grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-5">
            <label className="text-sm font-medium mb-1 block">Timeframe</label>
            <p className="text-xs text-[var(--muted)] mb-3">How much historical data to use for training</p>
            <div className="grid grid-cols-3 gap-2">
              {TIMEFRAMES.map((tf) => (
                <button
                  key={tf.value}
                  onClick={() => setTimeframe(tf.value)}
                  className={`py-2 px-2 rounded-lg text-xs font-medium transition-colors ${
                    timeframe === tf.value
                      ? "bg-[var(--accent)] text-black"
                      : "bg-[var(--background)] border border-[var(--card-border)] hover:border-[var(--accent)]/50"
                  }`}
                >
                  {tf.label}
                </button>
              ))}
            </div>
          </div>

          <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-5">
            <label className="text-sm font-medium mb-1 block">Training Mode</label>
            <p className="text-xs text-[var(--muted)] mb-3">Train a separate model per stock, or one model for all</p>
            <div className="flex gap-2">
              <button
                onClick={() => setModelMode("per_stock")}
                className={`flex-1 py-2.5 rounded-lg text-xs font-medium transition-colors ${
                  modelMode === "per_stock"
                    ? "bg-[var(--accent)] text-black"
                    : "bg-[var(--background)] border border-[var(--card-border)] hover:border-[var(--accent)]/50"
                }`}
              >
                Per-Stock
              </button>
              <button
                onClick={() => setModelMode("unified")}
                className={`flex-1 py-2.5 rounded-lg text-xs font-medium transition-colors ${
                  modelMode === "unified"
                    ? "bg-[var(--accent)] text-black"
                    : "bg-[var(--background)] border border-[var(--card-border)] hover:border-[var(--accent)]/50"
                }`}
              >
                Unified
              </button>
            </div>
          </div>

          <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-5">
            <label className="text-sm font-medium mb-1 block">Validation Method</label>
            <p className="text-xs text-[var(--muted)] mb-3">How to evaluate model accuracy before generating signals</p>
            <div className="flex gap-2">
              <button
                onClick={() => setValidation("single")}
                className={`flex-1 py-2.5 rounded-lg text-xs font-medium transition-colors ${
                  validation === "single"
                    ? "bg-[var(--accent)] text-black"
                    : "bg-[var(--background)] border border-[var(--card-border)] hover:border-[var(--accent)]/50"
                }`}
              >
                Single Split
              </button>
              <button
                onClick={() => setValidation("walk_forward")}
                className={`flex-1 py-2.5 rounded-lg text-xs font-medium transition-colors ${
                  validation === "walk_forward"
                    ? "bg-[var(--accent)] text-black"
                    : "bg-[var(--background)] border border-[var(--card-border)] hover:border-[var(--accent)]/50"
                }`}
              >
                Walk-Forward
              </button>
            </div>
          </div>

          <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-5">
            <button
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="flex items-center justify-between w-full"
            >
              <div>
                <p className="text-sm font-medium text-left">Advanced Settings</p>
                <p className="text-xs text-[var(--muted)] text-left">Capital and Shariah screening</p>
              </div>
              {showAdvanced ? <ChevronUp size={16} className="text-[var(--muted)]" /> : <ChevronDown size={16} className="text-[var(--muted)]" />}
            </button>

            {showAdvanced && (
              <div className="mt-4 space-y-3 pt-3 border-t border-[var(--card-border)]">
                <div>
                  <label className="text-xs text-[var(--muted)] mb-1 block">Initial Capital ($)</label>
                  <input
                    type="number"
                    value={capital}
                    onChange={(e) => setCapital(Number(e.target.value))}
                    className="w-full px-3 py-2 bg-[var(--background)] border border-[var(--card-border)] rounded-lg text-sm focus:outline-none focus:border-[var(--accent)]"
                  />
                </div>
                <div>
                  <label className="text-xs text-[var(--muted)] mb-1 block">Shariah Standard</label>
                  <select
                    value={shariahStandard}
                    onChange={(e) => setShariahStandard(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--background)] border border-[var(--card-border)] rounded-lg text-sm focus:outline-none focus:border-[var(--accent)]"
                  >
                    <option value="MSCI">MSCI Islamic Index</option>
                    <option value="AAOIFI">AAOIFI Standards</option>
                  </select>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      <div className={selectedTickers.length === 0 ? "opacity-40 pointer-events-none" : ""}>
        <div className="flex items-center gap-3 mb-1">
          <span className="flex items-center justify-center w-8 h-8 rounded-full bg-[var(--accent)] text-black text-sm font-bold">3</span>
          <h2 className="text-xl font-semibold">Run Analysis</h2>
        </div>
        <p className="text-sm text-[var(--muted)] ml-11 mb-6">
          Launch the ML pipeline to generate trade signals, backtest results, and Shariah compliance reports.
        </p>

        <div className="ml-11">
          <button
            onClick={handleRun}
            disabled={selectedTickers.length === 0}
            className="w-full md:w-auto px-10 py-3.5 bg-[var(--accent)] text-black font-semibold rounded-xl hover:bg-[var(--accent-light)] transition-colors flex items-center justify-center gap-2 text-base disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <Play size={18} />
            Run Analysis on {selectedTickers.length} {selectedTickers.length === 1 ? "Stock" : "Stocks"}
          </button>

          <div className="flex items-start gap-2 mt-3">
            <Info size={14} className="text-[var(--muted)] flex-shrink-0 mt-0.5" />
            <p className="text-xs text-[var(--muted)]">
              This will download market data, compute features, train ML models, and generate predictions.
              Results will appear in the Research, News, and Picks tabs.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
