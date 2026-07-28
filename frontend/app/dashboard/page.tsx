"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";

import { RecommendationsPanel } from "@/components/dashboard/recommendations-panel";
import { RoadmapPanel } from "@/components/dashboard/roadmap-panel";
import { ScoreSummary } from "@/components/dashboard/score-summary";
import { SectionCard } from "@/components/dashboard/section-card";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import {
  type Audit, type AiRecommendations, type AuditResultsOut, type AuditStatus, type ReportOut, type SectionResult,
  getAudit, getAuditPdf, getAuditResults, getAuditStatus,
} from "@/lib/api";
import { SECTION_LABELS, computeDashboardStats } from "@/lib/dashboard-utils";

const POLL_INTERVAL_MS = 2000;
const IN_PROGRESS_STATUSES: AuditStatus[] = ["pending", "crawling", "analyzing", "generating_report"];

function DashboardContent() {
  const searchParams = useSearchParams();
  const auditId = searchParams.get("audit");

  const [audit, setAudit] = useState<Audit | null>(null);
  const [status, setStatus] = useState<AuditStatus | null>(null);
  const [progress, setProgress] = useState(0);
  const [results, setResults] = useState<AuditResultsOut | null>(null);
  const [pdf, setPdf] = useState<ReportOut | null>(null);
  const [fetchError, setFetchError] = useState<string | null>(null);

  useEffect(() => {
    if (!auditId) return;
    let cancelled = false;

    async function poll() {
      try {
        const s = await getAuditStatus(auditId!);
        if (cancelled) return;
        setStatus(s.status);
        setProgress(s.progress);

        if (s.status === "completed" || s.status === "failed") {
          const [auditRow, resultsRow, pdfRow] = await Promise.all([
            getAudit(auditId!),
            s.status === "completed" ? getAuditResults(auditId!) : Promise.resolve(null),
            s.status === "completed" ? getAuditPdf(auditId!) : Promise.resolve(null),
          ]);
          if (cancelled) return;
          setAudit(auditRow);
          setResults(resultsRow);
          setPdf(pdfRow);
          return;
        }
      } catch (err) {
        if (!cancelled) setFetchError(err instanceof Error ? err.message : "Failed to load audit");
        return;
      }
      if (!cancelled) setTimeout(poll, POLL_INTERVAL_MS);
    }

    poll();
    return () => {
      cancelled = true;
    };
  }, [auditId]);

  if (!auditId) {
    return <p className="text-foreground/60">No audit id provided. Start a new audit from the home page.</p>;
  }

  if (fetchError) {
    return <p className="text-red-400">{fetchError}</p>;
  }

  if (status && IN_PROGRESS_STATUSES.includes(status)) {
    return (
      <Card className="w-full max-w-lg">
        <CardHeader>
          <CardTitle>Audit in progress</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <p className="text-sm capitalize text-foreground/60">{status.replace("_", " ")}...</p>
          <Progress value={progress} />
        </CardContent>
      </Card>
    );
  }

  if (status === "failed") {
    return (
      <Card className="w-full max-w-lg">
        <CardHeader>
          <CardTitle>Audit failed</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-red-400">{audit?.error_message ?? "The audit could not be completed."}</p>
        </CardContent>
      </Card>
    );
  }

  if (!results || !results.score) {
    return <p className="text-foreground/60">Loading results...</p>;
  }

  const sectionEntries = results.sections.filter((s) => s.section !== "ai_recommendations") as {
    section: string;
    data: SectionResult;
  }[];
  const aiEntry = results.sections.find((s) => s.section === "ai_recommendations");
  const ai = (aiEntry?.data as AiRecommendations | undefined) ?? null;
  const stats = computeDashboardStats(sectionEntries);

  return (
    <div className="flex w-full max-w-5xl flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold">{audit?.url}</h1>
          {audit?.completed_at && (
            <p className="text-sm text-foreground/50">
              Audited on {new Date(audit.completed_at).toLocaleString()}
            </p>
          )}
        </div>
        {pdf ? (
          <a href={pdf.pdf_url} target="_blank" rel="noreferrer">
            <Button>Download PDF Report</Button>
          </a>
        ) : (
          <Button disabled>PDF generating...</Button>
        )}
      </div>

      <ScoreSummary
        score={results.score}
        totalIssues={stats.totalIssues}
        totalPassed={stats.totalPassed}
        criticalCount={stats.criticalIssues.length}
      />

      {stats.criticalIssues.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base text-red-400">Critical Issues</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="list-inside list-disc space-y-1 text-sm">
              {stats.criticalIssues.map((issue, i) => <li key={i}>{issue}</li>)}
            </ul>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {sectionEntries.map(({ section, data }) => (
          <SectionCard key={section} label={SECTION_LABELS[section] ?? section} data={data} />
        ))}
      </div>

      <RecommendationsPanel ai={ai} />
      <RoadmapPanel ai={ai} />
    </div>
  );
}

export default function DashboardPage() {
  return (
    <main className="flex min-h-[calc(100vh-56px)] flex-col items-center gap-6 px-4 py-10">
      <Suspense fallback={<p className="text-foreground/60">Loading...</p>}>
        <DashboardContent />
      </Suspense>
    </main>
  );
}
