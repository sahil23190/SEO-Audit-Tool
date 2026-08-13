import { Card, CardContent } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import type { DateRange, KeywordPerformance } from "@/lib/api-gsc";

const RANGE_OPTIONS: { value: DateRange; label: string }[] = [
  { value: "7d", label: "Last 7 days" },
  { value: "28d", label: "Last 28 days" },
  { value: "3m", label: "Last 3 months" },
  { value: "6m", label: "Last 6 months" },
];

function Stat({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1 rounded-xl border border-border bg-white/[0.02] px-4 py-3">
      <span className="text-[11px] font-medium uppercase tracking-wide text-foreground/50">{label}</span>
      <span className="text-xl font-bold">{value}</span>
    </div>
  );
}

export function SearchPerformance({
  data, range, onRangeChange,
}: {
  data: KeywordPerformance;
  range: DateRange;
  onRangeChange: (range: DateRange) => void;
}) {
  return (
    <Card>
      <CardContent className="pt-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold">Search Performance</h2>
            <p className="text-xs text-foreground/50">Data current through {data.data_current_through}</p>
          </div>
          <Select
            value={range}
            onChange={(e) => onRangeChange(e.target.value as DateRange)}
            className="w-auto"
          >
            {RANGE_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
          </Select>
        </div>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat label="Total Clicks" value={data.total_clicks.toLocaleString()} />
          <Stat label="Total Impressions" value={data.total_impressions.toLocaleString()} />
          <Stat label="Avg. CTR" value={`${(data.avg_ctr * 100).toFixed(1)}%`} />
          <Stat label="Avg. Position" value={data.avg_position ?? "—"} />
        </div>
      </CardContent>
    </Card>
  );
}
