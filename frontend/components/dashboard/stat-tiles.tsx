import { AlertTriangle, CheckCircle2, Gauge, ListTodo } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import type { SeoScore } from "@/lib/api";

function gradeVariant(grade: string): "success" | "warning" | "danger" {
  if (grade === "A+" || grade === "A") return "success";
  if (grade === "B" || grade === "C") return "warning";
  return "danger";
}

function StatTile({
  icon: Icon, label, value, tint, suffix,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: React.ReactNode;
  tint: "success" | "warning" | "danger" | "neutral";
  suffix?: React.ReactNode;
}) {
  const tintClass = {
    success: "text-emerald-400",
    warning: "text-amber-400",
    danger: "text-red-400",
    neutral: "text-foreground",
  }[tint];

  return (
    <Card>
      <CardContent className="flex flex-col gap-3 p-5">
        <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-foreground/50">
          <Icon className="h-4 w-4" />
          {label}
        </div>
        <div className={`flex items-baseline gap-2 text-3xl font-bold ${tintClass}`}>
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
  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <StatTile
        icon={Gauge}
        label="Overall Score"
        tint="neutral"
        value={Math.round(score.overall_score)}
        suffix={<Badge variant={gradeVariant(score.grade)}>{score.grade}</Badge>}
      />
      <StatTile
        icon={AlertTriangle}
        label="Critical Issues"
        tint={criticalCount > 0 ? "danger" : "success"}
        value={criticalCount}
      />
      <StatTile icon={ListTodo} label="Total Issues" tint={totalIssues > 0 ? "warning" : "success"} value={totalIssues} />
      <StatTile icon={CheckCircle2} label="Passed Checks" tint="success" value={totalPassed} />
    </div>
  );
}
