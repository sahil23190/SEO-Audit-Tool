"use client";

import { Search } from "lucide-react";

import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

type SeverityFilter = "all" | "critical" | "warning";

const CHIPS: { value: SeverityFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "critical", label: "Critical" },
  { value: "warning", label: "Warnings" },
];

export function IssueFilterBar({
  query, onQueryChange, severity, onSeverityChange,
}: {
  query: string;
  onQueryChange: (value: string) => void;
  severity: SeverityFilter;
  onSeverityChange: (value: SeverityFilter) => void;
}) {
  return (
    <div className="mb-3 flex flex-wrap items-center gap-2">
      <div className="relative min-w-[220px] flex-1">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-foreground/40" />
        <Input
          value={query}
          onChange={(e) => onQueryChange(e.target.value)}
          placeholder="Search issues or URLs..."
          className="h-9 pl-8 text-sm"
        />
      </div>
      <div className="flex gap-1.5">
        {CHIPS.map((chip) => (
          <button
            key={chip.value}
            type="button"
            onClick={() => onSeverityChange(chip.value)}
            className={cn(
              "rounded-full border px-3 py-1 text-xs font-medium transition-colors",
              severity === chip.value
                ? "border-primary bg-primary/15 text-primary"
                : "border-border text-foreground/60 hover:text-foreground",
            )}
          >
            {chip.label}
          </button>
        ))}
      </div>
    </div>
  );
}
