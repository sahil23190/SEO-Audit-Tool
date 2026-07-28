import type { Metadata } from "next";
import "./globals.css";

import { Nav } from "@/components/nav";

export const metadata: Metadata = {
  title: "Sanddex SEO Auditor",
  description: "AI-powered SEO audit reports for any website.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <Nav />
        {children}
      </body>
    </html>
  );
}
