import { Check } from "lucide-react";

import { cn } from "@/lib/utils";

export function WizardRail({ labels, activeIndex }: { labels: string[]; activeIndex: number }) {
  return (
    <div className="flex w-full items-center justify-center gap-0 overflow-x-auto pb-2 pt-2">
      {labels.map((label, i) => (
        <div key={label} className="flex shrink-0 items-center">
          <div className="flex items-center gap-1.5 sm:gap-2.5">
            <div
              className={cn(
                "flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-[10px] font-bold transition-all sm:h-7 sm:w-7 sm:text-[11px]",
                i < activeIndex && "border-emerald-500 bg-emerald-500/15 text-emerald-400",
                i === activeIndex && "border-primary bg-primary text-primary-foreground shadow-[0_0_0_4px_hsl(var(--primary)/0.15),0_0_16px_hsl(var(--primary)/0.6)]",
                i > activeIndex && "border-border bg-card text-foreground/40",
              )}
            >
              {i < activeIndex ? <Check className="h-3.5 w-3.5" /> : i + 1}
            </div>
            <span
              className={cn(
                "hidden text-xs font-semibold transition-colors sm:inline",
                i === activeIndex ? "text-foreground" : "text-foreground/40",
              )}
            >
              {label}
            </span>
          </div>
          {i < labels.length - 1 && (
            <div
              className={cn(
                "mx-1.5 h-px w-5 shrink-0 transition-colors sm:mx-2.5 sm:w-10",
                i < activeIndex ? "bg-emerald-500" : "bg-border",
              )}
            />
          )}
        </div>
      ))}
    </div>
  );
}
