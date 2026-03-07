"use client";

import { useState, useEffect, useCallback } from "react";
import Header from "@/components/Header";
import { useUser } from "@clerk/nextjs";
import { getApiUrl } from "@/lib/api";
import { useRouter } from "next/navigation";
import {
  TrendingUp,
  TrendingDown,
  DollarSign,
  Activity,
  Play,
  Square,
  RotateCcw,
  RefreshCw,
  ArrowUpRight,
  ArrowDownRight,
} from "lucide-react";

interface Position {
  ticker: string;
  shares: number;
  avg_entry: number;
  current_price: number | null;
  unrealized_pnl: number;
}

interface Simulation {
  id: number;
  strategy_name: string;
  display_name: string;
  status: string;
  initial_capital: number;
  current_cash: number;
  portfolio_value: number;
  total_pnl: number;
  pnl_pct: number;
  total_trades: number;
  open_positions: number;
  positions: Position[];
  start_date: string;
  end_date: string;
  commit_hash: string;
  updated_at: string | null;
}

interface Trade {
  id: number;
  strategy: string;
  ticker: string;
  action: string;
  shares: number;
  price: number;
  total_value: number;
  confidence: number | null;
  reasoning: string | null;
  timestamp: string;
}

interface Snapshot {
  timestamp: string;
  cash: number;
  portfolio_value: number;
  total_pnl: number;
  pnl_pct: number;
  num_positions: number;
}

const STRATEGY_COLORS: Record<string, string> = {
  day_trades: "#3b82f6",
  all_categories: "#10b981",
  ai_best: "#f59e0b",
};

const STRATEGY_LABELS: Record<string, string> = {
  day_trades: "Day Trades Top 10",
  all_categories: "All Categories",
  ai_best: "AI Best Performer",
};

