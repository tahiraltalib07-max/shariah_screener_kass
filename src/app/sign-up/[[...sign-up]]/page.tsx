"use client";

import { SignUp } from "@clerk/nextjs";

export default function SignUpPage() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-[#0a0a0a]">
      <div className="mb-8 text-center">
        <h1 className="text-3xl font-bold tracking-tight">
          <span className="text-[#c9a84c]">Hidaya</span> Quant Partners
        </h1>
        <p className="text-xs text-[#737373] mt-1">A KASS Ventures Creation</p>
      </div>
      <SignUp />
    </div>
  );
}
