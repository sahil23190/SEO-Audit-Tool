import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { AiRecommendations, RoadmapItem } from "@/lib/api";

const PLANS: { key: "roadmap_30_day" | "roadmap_60_day" | "roadmap_90_day"; label: string }[] = [
  { key: "roadmap_30_day", label: "30-Day Plan" },
  { key: "roadmap_60_day", label: "60-Day Plan" },
  { key: "roadmap_90_day", label: "90-Day Plan" },
];

export function RoadmapPanel({ ai }: { ai: AiRecommendations | null }) {
  const hasAny = !!ai && !ai.skipped && PLANS.some(({ key }) => ai[key].length > 0);

  return (
    <Card>
      <CardHeader>
        <CardTitle>30 / 60 / 90 Day Roadmap</CardTitle>
      </CardHeader>
      <CardContent>
        {!hasAny && (
          <p className="text-sm text-foreground/60">
            No AI-generated roadmap available{ai?.reason ? ` (${ai.reason})` : ""}.
          </p>
        )}
        {hasAny && ai && (
          <div className="grid gap-4 md:grid-cols-3">
            {PLANS.map(({ key, label }) => {
              const items: RoadmapItem[] = ai[key];
              return (
                <div key={key}>
                  <h4 className="mb-2 text-sm font-semibold">{label}</h4>
                  <ul className="space-y-2">
                    {items.map((item, i) => (
                      <li key={i} className="rounded-md border border-border p-2 text-xs">
                        <p className="font-medium">{item.task}</p>
                        <p className="text-foreground/60">{item.expected_result}</p>
                        <p className="mt-1 text-foreground/50">
                          Impact: {item.impact} · Difficulty: {item.difficulty}
                        </p>
                      </li>
                    ))}
                    {items.length === 0 && <li className="text-foreground/40">Nothing scheduled.</li>}
                  </ul>
                </div>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
