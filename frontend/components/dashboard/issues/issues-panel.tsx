"use client";

import { useMemo, useState } from "react";

import { IssueFilterBar } from "@/components/dashboard/issues/issue-filter-bar";
import { IssueSeverityGroup } from "@/components/dashboard/issues/issue-severity-group";
import type { ExtractedIssue } from "@/lib/extract-issues";

type SeverityFilter = "all" | "critical" | "warning";

function matchesQuery(issue: ExtractedIssue, query: string): boolean {
  if (!query) return true;
  const q = query.toLowerCase();
  return issue.message.toLowerCase().includes(q) || issue.urls.some((u) => u.toLowerCase().includes(q));
}

/** The "full" issue view -- search + severity filter chips + collapsible
 * Critical/Warnings groups. Used for the dashboard's top-level Critical
 * Issues card; per-category SectionCard tiles use bare IssueCards instead
 * since a search bar doesn't fit at tile size. */
export function IssuesPanel({ issues }: { issues: ExtractedIssue[] }) {
  const [query, setQuery] = useState("");
  const [severity, setSeverity] = useState<SeverityFilter>("all");

  const filtered = useMemo(
    () => issues.filter((i) => (severity === "all" || i.severity === severity) && matchesQuery(i, query)),
    [issues, query, severity],
  );
  const critical = filtered.filter((i) => i.severity === "critical");
  const warning = filtered.filter((i) => i.severity === "warning");

  return (
    <div className="max-w-3xl">
      <IssueFilterBar query={query} onQueryChange={setQuery} severity={severity} onSeverityChange={setSeverity} />
      {filtered.length === 0 ? (
        <p className="py-4 text-sm text-foreground/50">No issues match your search.</p>
      ) : (
        <>
          <IssueSeverityGroup severity="critical" issues={critical} defaultOpen />
          <IssueSeverityGroup severity="warning" issues={warning} />
        </>
      )}
    </div>
  );
}