export default function PaperTradingPage() {
  const { user, isLoaded } = useUser();
  const router = useRouter();
  const isAdmin = user?.publicMetadata?.role === "admin";

  const [simulations, setSimulations] = useState<Simulation[]>([]);
  const [trades, setTrades] = useState<Trade[]>([]);
  const [snapshots, setSnapshots] = useState<Record<string, Snapshot[]>>({});
  const [traderRunning, setTraderRunning] = useState(false);
  const [marketOpen, setMarketOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filterStrategy, setFilterStrategy] = useState<string>("all");
  const [filterAction, setFilterAction] = useState<string>("all");
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [lastRefresh, setLastRefresh] = useState<Date | null>(null);

  const fetchData = useCallback(async () => {
    try {
      const [statusRes, tradesRes, snapshotsRes] = await Promise.all([
        fetch(getApiUrl("/api/paper-trading/status")),
        fetch(getApiUrl("/api/paper-trading/trades?limit=500")),
        fetch(getApiUrl("/api/paper-trading/snapshots")),
      ]);

      const statusData = await statusRes.json();
      const tradesData = await tradesRes.json();
      const snapshotsData = await snapshotsRes.json();

      if (statusData.success) {
        setSimulations(statusData.simulations);
        setTraderRunning(statusData.trader_running);
        setMarketOpen(statusData.market_open);
      }
      if (tradesData.success) {
        setTrades(tradesData.trades);
      }
      if (snapshotsData.success) {
        setSnapshots(snapshotsData.snapshots);
      }

      setError(null);
      setLastRefresh(new Date());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to fetch data");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isLoaded && !isAdmin) {
      router.push("/dashboard");
      return;
    }
    if (isLoaded && isAdmin) {
      fetchData();
    }
  }, [isLoaded, isAdmin, router, fetchData]);

  useEffect(() => {
    if (!autoRefresh || !isAdmin) return;
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, [autoRefresh, isAdmin, fetchData]);

  const handleControl = async (action: string) => {
    try {
      const res = await fetch(getApiUrl("/api/paper-trading/control"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action }),
      });
      const data = await res.json();
      if (data.success) {
        setTimeout(fetchData, 1000);
      } else {
        setError(data.error);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Control action failed");
    }
  };

  const filteredTrades = trades.filter((t) => {
    if (filterStrategy !== "all" && t.strategy !== filterStrategy) return false;
    if (filterAction !== "all" && t.action !== filterAction) return false;
    return true;
  });

  const totalPnl = simulations.reduce((sum, s) => sum + s.total_pnl, 0);
  const totalValue = simulations.reduce((sum, s) => sum + s.portfolio_value, 0);
  const totalTrades = simulations.reduce((sum, s) => sum + s.total_trades, 0);

  if (!isLoaded) return null;
  if (!isAdmin) return null;

  return (
    <div className="min-h-screen bg-[var(--background)]">
      <Header />

      <main className="max-w-[1400px] mx-auto p-6 space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold">Paper Trading Dashboard</h2>
            <p className="text-sm text-[var(--muted)] mt-1">
              March 9–13, 2026 | $1,000 per strategy |{" "}
              <span className={marketOpen ? "text-green-400" : "text-red-400"}>
                Market {marketOpen ? "Open" : "Closed"}
              </span>
              {" | "}
              <span className={traderRunning ? "text-green-400" : "text-red-400"}>
                Trader {traderRunning ? "Running" : "Stopped"}
              </span>
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => handleControl("start")}
              className="flex items-center gap-1 px-3 py-1.5 bg-green-600 hover:bg-green-500 text-white text-xs rounded transition-colors"
            >
              <Play size={12} /> Start
            </button>
            <button
              onClick={() => handleControl("stop")}
              className="flex items-center gap-1 px-3 py-1.5 bg-red-600 hover:bg-red-500 text-white text-xs rounded transition-colors"
            >
              <Square size={12} /> Stop
            </button>
            <button
              onClick={() => {
                if (confirm("Reset all simulations? This deletes all trade data.")) {
                  handleControl("reset");
                }
              }}
              className="flex items-center gap-1 px-3 py-1.5 bg-orange-600 hover:bg-orange-500 text-white text-xs rounded transition-colors"
            >
              <RotateCcw size={12} /> Reset
            </button>
            <button
              onClick={fetchData}
              className="flex items-center gap-1 px-3 py-1.5 bg-[var(--card)] border border-[var(--card-border)] text-[var(--foreground)] text-xs rounded transition-colors hover:bg-[var(--card-border)]"
            >
              <RefreshCw size={12} /> Refresh
            </button>
            <label className="flex items-center gap-1 text-xs text-[var(--muted)] cursor-pointer">
              <input
                type="checkbox"
                checked={autoRefresh}
                onChange={(e) => setAutoRefresh(e.target.checked)}
                className="accent-[var(--accent)]"
              />
              Auto
            </label>
          </div>
        </div>

        {error && (
          <div className="p-3 bg-red-500/10 border border-red-500/30 rounded text-red-400 text-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-4 gap-4">
          <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-lg p-4">
            <div className="flex items-center gap-2 text-[var(--muted)] text-xs mb-2">
              <DollarSign size={14} /> Total Portfolio
            </div>
            <div className="text-xl font-bold">${totalValue.toFixed(2)}</div>
            <div className="text-xs text-[var(--muted)]">of $3,000.00 invested</div>
          </div>
          <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-lg p-4">
            <div className="flex items-center gap-2 text-[var(--muted)] text-xs mb-2">
              {totalPnl >= 0 ? <TrendingUp size={14} /> : <TrendingDown size={14} />} Total P&L
            </div>
            <div className={`text-xl font-bold ${totalPnl >= 0 ? "text-green-400" : "text-red-400"}`}>
              {totalPnl >= 0 ? "+" : ""}${totalPnl.toFixed(2)}
            </div>
            <div className={`text-xs ${totalPnl >= 0 ? "text-green-400" : "text-red-400"}`}>
              {totalPnl >= 0 ? "+" : ""}{((totalPnl / 3000) * 100).toFixed(2)}%
            </div>
          </div>
          <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-lg p-4">
            <div className="flex items-center gap-2 text-[var(--muted)] text-xs mb-2">
              <Activity size={14} /> Total Trades
            </div>
            <div className="text-xl font-bold">{totalTrades}</div>
            <div className="text-xs text-[var(--muted)]">{simulations.length} strategies active</div>
          </div>
          <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-lg p-4">
            <div className="flex items-center gap-2 text-[var(--muted)] text-xs mb-2">
              <RefreshCw size={14} /> Last Update
            </div>
            <div className="text-sm font-medium">
              {lastRefresh ? lastRefresh.toLocaleTimeString() : "—"}
            </div>
            <div className="text-xs text-[var(--muted)]">
              {autoRefresh ? "Auto-refresh: 30s" : "Manual refresh"}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-4">
          {simulations.map((sim) => (
            <StrategyCard key={sim.id} sim={sim} />
          ))}
          {simulations.length === 0 && !loading && (
            <div className="col-span-3 text-center py-8 text-[var(--muted)]">
              No simulations found. Click Start to begin paper trading.
            </div>
          )}
        </div>

        {Object.keys(snapshots).length > 0 && (
          <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-lg p-4">
            <h3 className="text-sm font-semibold mb-3">Portfolio Value Over Time</h3>
            <PortfolioChart snapshots={snapshots} />
          </div>
        )}

        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-lg p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold">Trade Log ({filteredTrades.length})</h3>
            <div className="flex items-center gap-2">
              <select
                value={filterStrategy}
                onChange={(e) => setFilterStrategy(e.target.value)}
                className="text-xs bg-[var(--background)] border border-[var(--card-border)] rounded px-2 py-1 text-[var(--foreground)]"
              >
                <option value="all">All Strategies</option>
                <option value="day_trades">Day Trades</option>
                <option value="all_categories">All Categories</option>
                <option value="ai_best">AI Best</option>
              </select>
              <select
                value={filterAction}
                onChange={(e) => setFilterAction(e.target.value)}
                className="text-xs bg-[var(--background)] border border-[var(--card-border)] rounded px-2 py-1 text-[var(--foreground)]"
              >
                <option value="all">All Actions</option>
                <option value="BUY">Buys Only</option>
                <option value="SELL">Sells Only</option>
              </select>
            </div>
          </div>

          <div className="overflow-x-auto max-h-[400px] overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-[var(--card)]">
                <tr className="text-[var(--muted)] border-b border-[var(--card-border)]">
                  <th className="text-left py-2 px-2">Time</th>
                  <th className="text-left py-2 px-2">Strategy</th>
                  <th className="text-left py-2 px-2">Action</th>
                  <th className="text-left py-2 px-2">Ticker</th>
                  <th className="text-right py-2 px-2">Shares</th>
                  <th className="text-right py-2 px-2">Price</th>
                  <th className="text-right py-2 px-2">Total</th>
                  <th className="text-right py-2 px-2">Confidence</th>
                  <th className="text-left py-2 px-2">Reasoning</th>
                </tr>
              </thead>
              <tbody>
                {filteredTrades.map((t) => (
                  <tr key={t.id} className="border-b border-[var(--card-border)]/30 hover:bg-[var(--background)]/50">
                    <td className="py-1.5 px-2 text-[var(--muted)]">
                      {t.timestamp ? new Date(t.timestamp).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "—"}
                    </td>
                    <td className="py-1.5 px-2">
                      <span
                        className="inline-block w-2 h-2 rounded-full mr-1"
                        style={{ backgroundColor: STRATEGY_COLORS[t.strategy] || "#666" }}
                      />
                      {STRATEGY_LABELS[t.strategy] || t.strategy}
                    </td>
                    <td className="py-1.5 px-2">
                      <span className={`font-medium ${t.action === "BUY" ? "text-green-400" : "text-red-400"}`}>
                        {t.action === "BUY" ? <ArrowUpRight size={10} className="inline mr-0.5" /> : <ArrowDownRight size={10} className="inline mr-0.5" />}
                        {t.action}
                      </span>
                    </td>
                    <td className="py-1.5 px-2 font-mono font-medium">{t.ticker}</td>
                    <td className="py-1.5 px-2 text-right">{t.shares.toFixed(3)}</td>
                    <td className="py-1.5 px-2 text-right">${t.price.toFixed(2)}</td>
                    <td className="py-1.5 px-2 text-right">${t.total_value.toFixed(2)}</td>
                    <td className="py-1.5 px-2 text-right">
                      {t.confidence != null ? `${(t.confidence * 100).toFixed(0)}%` : "—"}
                    </td>
                    <td className="py-1.5 px-2 text-[var(--muted)] max-w-[200px] truncate" title={t.reasoning || ""}>
                      {t.reasoning || "—"}
                    </td>
                  </tr>
                ))}
                {filteredTrades.length === 0 && (
                  <tr>
                    <td colSpan={9} className="py-8 text-center text-[var(--muted)]">
                      {loading ? "Loading trades..." : "No trades yet. The trader will execute during market hours."}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>
  );
}

function StrategyCard({ sim }: { sim: Simulation }) {
  const color = STRATEGY_COLORS[sim.strategy_name] || "#666";
  const isPositive = sim.total_pnl >= 0;

  return (
    <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-lg p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-full" style={{ backgroundColor: color }} />
          <h3 className="text-sm font-semibold">{sim.display_name}</h3>
        </div>
        <span className={`text-[10px] px-2 py-0.5 rounded-full font-medium ${
          sim.status === "running" ? "bg-green-500/20 text-green-400" :
          sim.status === "completed" ? "bg-blue-500/20 text-blue-400" :
          "bg-gray-500/20 text-gray-400"
        }`}>
          {sim.status}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 mb-3">
        <div>
          <div className="text-[10px] text-[var(--muted)]">Portfolio Value</div>
          <div className="text-lg font-bold">${sim.portfolio_value.toFixed(2)}</div>
        </div>
        <div>
          <div className="text-[10px] text-[var(--muted)]">P&L</div>
          <div className={`text-lg font-bold ${isPositive ? "text-green-400" : "text-red-400"}`}>
            {isPositive ? "+" : ""}${sim.total_pnl.toFixed(2)}
          </div>
        </div>
        <div>
          <div className="text-[10px] text-[var(--muted)]">Return</div>
          <div className={`text-sm font-medium ${isPositive ? "text-green-400" : "text-red-400"}`}>
            {isPositive ? "+" : ""}{sim.pnl_pct.toFixed(2)}%
          </div>
        </div>
        <div>
          <div className="text-[10px] text-[var(--muted)]">Cash</div>
          <div className="text-sm font-medium">${sim.current_cash.toFixed(2)}</div>
        </div>
        <div>
          <div className="text-[10px] text-[var(--muted)]">Open Positions</div>
          <div className="text-sm font-medium">{sim.open_positions}</div>
        </div>
        <div>
          <div className="text-[10px] text-[var(--muted)]">Total Trades</div>
          <div className="text-sm font-medium">{sim.total_trades}</div>
        </div>
      </div>

      {sim.positions.length > 0 && (
        <div className="border-t border-[var(--card-border)] pt-2">
          <div className="text-[10px] text-[var(--muted)] mb-1">Open Positions</div>
          <div className="space-y-1 max-h-[120px] overflow-y-auto">
            {sim.positions.map((p) => (
              <div key={p.ticker} className="flex items-center justify-between text-xs">
                <span className="font-mono">{p.ticker}</span>
                <span className="text-[var(--muted)]">{p.shares.toFixed(2)} @ ${p.avg_entry.toFixed(2)}</span>
                <span className={p.unrealized_pnl >= 0 ? "text-green-400" : "text-red-400"}>
                  {p.unrealized_pnl >= 0 ? "+" : ""}${p.unrealized_pnl.toFixed(2)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function PortfolioChart({ snapshots }: { snapshots: Record<string, Snapshot[]> }) {
  const strategies = Object.keys(snapshots);
  if (strategies.length === 0) return null;

  let allValues: number[] = [];
  let allTimes: string[] = [];
  strategies.forEach((s) => {
    snapshots[s].forEach((snap) => {
      allValues.push(snap.portfolio_value);
      allTimes.push(snap.timestamp);
    });
  });

  if (allValues.length === 0) return <div className="text-center text-[var(--muted)] py-4">No data yet</div>;

  const minVal = Math.min(...allValues, 990);
  const maxVal = Math.max(...allValues, 1010);
  const range = maxVal - minVal || 1;
  const chartWidth = 800;
  const chartHeight = 200;

  return (
    <div className="overflow-x-auto">
      <svg viewBox={`0 0 ${chartWidth} ${chartHeight + 30}`} className="w-full" style={{ minWidth: 400 }}>
        <line x1="40" y1="10" x2="40" y2={chartHeight} stroke="var(--card-border)" strokeWidth="1" />
        <line x1="40" y1={chartHeight} x2={chartWidth} y2={chartHeight} stroke="var(--card-border)" strokeWidth="1" />

        <line x1="40" y1={chartHeight / 2 + 5} x2={chartWidth} y2={chartHeight / 2 + 5} stroke="var(--card-border)" strokeWidth="0.5" strokeDasharray="4" />
        <text x="35" y="18" textAnchor="end" fill="var(--muted)" fontSize="9">${maxVal.toFixed(0)}</text>
        <text x="35" y={chartHeight / 2 + 8} textAnchor="end" fill="var(--muted)" fontSize="9">${((minVal + maxVal) / 2).toFixed(0)}</text>
        <text x="35" y={chartHeight - 2} textAnchor="end" fill="var(--muted)" fontSize="9">${minVal.toFixed(0)}</text>

        <line x1="40" y1="10" x2={chartWidth} y2="10" stroke="var(--card-border)" strokeWidth="0.5" strokeDasharray="4" />

        {strategies.map((strategy) => {
          const data = snapshots[strategy];
          if (data.length < 2) return null;

          const points = data.map((snap, i) => {
            const x = 40 + ((chartWidth - 50) * i) / (data.length - 1);
            const y = chartHeight - ((snap.portfolio_value - minVal) / range) * (chartHeight - 20);
            return `${x},${y}`;
          });

          return (
            <polyline
              key={strategy}
              points={points.join(" ")}
              fill="none"
              stroke={STRATEGY_COLORS[strategy] || "#666"}
              strokeWidth="2"
            />
          );
        })}

        {strategies.map((strategy, idx) => (
          <g key={strategy}>
            <rect
              x={50 + idx * 160}
              y={chartHeight + 10}
              width={10}
              height={10}
              rx={2}
              fill={STRATEGY_COLORS[strategy] || "#666"}
            />
            <text
              x={65 + idx * 160}
              y={chartHeight + 19}
              fill="var(--muted)"
              fontSize="10"
            >
              {STRATEGY_LABELS[strategy] || strategy}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}
