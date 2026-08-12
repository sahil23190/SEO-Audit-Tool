"use client";

import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";

import { IssueCard } from "@/components/dashboard/issues/issue-card";
import type { ExtractedIssue } from "@/lib/extract-issues";

const LABELS: Record<string, string> = { critical: "Critical", warning: "Warnings" };

export function IssueSeverityGroup({
  severity, issues, defaultOpen = false,
}: {
  severity: string;
  issues: ExtractedIssue[];
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);
  if (issues.length === 0) return null;

  return (
    <div className="mb-3 last:mb-0">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center gap-2 rounded-md py-1.5 text-left text-sm font-semibold text-foreground/80 hover:text-foreground"
      >
        {open ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
        {LABELS[severity] ?? severity} ({issues.length})
      </button>
      {open && (
        <div className="flex flex-col gap-2 pl-6 pt-1">
          {issues.map((issue) => <IssueCard key={issue.id} issue={issue} />)}
        </div>
      )}
    </div>
  );
}
