import type { Metadata } from "next";
import { ClerkProvider } from "@clerk/nextjs";
import "./globals.css";

export const metadata: Metadata = {
  title: "Hidaya Quant Partners",
  description: "AI-Driven Quantitative Trading Research Platform — A KASS Ventures Creation",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <ClerkProvider
      appearance={{
        layout: {
          unsafe_disableDevelopmentModeWarnings: true,
        },
        variables: {
          colorPrimary: "#c9a84c",
          colorBackground: "#141414",
          colorInputBackground: "#0a0a0a",
          colorInputText: "#ededed",
          colorText: "#ededed",
          colorTextSecondary: "#a3a3a3",
          colorNeutral: "#ededed",
        },
        elements: {
          card: "bg-[#141414] border border-[#262626]",
          formButtonPrimary: "bg-[#c9a84c] hover:bg-[#e0c872] text-black",
          footerActionLink: "text-[#c9a84c] hover:text-[#e0c872]",
          headerTitle: "text-[#ededed]",
          headerSubtitle: "text-[#737373]",
          socialButtonsBlockButton: "bg-[#0a0a0a] border-[#262626] text-[#ededed] hover:bg-[#1a1a1a]",
          formFieldInput: "bg-[#0a0a0a] border-[#262626] text-[#ededed]",
          dividerLine: "bg-[#262626]",
          dividerText: "text-[#737373]",
          identityPreview: "bg-[#0a0a0a] border-[#262626]",
          identityPreviewText: "text-[#ededed]",
          identityPreviewEditButton: "text-[#c9a84c]",
        },
      }}
    >
      <html lang="en">
        <body className="antialiased">
          {children}
        </body>
      </html>
    </ClerkProvider>
  );
}
