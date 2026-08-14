import { AlertTriangle, CheckCircle2, Gauge, Info, ListTodo } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import type { SeoScore } from "@/lib/api";

function gradeVariant(grade: string): "success" | "warning" | "danger" {
  if (grade === "A+" || grade === "A") return "success";
  if (grade === "B" || grade === "C") return "warning";
  return "danger";
}

// Plain-language readout of the same grade the badge already shows --
// describes existing data, doesn't compute anything new.
function gradeStatusText(grade: string): string {
  if (grade === "A+" || grade === "A") return "Excellent — your site is in great shape";
  if (grade === "B") return "Good — some improvements recommended";
  if (grade === "C") return "Fair — several issues need attention";
  return "Needs work — critical issues found";
}

const TINT = {
  success: { text: "text-emerald-400", ring: "border-emerald-500/25 bg-emerald-500/[0.06]" },
  warning: { text: "text-amber-400", ring: "border-amber-500/25 bg-amber-500/[0.06]" },
  danger: { text: "text-red-400", ring: "border-red-500/25 bg-red-500/[0.06]" },
};

function StatTile({
  icon: Icon, label, value, tint, suffix, info,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: React.ReactNode;
  tint: "success" | "warning" | "danger" | "neutral";
  suffix?: React.ReactNode;
  info: string;
}) {
  const tintClass = {
    success: "text-emerald-400",
    warning: "text-amber-400",
    danger: "text-red-400",
    neutral: "text-foreground",
  }[tint];

  return (
    <Card>
      <CardContent className="flex flex-col gap-2.5 p-4">
        <div className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-foreground/50">
          <Icon className="h-3.5 w-3.5" />
          {label}
          <span title={info}><Info className="h-3 w-3 cursor-help text-foreground/30" /></span>
        </div>
        <div className={`flex items-baseline gap-2 text-2xl font-bold sm:text-3xl ${tintClass}`}>
          {value}
          {suffix}
        </div>
      </CardContent>
    </Card>
  );
}

export function StatTiles({
  score, totalIssues, totalPassed, criticalCount,
}: {
  score: SeoScore;
  totalIssues: number;
  totalPassed: number;
  criticalCount: number;
}) {
  const variant = gradeVariant(score.grade);
  const tint = TINT[variant];

  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      {/* Overall Score is the hero tile -- same grid slot as the others, so
         it stays "dominant, not dramatically larger" (tinted border/bg + a
         bigger number + a plain-language status line the others don't have). */}
      <Card className={`border ${tint.ring}`}>
        <CardContent className="flex flex-col gap-2.5 p-4">
          <div className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-foreground/50">
            <Gauge className="h-3.5 w-3.5" />
            Overall Score
            <span title="Weighted average across every audited category, out of 100.">
              <Info className="h-3 w-3 cursor-help text-foreground/30" />
            </span>
          </div>
          <div className="flex items-baseline gap-2">
            <span className={`text-3xl font-bold sm:text-4xl ${tint.text}`}>{Math.round(score.overall_score)}</span>
            <span className="text-base font-medium text-foreground/40">/100</span>
            <Badge variant={variant}>{score.grade}</Badge>
          </div>
          <p className="text-xs text-foreground/55">{gradeStatusText(score.grade)}</p>
        </CardContent>
      </Card>

      <StatTile
        icon={AlertTriangle}
        label="Critical Issues"
        tint={criticalCount > 0 ? "danger" : "success"}
        value={criticalCount}
        info="High-severity problems most likely to hurt your search rankings -- fix these first."
      />
      <StatTile
        icon={ListTodo}
        label="Total Issues"
        tint={totalIssues > 0 ? "warning" : "success"}
        value={totalIssues}
        info="Every issue found across all audited categories, critical and non-critical."
      />
      <StatTile
        icon={CheckCircle2}
        label="Passed Checks"
        tint="success"
        value={totalPassed}
        info="Checks that found no problems."
      />
    </div>
  );
}
