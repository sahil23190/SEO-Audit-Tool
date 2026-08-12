"use client";

import { useEffect, useState } from "react";
import { Lightbulb } from "lucide-react";

import { ProgressRing } from "@/components/ui/progress-ring";
import type { AuditStatus, SectionKey } from "@/lib/api";
import { SECTION_LABELS } from "@/lib/dashboard-utils";
import { cn } from "@/lib/utils";

const TIPS = [
  "Pages with a missing meta description lose out on click-through even when they rank well.",
  "AI answer engines like ChatGPT and Perplexity now influence discovery as much as classic search — that's what AI Search Readiness tracks.",
  "Duplicate title tags confuse search engines about which page to rank — one of the most common critical issues.",
  "Broken internal links quietly bleed link equity across a site — small fix, real impact.",
  "Images without alt text are invisible to both accessibility tools and AI search crawlers.",
  "Schema markup helps AI platforms describe your business correctly when they cite you.",
];

interface ChecklistItem {
  label: string;
  state: "pending" | "active" | "done";
}

function buildChecklist(categories: SectionKey[], status: AuditStatus | null, progress: number): ChecklistItem[] {
  const crawlState: ChecklistItem["state"] =
    !status || status === "pending" || status === "crawling" ? "active" : "done";

  const analyzing = status === "analyzing";
  const pastAnalyzing = status === "generating_report" || status === "completed";
  const categoryState: ChecklistItem["state"] = pastAnalyzing ? "done" : analyzing ? "active" : "pending";

  const aiState: ChecklistItem["state"] =
    status === "completed" ? "done" : status === "generating_report" ? "active" : "pending";

  return [
    { label: "Crawling pages", state: crawlState },
    ...categories.map((key) => ({ label: `Checking ${SECTION_LABELS[key] ?? key}`, state: categoryState })),
    { label: "Generating AI recommendations", state: aiState },
  ];
}

function headlineFor(status: AuditStatus | null, categoryCount: number): string {
  switch (status) {
    case "pending":
    case "crawling":
      return "Crawling your site…";
    case "analyzing":
      return `Analyzing ${categoryCount} categor${categoryCount === 1 ? "y" : "ies"}…`;
    case "generating_report":
      return "Generating your report…";
    case "completed":
      return "Done — building your report…";
    default:
      return "Starting audit…";
  }
}

export function StepProcessing({
  url, categories, status, progress,
}: {
  url: string;
  categories: SectionKey[];
  status: AuditStatus | null;
  progress: number;
}) {
  const [tipIndex, setTipIndex] = useState(0);
  const [tipVisible, setTipVisible] = useState(true);

  useEffect(() => {
    const interval = setInterval(() => {
      setTipVisible(false);
      setTimeout(() => {
        setTipIndex((i) => (i + 1) % TIPS.length);
        setTipVisible(true);
      }, 350);
    }, 4200);
    return () => clearInterval(interval);
  }, []);

  const checklist = buildChecklist(categories, status, progress);
  const hostname = url.replace(/^https?:\/\//, "").split("/")[0];

  return (
    <div className="animate-wizard-rise flex w-full max-w-lg flex-col items-center text-center">
      <ProgressRing percent={progress} size={172}>
        <span className="text-4xl font-bold">{Math.round(progress)}%</span>
        <span className="mt-1 text-[10.5px] uppercase tracking-wide text-foreground/50">Auditing</span>
      </ProgressRing>

      <h1 className="mb-1.5 mt-6 text-xl font-bold">{headlineFor(status, categories.length)}</h1>
      <p className="mb-7 text-sm text-foreground/60">
        Scanning <b className="text-foreground/80">{hostname}</b> — this usually takes about a minute.
      </p>

      <div className="mb-5 w-full rounded-2xl border border-border bg-card p-1.5 text-left">
        {checklist.map((item, i) => (
          <div
            key={i}
            className={cn("flex items-center gap-3 rounded-lg px-3 py-2.5 transition-colors", item.state === "active" && "bg-white/[0.04]")}
          >
            <div
              className={cn(
                "flex h-5 w-5 shrink-0 items-center justify-center rounded-full border transition-all",
                item.state === "pending" && "border-border",
                item.state === "active" && "border-primary shadow-[0_0_0_3px_hsl(var(--primary)/0.15)]",
                item.state === "done" && "border-emerald-500 bg-emerald-500 text-emerald-950",
              )}
            >
              {item.state === "active" && <span className="h-1.5 w-1.5 animate-blink-dot rounded-full bg-primary" />}
              {item.state === "done" && <span className="text-[10px]">✓</span>}
            </div>
            <span className={cn("text-sm", item.state === "pending" ? "text-foreground/40" : "text-foreground")}>
              {item.label}
            </span>
          </div>
        ))}
      </div>

      <div className="flex w-full items-center gap-3 rounded-2xl border border-border bg-gradient-to-br from-white/[0.03] to-transparent p-4 text-left">
        <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary/15 text-primary">
          <Lightbulb className="h-3.5 w-3.5" />
        </div>
        <p className={cn("text-xs leading-relaxed text-foreground/70 transition-opacity duration-300", tipVisible ? "opacity-100" : "opacity-0")}>
          {TIPS[tipIndex]}
        </p>
      </div>
    </div>
  );
}
