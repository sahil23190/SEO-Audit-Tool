"use client";

import { useState } from "react";
import {
  Code2, FileText, Gauge, Search, Shield, Smartphone, Sparkles, Wrench, type LucideIcon,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { SectionResult } from "@/lib/api";
import { scoreVariant } from "@/lib/dashboard-utils";

const SECTION_ICONS: Record<string, LucideIcon> = {
  technical: Wrench,
  onpage: Search,
  content: FileText,
  schema: Code2,
  security: Shield,
  mobile: Smartphone,
  performance: Gauge,
  geo_aeo: Sparkles,
};

const ACCENT_BORDER: Record<"success" | "warning" | "danger", string> = {
  success: "border-l-emerald-500",
  warning: "border-l-amber-500",
  danger: "border-l-red-500",
};

// The backend truncates long issue strings for readability (e.g. "23 pair(s)
// of near-duplicate content: a~b (73%); ... (+22 more)") -- the "+N more"
// text used to be static, with no way to actually see the rest. The full,
// untruncated data for these is already sent alongside `issues` as its own
// structured field; this renders it as its own expandable block instead of
// duplicating (and re-truncating) it as more prose.
interface BrokenLink {
  url: string;
  status: number;
  error?: string | null;
  found_on?: { page: string; anchor_text?: string }[];
}

interface DuplicatePair {
  page_a: string;
  page_b: string;
  similarity: number;
}

// Deliberately doesn't say "+N more" -- the backend's own issue-summary
// text for these findings already ends with a plain-text "(+N more)" tail
// (not clickable), and reusing the same wording for the *actual* clickable
// control right next to it made the two indistinguishable in practice
// (confirmed by testing: a click landed on the inert backend text instead
// of this button because both said the same thing). "Show all N" /
// "Show fewer" reads unambiguously as an action, not a repeat of the count.
function ShowMoreButton({
  expanded, remaining, noun, onClick,
}: { expanded: boolean; remaining: number; noun: string; onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="mt-1 rounded-full border border-white/15 px-2.5 py-0.5 text-xs text-foreground/70 hover:bg-white/5 hover:text-foreground"
    >
      {expanded ? "Show fewer" : `Show all ${remaining + 5} ${noun}`}
    </button>
  );
}

function BrokenLinksDetail({ items }: { items: BrokenLink[] }) {
  const [expanded, setExpanded] = useState(false);
  const shown = expanded ? items : items.slice(0, 5);

  return (
    <div className="mb-3">
      <p className="mb-1 text-xs font-medium uppercase text-foreground/50">Broken Links ({items.length})</p>
      <ul className="list-inside list-disc space-y-0.5 text-sm">
        {shown.map((item, i) => (
          <li key={i} className="text-red-400">
            {item.url} <span className="text-foreground/50">({item.status || item.error || "failed"})</span>
            {item.found_on && item.found_on.length > 0 && (
              <span className="text-foreground/50"> -- on {item.found_on[0].page}</span>
            )}
          </li>
        ))}
      </ul>
      {items.length > 5 && (
        <ShowMoreButton
          expanded={expanded} remaining={items.length - 5} noun="broken links"
          onClick={() => setExpanded((v) => !v)}
        />
      )}
    </div>
  );
}

function DuplicateContentDetail({ items }: { items: DuplicatePair[] }) {
  const [expanded, setExpanded] = useState(false);
  const shown = expanded ? items : items.slice(0, 5);

  return (
    <div className="mb-3">
      <p className="mb-1 text-xs font-medium uppercase text-foreground/50">Near-Duplicate Pages ({items.length})</p>
      <ul className="list-inside list-disc space-y-0.5 text-sm">
        {shown.map((item, i) => (
          <li key={i} className="text-red-400">
            {item.page_a} ~ {item.page_b}{" "}
            <span className="text-foreground/50">({Math.round(item.similarity * 100)}% similar)</span>
          </li>
        ))}
      </ul>
      {items.length > 5 && (
        <ShowMoreButton
          expanded={expanded} remaining={items.length - 5} noun="pairs"
          onClick={() => setExpanded((v) => !v)}
        />
      )}
    </div>
  );
}

function OrphanPagesDetail({ items }: { items: string[] }) {
  const [expanded, setExpanded] = useState(false);
  const shown = expanded ? items : items.slice(0, 5);

  return (
    <div className="mb-3">
      <p className="mb-1 text-xs font-medium uppercase text-foreground/50">Orphan Pages ({items.length})</p>
      <ul className="list-inside list-disc space-y-0.5 text-sm">
        {shown.map((url, i) => (
          <li key={i} className="text-red-400">{url}</li>
        ))}
      </ul>
      {items.length > 5 && (
        <ShowMoreButton
          expanded={expanded} remaining={items.length - 5} noun="orphan pages"
          onClick={() => setExpanded((v) => !v)}
        />
      )}
    </div>
  );
}

export function SectionCard({ section, label, data }: { section: string; label: string; data: SectionResult }) {
  const [issuesExpanded, setIssuesExpanded] = useState(false);
  const issues = data.issues ?? [];
  const passed = data.passed ?? [];
  const shownIssues = issuesExpanded ? issues : issues.slice(0, 5);

  const brokenLinks = Array.isArray(data.broken_links) ? (data.broken_links as BrokenLink[]) : [];
  const duplicateContent = Array.isArray(data.duplicate_content) ? (data.duplicate_content as DuplicatePair[]) : [];
  const internalLinks = data.internal_links as { orphan_pages?: string[] } | undefined;
  const orphanPages = Array.isArray(internalLinks?.orphan_pages) ? internalLinks!.orphan_pages! : [];

  const variant = scoreVariant(data.score);
  const Icon = SECTION_ICONS[section];

  return (
    <Card className={`border-l-4 ${ACCENT_BORDER[variant]}`}>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <div className="flex items-center gap-2">
          {Icon && <Icon className="h-4 w-4 text-foreground/50" />}
          <CardTitle className="text-base">{label}</CardTitle>
        </div>
        <Badge variant={variant}>{Math.round(data.score)}/100</Badge>
      </CardHeader>
      <CardContent>
        {issues.length > 0 && (
          <div className="mb-3">
            <p className="mb-1 text-xs font-medium uppercase text-foreground/50">Issues</p>
            <ul className="list-inside list-disc space-y-0.5 text-sm">
              {shownIssues.map((issue, i) => (
                <li key={i} className="text-red-400">{issue}</li>
              ))}
            </ul>
            {issues.length > 5 && (
              <ShowMoreButton
                expanded={issuesExpanded}
                remaining={issues.length - 5}
                noun="issues"
                onClick={() => setIssuesExpanded((v) => !v)}
              />
            )}
          </div>
        )}
        {brokenLinks.length > 0 && <BrokenLinksDetail items={brokenLinks} />}
        {duplicateContent.length > 0 && <DuplicateContentDetail items={duplicateContent} />}
        {orphanPages.length > 0 && <OrphanPagesDetail items={orphanPages} />}
        {passed.length > 0 && (
          <div>
            <p className="mb-1 text-xs font-medium uppercase text-foreground/50">Passed</p>
            <ul className="list-inside list-disc space-y-0.5 text-sm">
              {passed.slice(0, 3).map((item, i) => (
                <li key={i} className="text-emerald-400">{item}</li>
              ))}
            </ul>
          </div>
        )}
        {issues.length === 0 && passed.length === 0 && (
          <p className="text-sm text-foreground/50">No findings recorded.</p>
        )}
      </CardContent>
    </Card>
  );
}
