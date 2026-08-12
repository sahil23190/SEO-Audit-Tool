import {
  Code2, FileText, Gauge, Search, Shield, Smartphone, Sparkles, Wrench, type LucideIcon,
} from "lucide-react";

import { IssueCard } from "@/components/dashboard/issues/issue-card";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { SectionResult } from "@/lib/api";
import { extractIssues } from "@/lib/extract-issues";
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

export function SectionCard({ section, label, data }: { section: string; label: string; data: SectionResult }) {
  const issues = extractIssues(section, data);
  const passed = data.passed ?? [];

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
          <div className="mb-3 flex flex-col gap-2">
            {issues.map((issue) => <IssueCard key={issue.id} issue={issue} />)}
          </div>
        )}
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
