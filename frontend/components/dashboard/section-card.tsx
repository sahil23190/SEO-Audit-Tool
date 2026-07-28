import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { SectionResult } from "@/lib/api";

function scoreVariant(score: number): "success" | "warning" | "danger" {
  if (score >= 85) return "success";
  if (score >= 60) return "warning";
  return "danger";
}

export function SectionCard({ label, data }: { label: string; data: SectionResult }) {
  const issues = data.issues ?? [];
  const passed = data.passed ?? [];

  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle className="text-base">{label}</CardTitle>
        <Badge variant={scoreVariant(data.score)}>{Math.round(data.score)}/100</Badge>
      </CardHeader>
      <CardContent>
        {issues.length > 0 && (
          <div className="mb-3">
            <p className="mb-1 text-xs font-medium uppercase text-foreground/50">Issues</p>
            <ul className="list-inside list-disc space-y-0.5 text-sm">
              {issues.slice(0, 5).map((issue, i) => (
                <li key={i} className="text-red-400">{issue}</li>
              ))}
            </ul>
            {issues.length > 5 && (
              <p className="mt-1 text-xs text-foreground/50">+{issues.length - 5} more</p>
            )}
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
