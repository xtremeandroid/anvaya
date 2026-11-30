import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Anvaya — voice companion for long-term treatment",
  description: "Calls patients in their language, checks medicines, records symptoms, alerts caregivers.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
