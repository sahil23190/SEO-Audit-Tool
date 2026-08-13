"use client";

import { useState } from "react";
import {
  Check, Code2, FileText, Gauge, Search, Shield, Smartphone, Sparkles, Wrench, type LucideIcon,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { SectionKey } from "@/lib/api";
import { WEIGHTED_SECTIONS } from "@/lib/dashboard-utils";
import { cn } from "@/lib/utils";

const CATEGORIES: { key: SectionKey; title: string; description: string; icon: LucideIcon }[] = [
  { key: "technical", title: "Technical SEO", description: "Crawlability, canonicals, broken links", icon: Wrench },
  { key: "onpage", title: "On-Page SEO", description: "Titles, meta descriptions, headings", icon: Search },
  { key: "content", title: "Content SEO", description: "Thin & duplicate content", icon: FileText },
  { key: "schema", title: "Schema Markup", description: "Structured data coverage", icon: Code2 },
  { key: "security", title: "Security", description: "HTTPS, headers, mixed content", icon: Shield },
  { key: "mobile", title: "Mobile SEO", description: "Touch targets, viewport", icon: Smartphone },
  { key: "performance", title: "Performance", description: "Load speed, Core Web Vitals", icon: Gauge },
  { key: "geo_aeo", title: "AI Search Readiness", description: "Visibility in ChatGPT, Claude, Gemini", icon: Sparkles },
];

const WEIGHTED_SET = new Set(WEIGHTED_SECTIONS);

export function StepChooseScope({
  initial, onSubmit, onBack, stepLabel,
}: {
  initial: SectionKey[];
  onSubmit: (categories: SectionKey[]) => void;
  onBack: () => void;
  stepLabel: string;
}) {
  const [selected, setSelected] = useState<Set<SectionKey>>(new Set(initial));

  const hasWeighted = [...selected].some((key) => WEIGHTED_SET.has(key));
  const allOn = selected.size === CATEGORIES.length;

  function toggle(key: SectionKey) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key); else next.add(key);
      return next;
    });
  }

  function toggleAll() {
    setSelected(allOn ? new Set() : new Set(CATEGORIES.map((c) => c.key)));
  }

  return (
    <div className="animate-wizard-rise w-full max-w-lg">
      <Card>
        <CardContent className="pt-6">
          <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-primary">{stepLabel}</p>
          <h1 className="mb-2 text-xl font-bold">Choose what to audit</h1>
          <p className="mb-5 text-sm text-foreground/60">
            We&apos;ll check these areas and roll them into your overall score. You can re-run individual
            sections any time.
          </p>

          <div className="mb-3 flex items-center justify-between">
            <span className="text-xs text-foreground/50">{selected.size} of {CATEGORIES.length} selected</span>
            <button type="button" onClick={toggleAll} className="text-xs font-semibold text-primary">
              {allOn ? "Deselect all" : "Select all"}
            </button>
          </div>

          <div className="mb-5 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            {CATEGORIES.map(({ key, title, description, icon: Icon }) => {
              const on = selected.has(key);
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => toggle(key)}
                  className={cn(
                    "flex items-start gap-2.5 rounded-xl border p-3 text-left transition-colors",
                    on ? "border-primary bg-primary/10" : "border-border bg-white/[0.02] hover:border-border/80",
                  )}
                >
                  <div
                    className={cn(
                      "mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border transition-colors",
                      on ? "border-primary bg-primary text-primary-foreground" : "border-foreground/30",
                    )}
                  >
                    {on && <Check className="h-3 w-3" />}
                  </div>
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5 text-xs font-semibold">
                      <Icon className="h-3.5 w-3.5 text-foreground/50" />
                      {title}
                    </div>
                    <p className="mt-0.5 text-[11px] leading-snug text-foreground/50">{description}</p>
                  </div>
                </button>
              );
            })}
          </div>

          {!hasWeighted && (
            <p className="mb-3 text-xs text-amber-400">
              Select at least one scored category (Mobile SEO alone doesn&apos;t contribute to a score).
            </p>
          )}

          <Button
            className="w-full"
            disabled={!hasWeighted}
            onClick={() => onSubmit([...selected])}
          >
            Run Audit →
          </Button>
          <button
            type="button"
            onClick={onBack}
            className="mt-4 w-full text-center text-sm text-foreground/50 hover:text-foreground/80"
          >
            ← Back
          </button>
        </CardContent>
      </Card>
    </div>
  );
}
