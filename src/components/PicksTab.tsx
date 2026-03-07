"use client";

import { useState } from "react";
import { Zap, Calendar, Landmark, Loader2, AlertCircle, ChevronDown, ChevronUp, Shield, TrendingUp, TrendingDown } from "lucide-react";

interface Pick {
  ticker: string;
  name: string;
  sector: string;
  current_price: number | null;
  target_price: number | null;
  upside: number | null;
  total_score: number;
  technical_score: number;
  fundamental_score: number;
  sentiment_score: number;
  verdict: string;
  buy_now: boolean;
  horizon: string;
  hold_days_min: number;
  hold_days_max: number;
  exit_strategy: string;
  exit_reasons: string[];
  reasons: { category: string; signal: string; detail: string }[];
  rsi: number | null;
  mom_5: number | null;
  mom_20: number | null;
  avg_sentiment: number | null;
  shariah_score: number | null;
  shariah_verdict: string;
}

interface PicksResult {
  success: boolean;
  error?: string;
  all_picks: Pick[];
  day_trades: Pick[];
  week_trades: Pick[];
  month_trades: Pick[];
  long_term: Pick[];
  total_analyzed: number;
  generated_at?: string;
  from_cache?: boolean;
}

function verdictColor(verdict: string) {
  if (verdict === "Strong Buy") return "text-[var(--green)]";
  if (verdict === "Buy") return "text-[var(--green)]";
  if (verdict === "Lean Buy") return "text-emerald-400";
  if (verdict === "Hold") return "text-yellow-400";
  if (verdict === "Lean Sell") return "text-orange-400";
  if (verdict === "Sell") return "text-[var(--red)]";
  return "";
}

function shariahBadge(verdict: string) {
  if (verdict === "Compliant") return <span className="text-[var(--green)] text-[10px] font-medium">Compliant</span>;
  if (verdict === "Non-Compliant") return <span className="text-[var(--red)] text-[10px] font-medium">Non-Compliant</span>;
  if (verdict === "Marginally Compliant") return <span className="text-yellow-400 text-[10px] font-medium">Marginal</span>;
  return <span className="text-[var(--muted)] text-[10px]">{verdict}</span>;
}

