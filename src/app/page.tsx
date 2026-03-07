"use client";

import { useUser } from "@clerk/nextjs";
import Header from "@/components/Header";
import { TrendingUp, Brain, ShieldCheck, BarChart3, ArrowRight, BookOpen, Target, Zap } from "lucide-react";
import Link from "next/link";

export default function Home() {
  const { user, isLoaded } = useUser();

  return (
    <div className="min-h-screen flex flex-col">
      <Header />

      <main className="flex-1 overflow-y-auto">
        <section className="relative px-6 py-20 md:py-32 text-center">
          <div className="absolute inset-0 bg-gradient-to-b from-[var(--accent)]/5 to-transparent pointer-events-none" />
          <div className="relative max-w-4xl mx-auto">
            <div className="inline-flex items-center gap-2 px-4 py-1.5 bg-[var(--accent)]/10 border border-[var(--accent)]/20 rounded-full text-[var(--accent)] text-sm mb-8">
              <Zap size={14} />
              AI-Driven Quantitative Research
            </div>
            <h1 className="text-4xl md:text-6xl font-bold tracking-tight mb-6">
              <span className="text-[var(--accent)]">Hidaya</span> Quant Partners
            </h1>
            <p className="text-lg md:text-xl text-[var(--muted)] max-w-2xl mx-auto mb-4">
              A KASS Ventures Creation
            </p>
            <p className="text-base text-[var(--muted)] max-w-2xl mx-auto mb-10">
              Advanced machine learning models for next-day stock price direction prediction,
              backtesting, and Shariah-compliant portfolio analysis.
            </p>
            {isLoaded && user ? (
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 px-8 py-3.5 bg-[var(--accent)] text-black font-semibold rounded-lg hover:bg-[var(--accent-light)] transition-colors text-lg"
              >
                Go to Dashboard
                <ArrowRight size={20} />
              </Link>
            ) : isLoaded ? (
              <Link
                href="/sign-in"
                className="inline-flex items-center gap-2 px-8 py-3.5 bg-[var(--accent)] text-black font-semibold rounded-lg hover:bg-[var(--accent-light)] transition-colors text-lg"
              >
                Get Started
                <ArrowRight size={20} />
              </Link>
            ) : null}
          </div>
        </section>

        <section className="px-6 py-16 max-w-6xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold mb-4">What We Offer</h2>
            <div className="w-16 h-1 bg-[var(--accent)] mx-auto rounded-full" />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="p-6 bg-[var(--card)] border border-[var(--card-border)] rounded-xl">
              <div className="w-10 h-10 bg-[var(--accent)]/10 rounded-lg flex items-center justify-center mb-4">
                <TrendingUp size={20} className="text-[var(--accent)]" />
              </div>
              <h3 className="font-semibold mb-2">Market Data</h3>
              <p className="text-sm text-[var(--muted)]">
                Real-time and historical OHLCV data powered by yfinance across all major exchanges.
              </p>
            </div>
            <div className="p-6 bg-[var(--card)] border border-[var(--card-border)] rounded-xl">
              <div className="w-10 h-10 bg-[var(--accent)]/10 rounded-lg flex items-center justify-center mb-4">
                <Brain size={20} className="text-[var(--accent)]" />
              </div>
              <h3 className="font-semibold mb-2">ML Models</h3>
              <p className="text-sm text-[var(--muted)]">
                RandomForest, GradientBoosting, and LogisticRegression with walk-forward validation.
              </p>
            </div>
            <div className="p-6 bg-[var(--card)] border border-[var(--card-border)] rounded-xl">
              <div className="w-10 h-10 bg-[var(--accent)]/10 rounded-lg flex items-center justify-center mb-4">
                <BarChart3 size={20} className="text-[var(--accent)]" />
              </div>
              <h3 className="font-semibold mb-2">News Sentiment</h3>
              <p className="text-sm text-[var(--muted)]">
                FinBERT-powered sentiment analysis on latest financial news for informed decisions.
              </p>
            </div>
            <div className="p-6 bg-[var(--card)] border border-[var(--card-border)] rounded-xl">
              <div className="w-10 h-10 bg-[var(--accent)]/10 rounded-lg flex items-center justify-center mb-4">
                <ShieldCheck size={20} className="text-[var(--accent)]" />
              </div>
              <h3 className="font-semibold mb-2">Shariah Compliance</h3>
              <p className="text-sm text-[var(--muted)]">
                Dual-standard screening using MSCI Islamic Index and AAOIFI guidelines.
              </p>
            </div>
          </div>
        </section>

        <section className="px-6 py-16 max-w-4xl mx-auto">
          <div className="p-8 bg-[var(--card)] border border-[var(--card-border)] rounded-xl">
            <div className="flex items-start gap-4">
              <div className="w-10 h-10 bg-[var(--accent)]/10 rounded-lg flex items-center justify-center flex-shrink-0 mt-1">
                <BookOpen size={20} className="text-[var(--accent)]" />
              </div>
              <div>
                <h3 className="text-lg font-semibold mb-3">Our Mission</h3>
                <p className="text-[var(--muted)] leading-relaxed">
                  Hidaya Quant Partners is an AI-driven quantitative trading research platform
                  built by KASS Ventures. Our mission is to democratize access to institutional-grade
                  quantitative analysis tools while maintaining strict adherence to ethical and
                  Shariah-compliant investment principles. We combine cutting-edge machine learning
                  with rigorous financial analysis to help investors make data-driven decisions.
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="px-6 py-16 max-w-4xl mx-auto pt-0">
          <div className="p-8 bg-[var(--card)] border border-[var(--card-border)] rounded-xl">
            <div className="flex items-start gap-4">
              <div className="w-10 h-10 bg-[var(--accent)]/10 rounded-lg flex items-center justify-center flex-shrink-0 mt-1">
                <Target size={20} className="text-[var(--accent)]" />
              </div>
              <div>
                <h3 className="text-lg font-semibold mb-3">What We Do</h3>
                <p className="text-[var(--muted)] leading-relaxed mb-4">
                  Our platform leverages advanced machine learning algorithms to predict next-day
                  stock price direction and generate actionable BUY/SELL signals. Every recommendation
                  is backed by quantitative features, walk-forward validated backtesting, and
                  dual-standard Shariah compliance screening.
                </p>
                <ul className="space-y-2 text-sm text-[var(--muted)]">
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full" />
                    17 quantitative features per ticker including technical indicators and momentum signals
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full" />
                    Multi-model ensemble approach with RandomForest, GradientBoosting, and LogisticRegression
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full" />
                    Walk-forward validation to prevent look-ahead bias in backtests
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full" />
                    FinBERT natural language processing for real-time news sentiment scoring
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full" />
                    MSCI and AAOIFI dual-standard Shariah compliance screening
                  </li>
                </ul>
              </div>
            </div>
          </div>
        </section>

        <section className="px-6 py-16 max-w-4xl mx-auto pt-0">
          <div className="p-8 bg-[var(--card)] border border-[var(--card-border)] rounded-xl">
            <div className="flex items-start gap-4">
              <div className="w-10 h-10 bg-[var(--accent)]/10 rounded-lg flex items-center justify-center flex-shrink-0 mt-1">
                <Zap size={20} className="text-[var(--accent)]" />
              </div>
              <div>
                <h3 className="text-lg font-semibold mb-3">Disclaimer</h3>
                <p className="text-[var(--muted)] leading-relaxed">
                  Hidaya Quant Partners is designed for research and educational purposes only.
                  The signals, predictions, and analysis provided by this platform do not constitute
                  financial advice. Past performance does not guarantee future results. Always
                  conduct your own due diligence and consult with a qualified financial advisor
                  before making investment decisions.
                </p>
              </div>
            </div>
          </div>
        </section>

        <footer className="px-6 py-8 border-t border-[var(--card-border)] text-center">
          <p className="text-sm text-[var(--muted)]">
            &copy; {new Date().getFullYear()} Hidaya Quant Partners — A KASS Ventures Creation
          </p>
          <p className="text-xs text-[var(--muted)] mt-1">
            For research purposes only — not financial advice
          </p>
        </footer>
      </main>
    </div>
  );
}
