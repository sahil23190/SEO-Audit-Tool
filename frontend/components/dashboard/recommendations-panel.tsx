import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { AiRecommendations, FixItem } from "@/lib/api";

const TIERS: { key: "high_priority" | "medium_priority" | "low_priority"; label: string; variant: "danger" | "warning" | "success" }[] = [
  { key: "high_priority", label: "High Priority", variant: "danger" },
  { key: "medium_priority", label: "Medium Priority", variant: "warning" },
  { key: "low_priority", label: "Low Priority", variant: "success" },
];

export function RecommendationsPanel({ ai }: { ai: AiRecommendations | null }) {
  if (!ai || ai.skipped) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>AI Recommendations</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-foreground/60">
            {ai?.reason?.includes("not configured") ? (
              <>
                AI recommendations unavailable ({ai.reason}). Configure <code>OPENAI_API_KEY</code> on the
                backend to enable this.
              </>
            ) : (
              <>AI recommendations unavailable{ai?.reason ? ` (${ai.reason})` : ""}. This section is skipped rather than
                failing the whole audit -- try running the audit again.</>
            )}
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>AI Recommendations</CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {ai.summary && <p className="text-sm text-foreground/80">{ai.summary}</p>}
        {TIERS.map(({ key, label, variant }) => {
          const items: FixItem[] = ai[key];
          if (!items.length) return null;
          return (
            <div key={key}>
              <Badge variant={variant} className="mb-2">{label}</Badge>
              <ul className="space-y-2">
                {items.map((item, i) => (
                  <li key={i} className="rounded-md border border-border p-3 text-sm">
                    <p className="font-medium">{item.issue}</p>
                    <p className="text-foreground/60">{item.explanation}</p>
                    <p className="mt-1"><span className="font-medium">Fix:</span> {item.fix}</p>
                    <p className="text-xs text-foreground/50">Estimated impact: {item.estimated_impact}</p>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
