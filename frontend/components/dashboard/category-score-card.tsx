import { ProgressRing } from "@/components/ui/progress-ring";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { SeoScore } from "@/lib/api";
import { SECTION_LABELS, WEIGHTED_SECTIONS, scoreVariant } from "@/lib/dashboard-utils";

const RING_COLOR: Record<"success" | "warning" | "danger", string> = {
  success: "hsl(160 84% 45%)",
  warning: "hsl(38 92% 55%)",
  danger: "hsl(0 84% 60%)",
};

export function CategoryScoreCard({ score }: { score: SeoScore }) {
  // A category not in this audit's requested scope (see the "Choose scope"
  // picker) comes back null -- filtered out here rather than shown as 0.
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

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">Score by Category</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-wrap justify-center gap-x-6 gap-y-4 pt-0">
        {ranSections.map((key) => {
          const value = chartScoreMap[key]!;
          const variant = scoreVariant(value);
          return (
            <div key={key} className="flex w-[100px] flex-col items-center gap-2">
              <ProgressRing percent={value} size={88} strokeWidth={7} glow={false} color={RING_COLOR[variant]}>
                <span className="text-lg font-bold" style={{ color: RING_COLOR[variant] }}>
                  {Math.round(value)}
                </span>
              </ProgressRing>
              <span
                className="line-clamp-2 min-h-[2rem] text-center text-xs leading-tight text-foreground/60"
                title={SECTION_LABELS[key]}
              >
                {SECTION_LABELS[key]}
              </span>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
