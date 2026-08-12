"use client";

import { useState } from "react";
import { AlertTriangle, ChevronDown, ChevronRight, XCircle } from "lucide-react";

import { AffectedUrlList } from "@/components/dashboard/issues/affected-url-list";
import { Badge } from "@/components/ui/badge";
import type { ExtractedIssue } from "@/lib/extract-issues";
import { cn } from "@/lib/utils";

const SEVERITY_STYLE = {
  critical: { border: "border-l-red-500", icon: XCircle, iconClass: "text-red-400", badge: "danger" as const },
  warning: { border: "border-l-amber-500", icon: AlertTriangle, iconClass: "text-amber-400", badge: "warning" as const },
};

export function IssueCard({ issue }: { issue: ExtractedIssue }) {
  const [expanded, setExpanded] = useState(false);
  const style = SEVERITY_STYLE[issue.severity];
  const Icon = style.icon;
  const hasUrls = issue.urls.length > 0;

  return (
    <div className={cn("rounded-lg border-l-4 border border-border bg-white/[0.02] px-3 py-2.5", style.border)}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-2">
          <Icon className={cn("mt-0.5 h-4 w-4 shrink-0", style.iconClass)} />
          <div className="min-w-0">
            <p className="text-sm font-semibold leading-snug">{issue.message}</p>
            {issue.detail && <p className="mt-0.5 text-xs leading-snug text-foreground/50">{issue.detail}</p>}
          </div>
        </div>
        {hasUrls && <Badge variant={style.badge} className="shrink-0">{issue.urls.length} URL{issue.urls.length === 1 ? "" : "s"}</Badge>}
      </div>

      {hasUrls && (
        <>
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="mt-2 flex items-center gap-1 text-xs font-medium text-primary hover:underline"
          >
            {expanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
            {expanded ? "Hide affected URLs" : "View affected URLs"}
          </button>
          {expanded && <AffectedUrlList urls={issue.urls} />}
        </>
      )}
    </div>
  );
}
