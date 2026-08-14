"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { CheckCircle2, ShieldAlert } from "lucide-react";

import { CategoryScoreCard } from "@/components/dashboard/category-score-card";
import { DashboardHeader } from "@/components/dashboard/dashboard-header";
import { IssuesPanel } from "@/components/dashboard/issues/issues-panel";
import { RecommendationsPanel } from "@/components/dashboard/recommendations-panel";
import { RoadmapPanel } from "@/components/dashboard/roadmap-panel";
import { SectionCard } from "@/components/dashboard/section-card";
import { StatTiles } from "@/components/dashboard/stat-tiles";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import {
  type Audit, type AiRecommendations, type AuditResultsOut, type AuditStatus, type ReportOut, type SectionResult,
  getAudit, getAuditPdf, getAuditResults, getAuditStatus,
} from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { useDashboardNav } from "@/lib/dashboard-nav-context";
import { SECTION_LABELS, buildSectionNavItems, computeDashboardStats } from "@/lib/dashboard-utils";
import { extractIssues } from "@/lib/extract-issues";

const POLL_INTERVAL_MS = 2000;
const IN_PROGRESS_STATUSES: AuditStatus[] = ["pending", "crawling", "analyzing", "generating_report"];

function DashboardContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const auditId = searchParams.get("audit");
  const { setSections } = useDashboardNav();
  const { user, loading: authLoading } = useAuth();

  const [audit, setAudit] = useState<Audit | null>(null);
  const [status, setStatus] = useState<AuditStatus | null>(null);
  const [progress, setProgress] = useState(0);
  const [results, setResults] = useState<AuditResultsOut | null>(null);
  const [pdf, setPdf] = useState<ReportOut | null>(null);
  const [fetchError, setFetchError] = useState<string | null>(null);

  // Viewing a specific audit never required login -- audits are anonymous
  // by design, and this page is reachable straight off the wizard before
  // anyone has signed up. But if you WERE signed in and then sign out
  // while looking at one, you should get bounced like /audits and
  // /keywords do, rather than the page just quietly sitting there still
  // showing everything. wasAuthenticated only flips true once a real
  // session is observed, so a visitor who was never logged in (the
  // anonymous case) never triggers this redirect.
  const wasAuthenticated = useRef(false);
  useEffect(() => {
    if (user) wasAuthenticated.current = true;
  }, [user]);
  useEffect(() => {
    if (!authLoading && !user && wasAuthenticated.current) {
      router.replace("/login");
    }
  }, [authLoading, user, router]);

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

  // Report the loaded audit's sections up to the sidebar's "On This Page"
  // jump list, and clear them on unmount so stale links don't linger once
  // the user navigates away (e.g. to /audits).
  useEffect(() => {
    if (!results || !results.score) {
      setSections([]);
      return;
    }
    const sectionEntries = results.sections.filter((s) => s.section !== "ai_recommendations") as {
      section: string;
      data: SectionResult;
    }[];
    const hasAi = results.sections.some((s) => s.section === "ai_recommendations");
    setSections(buildSectionNavItems(sectionEntries, hasAi));
    return () => setSections([]);
  }, [results, setSections]);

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

  if (!results || !results.score || !audit) {
    return <p className="text-foreground/60">Loading results...</p>;
  }

  const sectionEntries = results.sections.filter((s) => s.section !== "ai_recommendations") as {
    section: string;
    data: SectionResult;
  }[];
  const aiEntry = results.sections.find((s) => s.section === "ai_recommendations");
  const ai = (aiEntry?.data as AiRecommendations | undefined) ?? null;
  const stats = computeDashboardStats(sectionEntries);
  const criticalIssues = sectionEntries
    .flatMap(({ section, data }) => extractIssues(section, data))
    .filter((issue) => issue.severity === "critical");

  return (
    <div className="flex w-full flex-col gap-5">
      <DashboardHeader audit={audit} pdf={pdf} />

      <StatTiles
        score={results.score}
        totalIssues={stats.totalIssues}
        totalPassed={stats.totalPassed}
        criticalCount={criticalIssues.length}
      />

      <CategoryScoreCard score={results.score} />

      <Card className={criticalIssues.length > 0 ? "border-l-4 border-l-red-500" : "border-l-4 border-l-emerald-500"}>
        <CardHeader className="pb-3">
          <div className="flex items-center gap-2.5">
            {criticalIssues.length > 0 ? (
              <ShieldAlert className="h-5 w-5 shrink-0 text-red-400" />
            ) : (
              <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-400" />
            )}
            <div>
              <CardTitle className="text-base">Critical Issues</CardTitle>
              <p className="text-xs font-normal text-foreground/50">
                {criticalIssues.length > 0
                  ? `${criticalIssues.length} issue${criticalIssues.length === 1 ? "" : "s"} require attention`
                  : "No critical issues found"}
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {criticalIssues.length > 0 ? (
            <IssuesPanel issues={criticalIssues} />
          ) : (
            <p className="text-sm text-foreground/60">
              Nothing here is likely to be actively hurting your search rankings right now -- check the category
              cards below for lower-severity issues worth cleaning up.
            </p>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {sectionEntries.map(({ section, data }) => (
          <div key={section} id={`section-${section}`} className="scroll-mt-24">
            <SectionCard section={section} label={SECTION_LABELS[section] ?? section} data={data} />
          </div>
        ))}
      </div>

      <div id="section-ai-recommendations" className="scroll-mt-24">
        <RecommendationsPanel ai={ai} />
      </div>
      <div id="section-roadmap" className="scroll-mt-24">
        <RoadmapPanel ai={ai} />
      </div>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <Suspense fallback={<p className="text-foreground/60">Loading...</p>}>
      <DashboardContent />
    </Suspense>
  );
}
