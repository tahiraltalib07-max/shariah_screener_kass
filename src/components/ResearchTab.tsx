"use client";

import { useEffect, useState, useRef } from "react";
import { TrendingUp, Shield, BarChart3, Activity, AlertCircle, Loader2, CheckCircle, XCircle, ChevronDown, ChevronUp } from "lucide-react";
import { getApiUrl } from "@/lib/api";

interface AnalysisConfig {
  tickers: string[];
  timeframe: string;
  modelMode: string;
  validation: string;
  capital: number;
  shariahStandard: string;
}

interface ResearchResult {
  success: boolean;
  error?: string;
  tickers_analyzed: string[];
  download_errors: { ticker: string; error: string }[];
  leaderboard: Record<string, unknown>[];
  best_model: string;
  model_accuracy: Record<string, number>;
  portfolio_summary: {
    total_return: number;
    max_drawdown: number;
    win_rate: number;
    sharpe_ratio: number;
    total_trades: number;
    total_costs: number;
    initial_capital: number;
    final_value: number;
  };
  portfolio_curve: { date: string; value: number; cash: number; invested: number }[];
  per_stock: Record<string, {
    total_return: number;
    max_drawdown: number;
    win_rate: number;
    sharpe_ratio: number;
    total_trades: number;
    total_costs: number;
  }>;
  signals: Record<string, {
    buy_days: number;
    sell_days: number;
    avg_confidence: number;
    last_signal: string;
    last_confidence: number;
  }>;
  shariah: Record<string, {
    score: number;
    verdict: string;
    sector: string;
    industry: string;
    activity: { compliant: boolean; detail: string; flags: string[] };
    financials: { available: boolean; ratios: Record<string, number>; thresholds: Record<string, number>; flags: string[] };
  }>;
  validation: string;
}

function StatCard({ label, value, icon: Icon, color }: { label: string; value: string; icon: React.ElementType; color: string }) {
  return (
    <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs text-[var(--muted)]">{label}</span>
        <Icon size={16} className={color} />
      </div>
      <p className="text-2xl font-bold">{value}</p>
    </div>
  );
}

function deriveSignalLabel(sig: { last_signal: string; last_confidence: number; avg_confidence: number }) {
  if (sig.last_signal === "BUY") {
    if (sig.last_confidence >= 0.6) return "Buy";
    return "Hold";
  }
  if (sig.last_confidence >= 0.6) return "Sell";
  return "Hold";
}

function signalStyle(label: string) {
  if (label === "Buy") return "bg-[var(--green)]/15 text-[var(--green)]";
  if (label === "Sell") return "bg-[var(--red)]/15 text-[var(--red)]";
  return "bg-yellow-400/15 text-yellow-400";
}

function shariahColor(verdict: string) {
  if (verdict === "Compliant") return "text-[var(--green)]";
  if (verdict === "Marginally Compliant") return "text-yellow-400";
  if (verdict === "Non-Compliant") return "text-[var(--red)]";
  return "text-[var(--muted)]";
}

function shariahScoreColor(score: number) {
  if (score >= 80) return "text-[var(--green)]";
  if (score >= 60) return "text-yellow-400";
  if (score >= 40) return "text-orange-400";
  return "text-[var(--red)]";
}

const SHARIAH_KEY = [
  { range: "80 – 100%", label: "Compliant", color: "text-[var(--green)]", desc: "Passes all business activity and financial ratio screens" },
  { range: "60 – 79%", label: "Marginally Compliant", color: "text-yellow-400", desc: "Near thresholds — one or more ratios are close to limits" },
  { range: "40 – 59%", label: "Questionable", color: "text-orange-400", desc: "Consult an Islamic scholar — ratios exceed some thresholds" },
  { range: "0 – 39%", label: "Non-Compliant", color: "text-[var(--red)]", desc: "Prohibited activity or financial ratios significantly exceed limits" },
];

