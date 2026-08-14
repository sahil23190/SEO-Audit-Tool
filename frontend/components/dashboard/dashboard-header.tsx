"use client";

import Link from "next/link";
import { ChevronRight, ExternalLink } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/auth-context";
import type { Audit, ReportOut } from "@/lib/api";

function hostnameOf(url: string): string {
  try {
    return new URL(url).hostname;
  } catch {
    return url;
  }
}

export function DashboardHeader({ audit, pdf }: { audit: Audit; pdf: ReportOut | null }) {
  const { user } = useAuth();
  const crumbHref = user ? "/audits" : "/start";
  const crumbLabel = user ? "My Audits" : "New Audit";

  return (
    <div id="section-overview" className="flex flex-col gap-2.5 scroll-mt-24">
      <div className="flex items-center gap-1.5 text-sm text-foreground/50">
        <Link href={crumbHref} className="hover:text-foreground">{crumbLabel}</Link>
        <ChevronRight className="h-3.5 w-3.5" />
        <span className="truncate text-foreground/70">{hostnameOf(audit.url)}</span>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold">{hostnameOf(audit.url)}</h1>
            <a
              href={audit.url}
              target="_blank"
              rel="noreferrer"
              className="text-foreground/40 hover:text-primary"
              aria-label="Open audited site"
            >
              <ExternalLink className="h-4 w-4" />
            </a>
          </div>
          {audit.completed_at && (
            <p className="text-sm text-foreground/50">Audited on {new Date(audit.completed_at).toLocaleString()}</p>
          )}
        </div>

        <div className="flex items-center gap-2">
          <Link href="/start">
            <Button variant="outline" size="sm">New Audit</Button>
          </Link>
          {pdf ? (
            <a href={pdf.pdf_url} target="_blank" rel="noreferrer">
              <Button size="sm">Download PDF Report</Button>
            </a>
          ) : (
            <Button size="sm" disabled>PDF generating...</Button>
          )}
        </div>
      </div>
    </div>
  );
}
