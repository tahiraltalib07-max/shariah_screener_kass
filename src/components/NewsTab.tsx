"use client";

import { useEffect, useState, useRef } from "react";
import { Newspaper, TrendingUp, TrendingDown, Minus, Loader2, AlertCircle, ExternalLink } from "lucide-react";
import { getApiUrl } from "@/lib/api";

interface AnalysisConfig {
  tickers: string[];
  timeframe: string;
  modelMode: string;
  validation: string;
  capital: number;
  shariahStandard: string;
}

interface Article {
  ticker: string;
  headline: string;
  source: string;
  url: string;
  timestamp: string;
  sentiment_score: number | null;
  sentiment_label: string;
}

interface NewsSummary {
  count: number;
  avg_sentiment: number;
  positive: number;
  negative: number;
  neutral: number;
}

interface NewsResult {
  success: boolean;
  error?: string;
  tickers: string[];
  articles: Article[];
  summary: Record<string, NewsSummary>;
  total_articles: number;
}

function sentimentBadge(label: string, score: number | null) {
  const s = score ?? 0;
  if (label === "positive") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-[var(--green)]/15 text-[var(--green)]">
        <TrendingUp size={10} /> +{s.toFixed(3)}
      </span>
    );
  }
  if (label === "negative") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-[var(--red)]/15 text-[var(--red)]">
        <TrendingDown size={10} /> {s.toFixed(3)}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-[var(--muted)]/15 text-[var(--muted)]">
      <Minus size={10} /> {s.toFixed(3)}
    </span>
  );
}

export default function NewsTab({ config }: { config: AnalysisConfig }) {
  const [data, setData] = useState<NewsResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filterTicker, setFilterTicker] = useState<string>("all");
  const hasRun = useRef(false);

  useEffect(() => {
    if (hasRun.current) return;
    hasRun.current = true;
    setLoading(true);
    setError(null);

    fetch(getApiUrl("/api/news/sentiment"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tickers: config.tickers }),
    })
      .then(async (res) => {
        const json = await res.json();
        if (!res.ok || json.error) {
          throw new Error(json.error || "News fetch failed");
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
          <h3 className="text-lg font-semibold mb-1">Analyzing News Sentiment</h3>
          <p className="text-sm text-[var(--muted)]">
            Fetching headlines from Yahoo Finance and running FinBERT sentiment analysis...
          </p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-4">
        <AlertCircle size={40} className="text-[var(--red)]" />
        <div className="text-center">
          <h3 className="text-lg font-semibold mb-1">News Analysis Failed</h3>
          <p className="text-sm text-[var(--red)]">{error}</p>
        </div>
      </div>
    );
  }

  if (!data) return null;

  const totalPositive = Object.values(data.summary).reduce((s, v) => s + v.positive, 0);
  const totalNeutral = Object.values(data.summary).reduce((s, v) => s + v.neutral, 0);
  const totalNegative = Object.values(data.summary).reduce((s, v) => s + v.negative, 0);

  const filteredArticles = filterTicker === "all" ? data.articles : data.articles.filter((a) => a.ticker === filterTicker);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <div className="flex items-center gap-2 mb-1">
            <TrendingUp size={16} className="text-[var(--green)]" />
            <span className="text-xs text-[var(--muted)]">Positive</span>
          </div>
          <p className="text-2xl font-bold text-[var(--green)]">{totalPositive}</p>
        </div>
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <div className="flex items-center gap-2 mb-1">
            <Minus size={16} className="text-[var(--muted)]" />
            <span className="text-xs text-[var(--muted)]">Neutral</span>
          </div>
          <p className="text-2xl font-bold">{totalNeutral}</p>
        </div>
        <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-4">
          <div className="flex items-center gap-2 mb-1">
            <TrendingDown size={16} className="text-[var(--red)]" />
            <span className="text-xs text-[var(--muted)]">Negative</span>
          </div>
          <p className="text-2xl font-bold text-[var(--red)]">{totalNegative}</p>
        </div>
      </div>

      <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-6">
        <h3 className="text-sm font-medium mb-4">Per-Ticker Sentiment Summary</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-[var(--muted)] border-b border-[var(--card-border)]">
                <th className="pb-2 pr-4">Ticker</th>
                <th className="pb-2 pr-4 text-right">Articles</th>
                <th className="pb-2 pr-4 text-right">Avg Sentiment</th>
                <th className="pb-2 pr-4 text-right">Positive</th>
                <th className="pb-2 pr-4 text-right">Neutral</th>
                <th className="pb-2 text-right">Negative</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(data.summary).map(([tk, s]) => (
                <tr key={tk} className="border-b border-[var(--card-border)]/50">
                  <td className="py-2 pr-4 font-medium">{tk}</td>
                  <td className="py-2 pr-4 text-right">{s.count}</td>
                  <td className={`py-2 pr-4 text-right ${s.avg_sentiment > 0.1 ? "text-[var(--green)]" : s.avg_sentiment < -0.1 ? "text-[var(--red)]" : ""}`}>
                    {s.avg_sentiment > 0 ? "+" : ""}{s.avg_sentiment?.toFixed(3)}
                  </td>
                  <td className="py-2 pr-4 text-right text-[var(--green)]">{s.positive}</td>
                  <td className="py-2 pr-4 text-right">{s.neutral}</td>
                  <td className="py-2 text-right text-[var(--red)]">{s.negative}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="bg-[var(--card)] border border-[var(--card-border)] rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-medium">Headlines ({filteredArticles.length})</h3>
          <div className="flex items-center gap-2">
            <span className="text-xs text-[var(--muted)]">Filter:</span>
            <select
              value={filterTicker}
              onChange={(e) => setFilterTicker(e.target.value)}
              className="px-2 py-1 bg-[var(--background)] border border-[var(--card-border)] rounded text-xs"
            >
              <option value="all">All Tickers</option>
              {config.tickers.map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
          </div>
        </div>

        {filteredArticles.length === 0 ? (
          <div className="py-8 text-center text-[var(--muted)] text-sm">
            <Newspaper size={32} className="mx-auto mb-2 opacity-50" />
            No articles found
          </div>
        ) : (
          <div className="space-y-3 max-h-[600px] overflow-y-auto">
            {filteredArticles.map((article, i) => (
              <div key={i} className="flex items-start gap-3 p-3 bg-[var(--background)] rounded-lg">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="px-1.5 py-0.5 bg-[var(--accent)]/15 text-[var(--accent)] rounded text-[10px] font-medium">
                      {article.ticker}
                    </span>
                    <span className="text-[10px] text-[var(--muted)]">{article.source}</span>
                    {article.timestamp && (
                      <span className="text-[10px] text-[var(--muted)]">
                        {new Date(article.timestamp).toLocaleDateString()}
                      </span>
                    )}
                  </div>
                  <p className="text-sm leading-tight">
                    {article.url ? (
                      <a href={article.url} target="_blank" rel="noopener noreferrer" className="hover:text-[var(--accent)] transition-colors">
                        {article.headline} <ExternalLink size={10} className="inline ml-0.5 opacity-50" />
                      </a>
                    ) : (
                      article.headline
                    )}
                  </p>
                </div>
                <div className="flex-shrink-0">
                  {sentimentBadge(article.sentiment_label, article.sentiment_score)}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
