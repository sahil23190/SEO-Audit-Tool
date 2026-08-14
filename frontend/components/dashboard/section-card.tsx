"use client";

import { useState } from "react";
import { CheckCircle2, ChevronDown, ChevronRight } from "lucide-react";

import { IssueCard } from "@/components/dashboard/issues/issue-card";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { SectionResult } from "@/lib/api";
import { extractIssues } from "@/lib/extract-issues";
import { SECTION_ICONS, scoreVariant } from "@/lib/dashboard-utils";

const ACCENT_BORDER: Record<"success" | "warning" | "danger", string> = {
  success: "border-l-emerald-500",
  warning: "border-l-amber-500",
  danger: "border-l-red-500",
};

// Capping the default view keeps every category tile roughly the same
// height in the grid -- without it, a category with 20+ findings (e.g.
// On-Page) towers over one with 2, making the whole grid look uneven.
const VISIBLE_ISSUES_DEFAULT = 4;

export function SectionCard({ section, label, data }: { section: string; label: string; data: SectionResult }) {
  const [showAll, setShowAll] = useState(false);
  const issues = extractIssues(section, data);
  const passed = data.passed ?? [];
  const hiddenCount = issues.length - VISIBLE_ISSUES_DEFAULT;
  const visibleIssues = showAll ? issues : issues.slice(0, VISIBLE_ISSUES_DEFAULT);

  const variant = scoreVariant(data.score);
  const Icon = SECTION_ICONS[section];

  return (
    <Card className={`flex h-full flex-col border-l-4 ${ACCENT_BORDER[variant]}`}>
      <CardHeader className="flex-row items-center justify-between space-y-0 pb-3">
        <div className="flex items-center gap-2">
          {Icon && <Icon className="h-4 w-4 text-foreground/50" />}
          <CardTitle className="text-base">{label}</CardTitle>
        </div>
        <Badge variant={variant}>{Math.round(data.score)}/100</Badge>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col pt-0">
        {visibleIssues.length > 0 && (
          <div className="mb-3 flex flex-col gap-1.5">
            {visibleIssues.map((issue) => <IssueCard key={issue.id} issue={issue} compact />)}
          </div>
        )}
        {hiddenCount > 0 && (
          <button
            type="button"
            onClick={() => setShowAll((v) => !v)}
            className="mb-3 flex items-center gap-1 text-xs font-medium text-primary hover:underline"
          >
            {showAll ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
            {showAll ? "Show fewer issues" : `View all ${issues.length} issues →`}
          </button>
        )}
        <div className={visibleIssues.length > 0 || hiddenCount > 0 ? "mt-auto" : undefined}>
          {passed.length > 0 && (
            <div>
              <p className="mb-1.5 text-xs font-medium uppercase text-foreground/50">Passed</p>
              <ul className="flex flex-col gap-1">
                {passed.slice(0, 3).map((item, i) => (
                  <li key={i} className="flex items-start gap-1.5 text-sm text-emerald-400">
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {issues.length === 0 && passed.length === 0 && (
            <p className="text-sm text-foreground/50">No findings recorded.</p>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
