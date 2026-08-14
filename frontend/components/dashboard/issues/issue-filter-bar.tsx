"use client";

import { Search } from "lucide-react";

import { Input } from "@/components/ui/input";

export function IssueFilterBar({ query, onQueryChange }: { query: string; onQueryChange: (value: string) => void }) {
  return (
    <div className="relative mb-3">
      <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-foreground/40" />
      <Input
        value={query}
        onChange={(e) => onQueryChange(e.target.value)}
        placeholder="Search critical issues or URLs..."
        className="h-9 pl-8 text-sm"
      />
    </div>
  );
}
