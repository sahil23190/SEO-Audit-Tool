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

/** "Homepage" reads better than "/" for the single-affected-page case. */
function pageLabel(url: string): string {
  try {
    const path = new URL(url).pathname;
    return path === "/" || path === "" ? "Homepage" : path;
  } catch {
    return url;
  }
}

function hostnameOf(url: string): string {
  try {
    return new URL(url).hostname;
  } catch {
    return "";
  }
}

/** `compact` drives the SEO category cards (SectionCard) -- same data,
 * same interaction (expand to see affected URLs), just tighter padding
 * and no explanation text, since those cards are meant to be scannable
 * at a glance. The Critical Issues hero section uses the full version. */
export function IssueCard({ issue, compact = false }: { issue: ExtractedIssue; compact?: boolean }) {
  const [expanded, setExpanded] = useState(false);
  const style = SEVERITY_STYLE[issue.severity];
  const Icon = style.icon;
  const hasUrls = issue.urls.length > 0;
  const singleUrl = issue.urls.length === 1 ? issue.urls[0] : null;

  return (
    <div
      className={cn(
        "rounded-lg border-l-4 border border-border bg-white/[0.02]",
        style.border,
        compact ? "px-2.5 py-2" : "px-3 py-2.5",
        !compact && issue.severity === "critical" && "bg-red-500/[0.03]",
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-2">
          <Icon className={cn("mt-0.5 h-4 w-4 shrink-0", style.iconClass)} />
          <div className="min-w-0">
            <p className={cn("font-semibold leading-snug", compact ? "text-xs" : "text-sm")}>{issue.message}</p>
            {singleUrl && (
              <p className="mt-0.5 truncate text-xs text-foreground/50">
                {pageLabel(singleUrl)} · {hostnameOf(singleUrl)}
              </p>
            )}
            {!compact && issue.detail && <p className="mt-0.5 text-xs leading-snug text-foreground/50">{issue.detail}</p>}
          </div>
        </div>
        {issue.urls.length > 1 && (
          <Badge variant={style.badge} className="shrink-0">{issue.urls.length} URLs</Badge>
        )}
      </div>

      {hasUrls && (
        <>
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className={cn(
              "mt-2 flex items-center gap-1 font-medium text-primary hover:underline",
              compact ? "text-[11px]" : "text-xs",
            )}
          >
            {expanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
            {expanded ? "Hide" : "View Issue →"}
          </button>
          {expanded && <AffectedUrlList urls={issue.urls} />}
        </>
      )}
    </div>
  );
}
