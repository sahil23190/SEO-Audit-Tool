"use client";

import { useMemo, useState } from "react";

import { IssueCard } from "@/components/dashboard/issues/issue-card";
import { IssueFilterBar } from "@/components/dashboard/issues/issue-filter-bar";
import type { ExtractedIssue } from "@/lib/extract-issues";

function matchesQuery(issue: ExtractedIssue, query: string): boolean {
  if (!query) return true;
  const q = query.toLowerCase();
  return issue.message.toLowerCase().includes(q) || issue.urls.some((u) => u.toLowerCase().includes(q));
}

/** Always fed critical-only issues (see dashboard/page.tsx) -- a severity
 * filter over a single-severity list had nothing to filter, so this is
 * just a search box over a flat, always-visible list of issue cards
 * rather than a collapsible severity-grouped accordion. */
export function IssuesPanel({ issues }: { issues: ExtractedIssue[] }) {
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => issues.filter((i) => matchesQuery(i, query)), [issues, query]);

  return (
    <div>
      <IssueFilterBar query={query} onQueryChange={setQuery} />
      {filtered.length === 0 ? (
        <p className="py-4 text-sm text-foreground/50">No issues match your search.</p>
      ) : (
        <div className="flex flex-col gap-2">
          {filtered.map((issue) => <IssueCard key={issue.id} issue={issue} />)}
        </div>
      )}
    </div>
  );
}
