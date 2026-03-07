"use client";

import { Shield } from "lucide-react";
import { UserButton, useUser } from "@clerk/nextjs";
import Link from "next/link";

export default function Header() {
  const { user, isLoaded } = useUser();
  const isAdmin = user?.publicMetadata?.role === "admin";

  return (
    <header className="flex items-center justify-between px-6 py-4 border-b border-[var(--card-border)] bg-[var(--card)]">
      <Link href="/" className="flex items-center gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight">
            <span className="text-[var(--accent)]">Hidaya</span> Quant Partners
          </h1>
          <p className="text-xs text-[var(--muted)]">A KASS Ventures Creation</p>
        </div>
      </Link>

      <nav className="hidden md:flex items-center gap-6">
        <Link href="/" className="text-sm text-[var(--muted)] hover:text-[var(--foreground)] transition-colors">
          Home
        </Link>
        {isLoaded && user && (
          <Link href="/dashboard" className="text-sm text-[var(--accent)] hover:text-[var(--accent-light)] transition-colors">
            Dashboard
          </Link>
        )}
        {isAdmin && (
          <Link href="/paper-trading" className="text-sm text-orange-400 hover:text-orange-300 transition-colors font-mono">
            Dev
          </Link>
        )}
      </nav>

      <div className="flex items-center gap-3">
        {isLoaded && user && (
          <div className="flex items-center gap-2">
            {isAdmin && (
              <Link
                href="/paper-trading"
                className="inline-flex items-center gap-1 px-2 py-1 bg-orange-500/15 text-orange-400 hover:bg-orange-500/25 rounded-md text-[10px] font-medium font-mono transition-colors"
              >
                <Shield size={10} />
                Dev
              </Link>
            )}
            {isAdmin && (
              <span className="inline-flex items-center gap-1 px-2 py-1 bg-[var(--accent)]/15 text-[var(--accent)] rounded-md text-[10px] font-medium">
                <Shield size={10} />
                Admin
              </span>
            )}
            <UserButton />
          </div>
        )}
      </div>
    </header>
  );
}
