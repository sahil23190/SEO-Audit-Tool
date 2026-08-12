import { ScoreChart } from "@/components/dashboard/score-chart";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { SeoScore } from "@/lib/api";
import { SECTION_LABELS, WEIGHTED_SECTIONS } from "@/lib/dashboard-utils";

export function CategoryScoreCard({ score }: { score: SeoScore }) {
  // A category not in this audit's requested scope (see the "Choose scope"
  // picker) comes back null -- filtered out here rather than charted as 0.
  const chartScoreMap: Record<string, number | null> = {
    technical: score.technical_score,
    onpage: score.onpage_score,
    performance: score.performance_score,
    content: score.content_score,
    geo_aeo: score.geo_aeo_score,
    security: score.security_score,
    schema: score.schema_score,
  };
  const ranSections = WEIGHTED_SECTIONS.filter((key) => chartScoreMap[key] !== null);
  const labels = ranSections.map((key) => SECTION_LABELS[key]);
  const values = ranSections.map((key) => chartScoreMap[key]!);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Score by Category</CardTitle>
      </CardHeader>
      <CardContent className="pt-0">
        <ScoreChart labels={labels} scores={values} />
      </CardContent>
    </Card>
  );
}
