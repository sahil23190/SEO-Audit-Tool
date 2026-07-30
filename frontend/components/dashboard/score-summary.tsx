import { ScoreChart } from "@/components/dashboard/score-chart";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import type { SeoScore } from "@/lib/api";
import { SECTION_LABELS, WEIGHTED_SECTIONS } from "@/lib/dashboard-utils";

function gradeVariant(grade: string): "success" | "warning" | "danger" {
  if (grade === "A+" || grade === "A") return "success";
  if (grade === "B" || grade === "C") return "warning";
  return "danger";
}

export function ScoreSummary({
  score,
  totalIssues,
  totalPassed,
  criticalCount,
}: {
  score: SeoScore;
  totalIssues: number;
  totalPassed: number;
  criticalCount: number;
}) {
  const chartScoreMap: Record<string, number> = {
    technical: score.technical_score,
    onpage: score.onpage_score,
    performance: score.performance_score,
    content: score.content_score,
    geo_aeo: score.geo_aeo_score,
    security: score.security_score,
    schema: score.schema_score,
  };
  const labels = WEIGHTED_SECTIONS.map((key) => SECTION_LABELS[key]);
  const values = WEIGHTED_SECTIONS.map((key) => chartScoreMap[key]);

  return (
    <Card>
      <CardContent className="grid gap-6 pt-6 md:grid-cols-[220px_1fr]">
        <div className="flex flex-col items-center justify-center gap-2 text-center">
          <Badge variant={gradeVariant(score.grade)} className="px-4 py-1 text-2xl">
            {score.grade}
          </Badge>
          <p className="text-3xl font-bold">
            {Math.round(score.overall_score)}
            <span className="text-base font-normal text-foreground/50">/100</span>
          </p>
          <div className="mt-2 flex gap-4 text-sm">
            <div>
              <p className="font-semibold">{totalIssues}</p>
              <p className="text-foreground/50">Issues</p>
            </div>
            <div>
              <p className="font-semibold">{totalPassed}</p>
              <p className="text-foreground/50">Passed</p>
            </div>
            <div>
              <p className="font-semibold text-red-400">{criticalCount}</p>
              <p className="text-foreground/50">Critical</p>
            </div>
          </div>
        </div>
        <ScoreChart labels={labels} scores={values} />
      </CardContent>
    </Card>
  );
}
