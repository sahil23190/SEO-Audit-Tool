import type { Metadata } from "next";
import "./globals.css";

import { Nav } from "@/components/nav";
import { AuthProvider } from "@/lib/auth-context";

export const metadata: Metadata = {
  title: "Sanddex SEO Auditor",
  description: "AI-powered SEO audit reports for any website.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <AuthProvider>
          <Nav />
          {children}
        </AuthProvider>
      </body>
    </html>
  );
}
