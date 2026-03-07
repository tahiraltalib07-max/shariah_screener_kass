"use client";

import { useState, useCallback, useEffect, useRef } from "react";
import Header from "@/components/Header";
import AnalysisSetup from "@/components/AnalysisSetup";
import { getApiUrl } from "@/lib/api";
import TabBar from "@/components/TabBar";
import ResearchTab from "@/components/ResearchTab";
import NewsTab from "@/components/NewsTab";
import PicksTab from "@/components/PicksTab";
import { ArrowLeft } from "lucide-react";

const TABS = ["Research & Analysis", "News & Sentiment"];

interface AnalysisConfig {
  tickers: string[];
  timeframe: string;
  modelMode: string;
  validation: string;
  capital: number;
  shariahStandard: string;
}

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState(0);
  const [analysisConfig, setAnalysisConfig] = useState<AnalysisConfig | null>(null);
  const [hasRun, setHasRun] = useState(false);
  const [picksData, setPicksData] = useState<Record<string, unknown> | null>(null);
  const [picksLoading, setPicksLoading] = useState(true);
  const [picksError, setPicksError] = useState<string | null>(null);
  const picksFetched = useRef(false);

  useEffect(() => {
    if (picksFetched.current) return;
    picksFetched.current = true;
    setPicksLoading(true);
    setPicksError(null);

    fetch(getApiUrl("/api/picks/rank"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    })
      .then(async (res) => {
        const text = await res.text();
        let json;
        try {
          json = JSON.parse(text);
        } catch {
          throw new Error("Server returned an invalid response. Please try refreshing.");
        }
        if (!res.ok || json.error) {
          throw new Error(json.error || "Picks ranking failed");
        }
        setPicksData(json);
      })
      .catch((err) => {
        setPicksError(err.message);
      })
      .finally(() => {
        setPicksLoading(false);
      });
  }, []);

  const handleRun = useCallback((config: AnalysisConfig) => {
    setAnalysisConfig(config);
    setHasRun(true);
    setActiveTab(0);
  }, []);

  const handleBackToSetup = () => {
    setHasRun(false);
    setAnalysisConfig(null);
  };

  const picksProps = { externalData: picksData, externalLoading: picksLoading, externalError: picksError };

  return (
    <div className="min-h-screen flex flex-col">
      <Header />

      <main className="flex-1 overflow-y-auto">
        {!hasRun ? (
          <div className="p-6 md:p-10">
            <div className="mb-8">
              <h1 className="text-2xl font-bold mb-1">Analysis Dashboard</h1>
              <p className="text-sm text-[var(--muted)]">
                Set up your analysis in three simple steps.
              </p>
            </div>
            <div className="flex gap-6">
              <div className="flex-1 min-w-0 max-w-4xl">
                <AnalysisSetup onRun={handleRun} />
              </div>
              <div className="hidden lg:block w-[380px] flex-shrink-0">
                <div className="sticky top-6">
                  <PicksTab compact {...picksProps} />
                </div>
              </div>
            </div>
            <div className="lg:hidden mt-6">
              <PicksTab {...picksProps} />
            </div>
          </div>
        ) : (
          <div className="p-6">
            <div className="flex items-center gap-4 mb-6">
              <button
                onClick={handleBackToSetup}
                className="flex items-center gap-2 px-4 py-2 bg-[var(--card)] border border-[var(--card-border)] rounded-xl text-sm hover:border-[var(--accent)]/50 transition-colors"
              >
                <ArrowLeft size={16} />
                New Analysis
              </button>

              <div className="flex-1">
                <TabBar tabs={TABS} active={activeTab} onChange={setActiveTab} />
              </div>
            </div>

            {analysisConfig && (
              <div className="flex items-center gap-3 mb-6 flex-wrap">
                <span className="text-xs text-[var(--muted)]">Analyzing:</span>
                {analysisConfig.tickers.map((t) => (
                  <span key={t} className="px-2 py-1 bg-[var(--accent)]/15 text-[var(--accent)] rounded-md text-xs font-medium">
                    {t}
                  </span>
                ))}
                <span className="text-xs text-[var(--muted)]">
                  · {TIMEFRAMES_MAP[analysisConfig.timeframe] || analysisConfig.timeframe}
                  · {analysisConfig.modelMode === "per_stock" ? "Per-Stock" : "Unified"}
                  · {analysisConfig.validation === "single" ? "Single Split" : "Walk-Forward"}
                </span>
              </div>
            )}

            <div className="flex gap-6 mt-2">
              <div className="flex-1 min-w-0">
                {activeTab === 0 && analysisConfig && <ResearchTab config={analysisConfig} />}
                {activeTab === 1 && analysisConfig && <NewsTab config={analysisConfig} />}
              </div>

              <div className="hidden lg:block w-[380px] flex-shrink-0">
                <div className="sticky top-6">
                  <PicksTab compact {...picksProps} />
                </div>
              </div>
            </div>

            <div className="lg:hidden mt-6">
              <PicksTab {...picksProps} />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

const TIMEFRAMES_MAP: Record<string, string> = {
  "1mo": "1 Month",
  "3mo": "3 Months",
  "6mo": "6 Months",
  "1y": "1 Year",
  "2y": "2 Years",
  "5y": "5 Years",
};
