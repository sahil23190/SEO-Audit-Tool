"use client";

import { useEffect, useState } from "react";

import { ProgressRing } from "@/components/ui/progress-ring";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { Audit, AuditResultsOut, SectionResult } from "@/lib/api";
import { computeDashboardStats, scoreVariant } from "@/lib/dashboard-utils";
import { extractIssues } from "@/lib/extract-issues";

export function StepReveal({
  audit, results, onViewDashboard,
}: {
  audit: Audit;
  results: AuditResultsOut;
  onViewDashboard: () => void;
}) {
  const [animatedPercent, setAnimatedPercent] = useState(0);

  const score = results.score!;
  const sectionEntries = results.sections.filter((s) => s.section !== "ai_recommendations") as {
    section: string;
    data: SectionResult;
  }[];
  const stats = computeDashboardStats(sectionEntries);
  const criticalCount = sectionEntries
    .flatMap(({ section, data }) => extractIssues(section, data))
    .filter((issue) => issue.severity === "critical").length;

  useEffect(() => {
    const frame = requestAnimationFrame(() => setAnimatedPercent(score.overall_score));
    return () => cancelAnimationFrame(frame);
  }, [score.overall_score]);

  return (
    <div className="animate-wizard-rise w-full max-w-md">
      <Card>
        <CardContent className="flex flex-col items-center pt-6 text-center">
          <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-primary">Audit complete</p>
          <p className="mb-4 truncate text-sm text-foreground/50">{audit.url.replace(/^https?:\/\//, "")}</p>

          <ProgressRing percent={animatedPercent} size={150}>
            <span className="text-4xl font-bold">{Math.round(score.overall_score)}</span>
            <Badge variant={scoreVariant(score.overall_score)} className="mt-1.5">GRADE {score.grade}</Badge>
          </ProgressRing>

          <div className="my-7 flex justify-center gap-8">
            <div>
              <b className="block text-xl font-bold">{stats.totalIssues}</b>
              <span className="text-[11px] text-foreground/50">Issues found</span>
            </div>
            <div>
              <b className="block text-xl font-bold text-red-400">{criticalCount}</b>
              <span className="text-[11px] text-foreground/50">Critical</span>
            </div>
            <div>
              <b className="block text-xl font-bold">{sectionEntries.length}</b>
              <span className="text-[11px] text-foreground/50">Areas checked</span>
            </div>
          </div>

          <Button className="w-full" onClick={onViewDashboard}>View Full Dashboard →</Button>
        </CardContent>
      </Card>
    </div>
  );
}