export default function ResearchTab({ config }: { config: AnalysisConfig }) {
  const [data, setData] = useState<ResearchResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [shariahKeyOpen, setShariahKeyOpen] = useState(false);
  const hasRun = useRef(false);

  useEffect(() => {
    if (hasRun.current) return;
    hasRun.current = true;
    setLoading(true);
    setError(null);

    fetch(getApiUrl("/api/research/run"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(config),
    })
      .then(async (res) => {
        const json = await res.json();
        if (!res.ok || json.error) {
          throw new Error(json.error || "Research pipeline failed");
        }
        setData(json);
      })
      .catch((err) => {
        setError(err.message);
      })
      .finally(() => {
        setLoading(false);
      });
  }, [config]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-4">
        <Loader2 size={40} className="animate-spin text-[var(--accent)]" />
        <div className="text-center">
          <h3 className="text-lg font-semibold mb-1">Running Analysis Pipeline</h3>
          <p className="text-sm text-[var(--muted)]">
            Downloading market data, computing features, training ML models,
            generating signals, and running backtests...
          </p>
          <p className="text-xs text-[var(--muted)] mt-2">This may take 1-3 minutes depending on the number of tickers.</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-4">
        <AlertCircle size={40} className="text-[var(--red)]" />
        <div className="text-center">
          <h3 className="text-lg font-semibold mb-1">Analysis Failed</h3>
          <p className="text-sm text-[var(--red)]">{error}</p>
        </div>
      </div>
    );
  }

  if (!data) return null;

  const ps = data.portfolio_summary;
  const signals = data.signals;
  const shariah = data.shariah;

  const signalLabels = Object.entries(signals).map(([tk, sig]) => ({
    ticker: tk,
    label: deriveSignalLabel(sig),
    sig,
  }));
  const buyCount = signalLabels.filter((s) => s.label === "Buy").length;
  const holdCount = signalLabels.filter((s) => s.label === "Hold").length;
  const sellCount = signalLabels.filter((s) => s.label === "Sell").length;

  let overallSignal = "Hold";
  if (buyCount > sellCount && buyCount >= holdCount) overallSignal = "Buy";
  else if (sellCount > buyCount && sellCount >= holdCount) overallSignal = "Sell";

  const shariahScores = Object.values(shariah).map((s) => s.score ?? 0);
  const avgShariahScore = shariahScores.length > 0 ? shariahScores.reduce((a, b) => a + b, 0) / shariahScores.length : 0;

  const bestAccuracy = Math.max(...Object.values(data.model_accuracy).map(v => v * 100));

  return (
    <div className="space-y-8">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-[var(--muted)]">Overall Signal</span>
            <TrendingUp size={16} className="text-[var(--green)]" />
          </div>
          <p className={`text-2xl font-bold ${overallSignal === "Buy" ? "text-[var(--green)]" : overallSignal === "Sell" ? "text-[var(--red)]" : "text-yellow-400"}`}>
            {overallSignal}
          </p>
          <p className="text-[10px] text-[var(--muted)] mt-1">{buyCount} buy · {holdCount} hold · {sellCount} sell</p>
        </div>
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-[var(--muted)]">Shariah Score</span>
            <Shield size={16} className="text-[var(--accent)]" />
          </div>
          <p className={`text-2xl font-bold ${shariahScoreColor(avgShariahScore)}`}>
            {avgShariahScore.toFixed(0)}%
          </p>
          <p className="text-[10px] text-[var(--muted)] mt-1">Average across {shariahScores.length} tickers</p>
        </div>
        <StatCard label="Best Model Accuracy" value={`${bestAccuracy.toFixed(1)}%`} icon={BarChart3} color="text-blue-400" />
        <StatCard label="Sharpe Ratio" value={ps.sharpe_ratio?.toFixed(2) ?? "—"} icon={Activity} color="text-purple-400" />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <p className="text-xs text-[var(--muted)] mb-1">Portfolio Return</p>
          <p className={`text-2xl font-bold ${ps.total_return >= 0 ? "text-[var(--green)]" : "text-[var(--red)]"}`}>
            {ps.total_return >= 0 ? "+" : ""}{ps.total_return?.toFixed(2)}%
          </p>
          <p className="text-xs text-[var(--muted)] mt-1">${config.capital.toLocaleString()} → ${ps.final_value?.toLocaleString(undefined, { maximumFractionDigits: 0 })}</p>
        </div>
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <p className="text-xs text-[var(--muted)] mb-1">Max Drawdown</p>
          <p className="text-2xl font-bold text-[var(--red)]">{ps.max_drawdown?.toFixed(2)}%</p>
          <p className="text-xs text-[var(--muted)] mt-1">Win Rate: {ps.win_rate?.toFixed(1)}%</p>
        </div>
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <p className="text-xs text-[var(--muted)] mb-1">Total Trades</p>
          <p className="text-2xl font-bold">{ps.total_trades}</p>
          <p className="text-xs text-[var(--muted)] mt-1">Costs: ${ps.total_costs?.toFixed(2)}</p>
        </div>
      </div>

      <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-6">
        <h3 className="text-sm font-medium mb-4">Model Leaderboard — Best: {data.best_model}</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-[var(--muted)] border-b border-[var(--card-border)]">
                <th className="pb-2 pr-4">Model</th>
                <th className="pb-2 pr-4 text-right">Accuracy</th>
                <th className="pb-2 pr-4 text-right">Return</th>
                <th className="pb-2 pr-4 text-right">Drawdown</th>
                <th className="pb-2 pr-4 text-right">Win Rate</th>
                <th className="pb-2 pr-4 text-right">Sharpe</th>
                <th className="pb-2 text-right">Trades</th>
              </tr>
            </thead>
            <tbody>
              {data.leaderboard.map((row, i) => (
                <tr key={i} className={`border-b border-[var(--card-border)]/50 ${String(row["Model"]) === data.best_model ? "bg-[var(--accent)]/5" : ""}`}>
                  <td className="py-2 pr-4 font-medium">{String(row["Model"])}</td>
                  <td className="py-2 pr-4 text-right">{Number(row["Accuracy (%)"]).toFixed(1)}%</td>
                  <td className={`py-2 pr-4 text-right ${Number(row["Return (%)"]) >= 0 ? "text-[var(--green)]" : "text-[var(--red)]"}`}>
                    {Number(row["Return (%)"]) >= 0 ? "+" : ""}{Number(row["Return (%)"]).toFixed(2)}%
                  </td>
                  <td className="py-2 pr-4 text-right text-[var(--red)]">{Number(row["Max Drawdown (%)"]).toFixed(2)}%</td>
                  <td className="py-2 pr-4 text-right">{Number(row["Win Rate (%)"]).toFixed(1)}%</td>
                  <td className="py-2 pr-4 text-right">{Number(row["Sharpe Ratio"]).toFixed(2)}</td>
                  <td className="py-2 text-right">{Number(row["Trades"])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-6">
          <h3 className="text-sm font-medium mb-4">Trade Signals ({data.best_model})</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-[var(--muted)] border-b border-[var(--card-border)]">
                  <th className="pb-2 pr-3">Ticker</th>
                  <th className="pb-2 pr-3">Signal</th>
                  <th className="pb-2 pr-3 text-right">Confidence</th>
                  <th className="pb-2 pr-3 text-right">BUY Days</th>
                  <th className="pb-2 text-right">SELL Days</th>
                </tr>
              </thead>
              <tbody>
                {signalLabels.map(({ ticker, label, sig }) => (
                  <tr key={ticker} className="border-b border-[var(--card-border)]/50">
                    <td className="py-2 pr-3 font-medium">{ticker}</td>
                    <td className="py-2 pr-3">
                      <span className={`px-2 py-0.5 rounded text-xs font-medium ${signalStyle(label)}`}>
                        {label}
                      </span>
                    </td>
                    <td className="py-2 pr-3 text-right">{(sig.last_confidence * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-3 text-right text-[var(--green)]">{sig.buy_days}</td>
                    <td className="py-2 text-right text-[var(--red)]">{sig.sell_days}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-medium">Shariah Compliance ({config.shariahStandard})</h3>
            <button
              onClick={() => setShariahKeyOpen(!shariahKeyOpen)}
              className="flex items-center gap-1 px-2 py-1 text-[10px] text-[var(--muted)] bg-[var(--background)] border border-[var(--card-border)] rounded-lg hover:border-[var(--accent)]/50 transition-colors"
            >
              Score Key
              {shariahKeyOpen ? <ChevronUp size={10} /> : <ChevronDown size={10} />}
            </button>
          </div>

          {shariahKeyOpen && (
            <div className="mb-4 p-3 bg-[var(--background)] rounded-lg border border-[var(--card-border)]">
              <div className="space-y-2">
                {SHARIAH_KEY.map((item) => (
                  <div key={item.range} className="flex items-start gap-2">
                    <span className={`text-xs font-semibold min-w-[70px] ${item.color}`}>{item.range}</span>
                    <div>
                      <span className={`text-xs font-medium ${item.color}`}>{item.label}</span>
                      <p className="text-[10px] text-[var(--muted)]">{item.desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-[var(--muted)] border-b border-[var(--card-border)]">
                  <th className="pb-2 pr-3">Ticker</th>
                  <th className="pb-2 pr-3">Verdict</th>
                  <th className="pb-2 pr-3 text-right">Score</th>
                  <th className="pb-2">Sector</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(shariah).map(([tk, sh]) => (
                  <tr key={tk} className="border-b border-[var(--card-border)]/50">
                    <td className="py-2 pr-3 font-medium">{tk}</td>
                    <td className="py-2 pr-3">
                      <span className={`flex items-center gap-1 text-xs font-medium ${shariahColor(sh.verdict)}`}>
                        {sh.verdict === "Compliant" ? <CheckCircle size={12} /> : sh.verdict === "Non-Compliant" ? <XCircle size={12} /> : <AlertCircle size={12} />}
                        {sh.verdict}
                      </span>
                    </td>
                    <td className={`py-2 pr-3 text-right font-medium ${shariahScoreColor(sh.score ?? 0)}`}>{sh.score?.toFixed(0)}%</td>
                    <td className="py-2 text-xs text-[var(--muted)]">{sh.sector}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-6">
        <h3 className="text-sm font-medium mb-4">Per-Stock Performance</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-[var(--muted)] border-b border-[var(--card-border)]">
                <th className="pb-2 pr-4">Ticker</th>
                <th className="pb-2 pr-4 text-right">Return</th>
                <th className="pb-2 pr-4 text-right">Drawdown</th>
                <th className="pb-2 pr-4 text-right">Win Rate</th>
                <th className="pb-2 pr-4 text-right">Sharpe</th>
                <th className="pb-2 text-right">Trades</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(data.per_stock).map(([tk, ps]) => (
                <tr key={tk} className="border-b border-[var(--card-border)]/50">
                  <td className="py-2 pr-4 font-medium">{tk}</td>
                  <td className={`py-2 pr-4 text-right ${ps.total_return >= 0 ? "text-[var(--green)]" : "text-[var(--red)]"}`}>
                    {ps.total_return >= 0 ? "+" : ""}{ps.total_return?.toFixed(2)}%
                  </td>
                  <td className="py-2 pr-4 text-right text-[var(--red)]">{ps.max_drawdown?.toFixed(2)}%</td>
                  <td className="py-2 pr-4 text-right">{ps.win_rate?.toFixed(1)}%</td>
                  <td className="py-2 pr-4 text-right">{ps.sharpe_ratio?.toFixed(2)}</td>
                  <td className="py-2 text-right">{ps.total_trades}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {data.portfolio_curve.length > 0 && (
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-6">
          <h3 className="text-sm font-medium mb-4">Portfolio Equity Curve</h3>
          <div className="h-64 flex items-end gap-px">
            {(() => {
              const curve = data.portfolio_curve;
              const values = curve.map((p) => p.value);
              const min = Math.min(...values);
              const max = Math.max(...values);
              const range = max - min || 1;
              const step = Math.max(1, Math.floor(curve.length / 120));
              const sampled = curve.filter((_, i) => i % step === 0 || i === curve.length - 1);

              return sampled.map((point, i) => {
                const height = ((point.value - min) / range) * 100;
                const isPositive = point.value >= config.capital;
                return (
                  <div
                    key={i}
                    className="flex-1 min-w-[2px] rounded-t-sm transition-all group relative"
                    style={{
                      height: `${Math.max(2, height)}%`,
                      backgroundColor: isPositive ? "var(--green)" : "var(--red)",
                      opacity: 0.7,
                    }}
                  >
                    <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 hidden group-hover:block bg-[var(--card)] border border-[var(--card-border)] rounded px-2 py-1 text-[10px] whitespace-nowrap z-10">
                      {point.date}: ${point.value?.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                    </div>
                  </div>
                );
              });
            })()}
          </div>
          <div className="flex justify-between mt-2 text-[10px] text-[var(--muted)]">
            <span>{data.portfolio_curve[0]?.date}</span>
            <span>{data.portfolio_curve[data.portfolio_curve.length - 1]?.date}</span>
          </div>
        </div>
      )}

      {data.download_errors.length > 0 && (
        <div className="bg-[var(--card)] border border-[var(--orange)]/30 rounded-xl p-4">
          <p className="text-xs text-[var(--orange)] font-medium mb-2">Download Warnings</p>
          {data.download_errors.map((e, i) => (
            <p key={i} className="text-xs text-[var(--muted)]">{e.ticker}: {e.error}</p>
          ))}
        </div>
      )}
    </div>
  );
}
