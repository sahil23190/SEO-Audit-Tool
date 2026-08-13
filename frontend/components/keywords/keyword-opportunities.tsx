import {
  ArrowDownRight, ArrowUpRight, MousePointerClick, Target, Zap, type LucideIcon,
} from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { KeywordOpportunities as KeywordOpportunitiesData, OpportunityItem } from "@/lib/api-gsc";

function OpportunityCard({
  title, icon: Icon, items, emptyText, showChange,
}: {
  title: string;
  icon: LucideIcon;
  items: OpportunityItem[];
  emptyText: string;
  showChange?: boolean;
}) {
  return (
    <Card>
      <CardHeader className="flex-row items-center gap-2 space-y-0">
        <Icon className="h-4 w-4 text-primary" />
        <CardTitle className="text-sm">{title}</CardTitle>
      </CardHeader>
      <CardContent className="pt-0">
        {items.length === 0 ? (
          <p className="py-2 text-xs text-foreground/50">{emptyText}</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {items.slice(0, 6).map((item) => (
              <li key={item.query} className="flex items-center justify-between gap-2 text-xs">
                <span className="truncate">{item.query}</span>
                <span className="shrink-0 text-foreground/50">
                  {showChange && item.position_change != null
                    ? `${item.position_change > 0 ? "+" : ""}${item.position_change.toFixed(1)} pos`
                    : `#${item.position.toFixed(1)}`}
                </span>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

export function KeywordOpportunities({ data }: { data: KeywordOpportunitiesData }) {
  return (
    <div>
      <h2 className="mb-3 text-base font-bold">Keyword Opportunities</h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <OpportunityCard
          title="Quick Wins"
          icon={Zap}
          items={data.quick_wins}
          emptyText="No keywords ranking 4–10 in this range."
        />
        <OpportunityCard
          title="Striking Distance"
          icon={Target}
          items={data.striking_distance}
          emptyText="No keywords ranking 11–20 in this range."
        />
        <OpportunityCard
          title="Improve CTR"
          icon={MousePointerClick}
          items={data.high_impression_low_ctr}
          emptyText="No high-impression, low-CTR keywords found."
        />
        <OpportunityCard
          title="Ranking Improvements"
          icon={ArrowUpRight}
          items={data.improving}
          emptyText="No keywords improved significantly this range."
          showChange
        />
        <OpportunityCard
          title="Declining Rankings"
          icon={ArrowDownRight}
          items={data.declining}
          emptyText="No keywords declined significantly this range."
          showChange
        />
      </div>
    </div>
  );
}