function PickRow({ pick, rank }: { pick: Pick; rank: number }) {
  const [expanded, setExpanded] = useState(false);

  const upside = pick.upside;

  return (
    <>
      <tr
        className="border-b border-[var(--card-border)]/50 cursor-pointer hover:bg-[var(--accent)]/5 transition-colors"
        onClick={() => setExpanded(!expanded)}
      >
        <td className="py-2 pr-3 text-[var(--muted)]">{rank}</td>
        <td className="py-2 pr-3 font-semibold">{pick.ticker}</td>
        <td className="py-2 pr-3 text-xs text-[var(--muted)] max-w-[120px] truncate">{pick.name}</td>
        <td className="py-2 pr-3 text-right">{pick.current_price ? `$${pick.current_price.toFixed(2)}` : "—"}</td>
        <td className="py-2 pr-3 text-right">{pick.target_price ? `$${pick.target_price.toFixed(2)}` : "—"}</td>
        <td className={`py-2 pr-3 text-right ${upside && upside > 0 ? "text-[var(--green)]" : upside && upside < 0 ? "text-[var(--red)]" : ""}`}>
          {upside != null ? `${upside > 0 ? "+" : ""}${upside.toFixed(1)}%` : "—"}
        </td>
        <td className={`py-2 pr-3 font-medium text-xs ${verdictColor(pick.verdict)}`}>{pick.verdict}</td>
        <td className="py-2 pr-3 text-right">{shariahBadge(pick.shariah_verdict)}</td>
        <td className="py-2">
          {expanded ? <ChevronUp size={14} className="text-[var(--muted)]" /> : <ChevronDown size={14} className="text-[var(--muted)]" />}
        </td>
      </tr>
      {expanded && (
        <tr className="border-b border-[var(--card-border)]/50">
          <td colSpan={9} className="p-4 bg-[var(--background)]">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div>
                <p className="font-medium mb-2">Scores</p>
                <div className="space-y-1 text-[var(--muted)]">
                  <p>Total: <span className="text-[var(--foreground)] font-medium">{pick.total_score}</span></p>
                  <p>Technical: {pick.technical_score}</p>
                  <p>Fundamental: {pick.fundamental_score}</p>
                  <p>Sentiment: {pick.sentiment_score}</p>
                  {pick.rsi && <p>RSI: {pick.rsi.toFixed(1)}</p>}
                </div>
              </div>
              <div>
                <p className="font-medium mb-2">Timing</p>
                <div className="space-y-1 text-[var(--muted)]">
                  <p>Horizon: <span className="text-[var(--foreground)]">{pick.horizon}</span></p>
                  <p>Hold: {pick.hold_days_min}–{pick.hold_days_max} days</p>
                  <p className="text-[var(--foreground)]">{pick.exit_strategy}</p>
                </div>
              </div>
              <div>
                <p className="font-medium mb-2">Key Signals</p>
                <div className="space-y-1">
                  {pick.reasons.slice(0, 5).map((r, i) => (
                    <p key={i} className="text-[var(--muted)]">
                      <span className={`font-medium ${r.category === "Technical" ? "text-blue-400" : r.category === "Fundamental" ? "text-purple-400" : "text-[var(--accent)]"}`}>
                        {r.signal}
                      </span>
                    </p>
                  ))}
                </div>
              </div>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

function CompactPickRow({ pick, rank }: { pick: Pick; rank: number }) {
  const [expanded, setExpanded] = useState(false);
  const upside = pick.upside;

  return (
    <div
      className="border-b border-[var(--card-border)]/50 cursor-pointer hover:bg-[var(--accent)]/5 transition-colors"
      onClick={() => setExpanded(!expanded)}
    >
      <div className="flex items-center justify-between py-2 px-1">
        <div className="flex items-center gap-2 min-w-0">
          <span className="text-[10px] text-[var(--muted)] w-4 text-right">{rank}</span>
          <span className="font-semibold text-sm">{pick.ticker}</span>
          <span className={`text-[10px] font-medium ${verdictColor(pick.verdict)}`}>{pick.verdict}</span>
        </div>
        <div className="flex items-center gap-2">
          <span className={`text-xs font-medium ${upside && upside > 0 ? "text-[var(--green)]" : upside && upside < 0 ? "text-[var(--red)]" : "text-[var(--muted)]"}`}>
            {upside != null ? `${upside > 0 ? "+" : ""}${upside.toFixed(1)}%` : "—"}
          </span>
          {expanded ? <ChevronUp size={12} className="text-[var(--muted)]" /> : <ChevronDown size={12} className="text-[var(--muted)]" />}
        </div>
      </div>
      {expanded && (
        <div className="px-1 pb-2 text-[10px] space-y-1">
          <div className="flex justify-between text-[var(--muted)]">
            <span>{pick.name}</span>
            <span>{pick.current_price ? `$${pick.current_price.toFixed(2)}` : ""}</span>
          </div>
          <div className="flex gap-3 text-[var(--muted)]">
            <span>T:{pick.technical_score}</span>
            <span>F:{pick.fundamental_score}</span>
            <span>S:{pick.sentiment_score}</span>
            <span>{shariahBadge(pick.shariah_verdict)}</span>
          </div>
          <div className="text-[var(--muted)]">
            {pick.horizon} · {pick.hold_days_min}–{pick.hold_days_max}d
          </div>
        </div>
      )}
    </div>
  );
}

function CompactPicksSection({
  title,
  icon: Icon,
  picks,
}: {
  title: string;
  icon: React.ElementType;
  picks: Pick[];
}) {
  const [open, setOpen] = useState(true);

  return (
    <div className="border-b border-[var(--card-border)] last:border-b-0">
      <button
        onClick={() => setOpen(!open)}
        className="flex items-center justify-between w-full py-2 px-1 hover:bg-[var(--accent)]/5 transition-colors"
      >
        <div className="flex items-center gap-2">
          <Icon size={14} className="text-[var(--accent)]" />
          <span className="text-xs font-semibold">{title}</span>
          <span className="text-[10px] text-[var(--muted)]">({picks.length})</span>
        </div>
        {open ? <ChevronUp size={12} className="text-[var(--muted)]" /> : <ChevronDown size={12} className="text-[var(--muted)]" />}
      </button>
      {open && picks.length > 0 && (
        <div>
          {picks.slice(0, 5).map((pick, i) => (
            <CompactPickRow key={pick.ticker} pick={pick} rank={i + 1} />
          ))}
          {picks.length > 5 && (
            <p className="text-[10px] text-[var(--muted)] text-center py-1">+{picks.length - 5} more</p>
          )}
        </div>
      )}
      {open && picks.length === 0 && (
        <p className="text-[10px] text-[var(--muted)] text-center py-2">No picks</p>
      )}
    </div>
  );
}

function PicksSection({
  title,
  description,
  icon: Icon,
  picks,
}: {
  title: string;
  description: string;
  icon: React.ElementType;
  picks: Pick[];
}) {
  return (
    <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-6">
      <div className="flex items-center gap-3 mb-4">
        <div className="p-2 bg-[var(--accent)]/10 rounded-lg">
          <Icon size={18} className="text-[var(--accent)]" />
        </div>
        <div>
          <h3 className="text-sm font-semibold">{title}</h3>
          <p className="text-xs text-[var(--muted)]">{description}</p>
        </div>
      </div>

      {picks.length === 0 ? (
        <p className="text-sm text-[var(--muted)] text-center py-6">No picks in this category</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-[var(--muted)] border-b border-[var(--card-border)]">
                <th className="pb-2 pr-3">#</th>
                <th className="pb-2 pr-3">Ticker</th>
                <th className="pb-2 pr-3">Company</th>
                <th className="pb-2 pr-3 text-right">Price</th>
                <th className="pb-2 pr-3 text-right">Target</th>
                <th className="pb-2 pr-3 text-right">Upside</th>
                <th className="pb-2 pr-3">Verdict</th>
                <th className="pb-2 pr-3 text-right">Shariah</th>
                <th className="pb-2 w-6"></th>
              </tr>
            </thead>
            <tbody>
              {picks.map((pick, i) => (
                <PickRow key={pick.ticker} pick={pick} rank={i + 1} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function PicksTab({
  compact = false,
  externalData = null,
  externalLoading = false,
  externalError = null,
}: {
  compact?: boolean;
  externalData?: Record<string, unknown> | null;
  externalLoading?: boolean;
  externalError?: string | null;
}) {
  const data = externalData as PicksResult | null;
  const loading = externalLoading;
  const error = externalError;

  if (loading) {
    if (compact) {
      return (
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <h3 className="text-sm font-semibold mb-3">Today&apos;s Picks</h3>
          <div className="flex flex-col items-center py-8 gap-2">
            <Loader2 size={24} className="animate-spin text-[var(--accent)]" />
            <p className="text-[10px] text-[var(--muted)] text-center">Analyzing 45 tickers...</p>
            <p className="text-[10px] text-[var(--muted)]">2-5 min</p>
          </div>
        </div>
      );
    }
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-4">
        <Loader2 size={40} className="animate-spin text-[var(--accent)]" />
        <div className="text-center">
          <h3 className="text-lg font-semibold mb-1">Analyzing Market Picks</h3>
          <p className="text-sm text-[var(--muted)]">
            Fetching fundamentals, computing technicals, analyzing sentiment, and running Shariah screening on 45 tickers...
          </p>
          <p className="text-xs text-[var(--muted)] mt-2">This may take 2-5 minutes.</p>
        </div>
      </div>
    );
  }

  if (error) {
    if (compact) {
      return (
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <h3 className="text-sm font-semibold mb-3">Today&apos;s Picks</h3>
          <div className="flex flex-col items-center py-4 gap-2">
            <AlertCircle size={20} className="text-[var(--red)]" />
            <p className="text-[10px] text-[var(--red)] text-center">{error}</p>
          </div>
        </div>
      );
    }
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-4">
        <AlertCircle size={40} className="text-[var(--red)]" />
        <div className="text-center">
          <h3 className="text-lg font-semibold mb-1">Picks Analysis Failed</h3>
          <p className="text-sm text-[var(--red)]">{error}</p>
        </div>
      </div>
    );
  }

  if (!data) return null;

  if (compact) {
    const genTime = data.generated_at ? new Date(data.generated_at).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }) : "";
    return (
      <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
        <div className="mb-3">
          <h3 className="text-sm font-semibold">Today&apos;s Picks</h3>
          <p className="text-[10px] text-[var(--muted)]">
            {new Date().toLocaleDateString("en-US", { month: "short", day: "numeric" })} · {data.total_analyzed} tickers
            {genTime && ` · Updated ${genTime}`}
          </p>
        </div>

        <CompactPicksSection title="Day Trades" icon={Zap} picks={data.day_trades} />
        <CompactPicksSection title="Month Trades" icon={Calendar} picks={data.month_trades} />
        <CompactPicksSection title="Long-Term" icon={Landmark} picks={data.long_term} />
      </div>
    );
  }

  const dayCount = data.day_trades.length;
  const monthCount = data.month_trades.length;
  const longCount = data.long_term.length;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold">Market Snapshot</h2>
          <p className="text-xs text-[var(--muted)]">
            {new Date().toLocaleDateString("en-US", {
              month: "long",
              day: "numeric",
              year: "numeric",
            })}{" "}
            | {data.total_analyzed} tickers analyzed
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <p className="text-xs text-[var(--muted)] mb-1">Tickers Analyzed</p>
          <p className="text-2xl font-bold">{data.total_analyzed}</p>
        </div>
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <div className="flex items-center gap-1 mb-1">
            <Zap size={12} className="text-[var(--orange)]" />
            <p className="text-xs text-[var(--muted)]">Day Trades</p>
          </div>
          <p className="text-2xl font-bold">{dayCount}</p>
        </div>
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <div className="flex items-center gap-1 mb-1">
            <Calendar size={12} className="text-blue-400" />
            <p className="text-xs text-[var(--muted)]">Month Trades</p>
          </div>
          <p className="text-2xl font-bold">{monthCount}</p>
        </div>
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <div className="flex items-center gap-1 mb-1">
            <Landmark size={12} className="text-[var(--green)]" />
            <p className="text-xs text-[var(--muted)]">Long-Term</p>
          </div>
          <p className="text-2xl font-bold">{longCount}</p>
        </div>
      </div>

      <PicksSection
        title="Top Day Trades"
        description="Short-term momentum plays — day trades and swing trades. Get in and out quickly."
        icon={Zap}
        picks={data.day_trades}
      />

      <PicksSection
        title="Top Month Trades"
        description="Medium-term positions — hold through catalysts, earnings, or trend continuation."
        icon={Calendar}
        picks={data.month_trades}
      />

      <PicksSection
        title="Top Long-Term Investments"
        description="Buy and hold — strong fundamentals, analyst upside, and growth trajectory."
        icon={Landmark}
        picks={data.long_term}
      />
    </div>
  );
}
