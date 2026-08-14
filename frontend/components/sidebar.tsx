"use client";

import { useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ListChecks, Search, SquarePen } from "lucide-react";

import { useDashboardNav } from "@/lib/dashboard-nav-context";
import { SECTION_ICONS } from "@/lib/dashboard-utils";
import { useScrollSpy } from "@/lib/use-scroll-spy";
import { cn } from "@/lib/utils";

const TOP_LEVEL_ITEMS = [
  { href: "/start", label: "New Audit", icon: SquarePen },
  { href: "/audits", label: "My Audits", icon: ListChecks },
  { href: "/keywords", label: "Keyword Research", icon: Search },
];

function TopLevelNav({ orientation }: { orientation: "vertical" | "horizontal" }) {
  const pathname = usePathname();
  const vertical = orientation === "vertical";

  return (
    <div className={cn(vertical && "rounded-2xl border border-white/5 bg-gradient-to-b from-white/[0.04] to-white/[0.01] p-1.5")}>
      {vertical && (
        <p className="mb-1.5 px-2 pt-0.5 text-[11px] font-semibold uppercase tracking-widest text-foreground/35">Menu</p>
      )}
      <nav className={cn("flex gap-1.5", vertical ? "flex-col" : "flex-row overflow-x-auto")}>
        {TOP_LEVEL_ITEMS.map(({ href, label, icon: Icon }) => {
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "group relative flex shrink-0 items-center gap-2.5 overflow-hidden rounded-xl px-2.5 py-2 text-sm font-medium transition-all duration-200",
                active
                  ? "bg-gradient-to-r from-primary/25 via-primary/10 to-transparent text-foreground shadow-[inset_0_0_0_1px_hsl(var(--primary)/0.35)]"
                  : "text-foreground/60 hover:translate-x-0.5 hover:bg-white/[0.07] hover:text-foreground",
              )}
            >
              {active && <span className="absolute inset-y-1 left-0 w-[3px] rounded-full bg-primary shadow-[0_0_10px_hsl(var(--primary)/0.9)]" />}
              <span
                className={cn(
                  "flex h-7 w-7 shrink-0 items-center justify-center rounded-lg transition-all duration-200",
                  active
                    ? "bg-primary text-primary-foreground shadow-[0_0_14px_hsl(var(--primary)/0.55)]"
                    : "bg-white/[0.06] text-foreground/60 group-hover:scale-105 group-hover:text-foreground",
                )}
              >
                <Icon className="h-3.5 w-3.5" />
              </span>
              {label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}

function OnThisPageNav({ orientation }: { orientation: "vertical" | "horizontal" }) {
  const { sections } = useDashboardNav();
  const ids = sections.map((s) => s.id);
  const activeId = useScrollSpy(ids);

  // Keeps the active link visible within the sidebar's own scroll
  // container once it's tall enough to scroll internally -- a no-op
  // when everything already fits, since scrollIntoView only moves
  // anything if the target isn't already in view.
  useEffect(() => {
    if (!activeId) return;
    document.getElementById(`sidebar-link-${activeId}`)?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [activeId]);

  if (sections.length === 0) return null;

  const activeIndex = sections.findIndex((s) => s.id === activeId);

  // Mobile/tablet: a horizontally scrollable pill row -- same jump-to-
  // section links as the desktop rail, just without the vertical
  // connecting line/"visited" styling that only makes sense stacked.
  if (orientation === "horizontal") {
    return (
      <nav className="flex gap-1.5 overflow-x-auto">
        {sections.map(({ id, label }) => {
          const key = id.replace(/^section-/, "");
          const Icon = SECTION_ICONS[key];
          const isActive = activeId === id;
          return (
            <a
              key={id}
              href={`#${id}`}
              className={cn(
                "flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-1.5 text-xs font-medium transition-all duration-200",
                isActive
                  ? "border-primary/50 bg-primary/15 text-foreground"
                  : "border-white/10 bg-white/[0.03] text-foreground/60",
              )}
            >
              {Icon && <Icon className={cn("h-3 w-3", isActive ? "text-primary" : "text-foreground/40")} />}
              {label}
            </a>
          );
        })}
      </nav>
    );
  }

  return (
    <div className="animate-wizard-rise mt-4 rounded-2xl border border-white/5 bg-gradient-to-b from-white/[0.04] to-white/[0.01] p-1.5">
      <p className="mb-1.5 px-2 pt-0.5 text-[11px] font-semibold uppercase tracking-widest text-foreground/35">On This Page</p>
      <nav className="relative flex flex-col">
        <span className="absolute bottom-3 left-[19px] top-3 w-px bg-gradient-to-b from-primary/40 via-border to-transparent" />
        {sections.map(({ id, label }, i) => {
          const key = id.replace(/^section-/, "");
          const Icon = SECTION_ICONS[key];
          const isActive = activeId === id;
          const isVisited = activeIndex >= 0 && i < activeIndex;

          return (
            <a
              key={id}
              id={`sidebar-link-${id}`}
              href={`#${id}`}
              title={label}
              className={cn(
                "group relative z-10 flex min-w-0 items-center gap-2.5 rounded-lg px-1.5 py-1.5 text-sm transition-all duration-200",
                isActive ? "text-foreground" : "text-foreground/55 hover:translate-x-0.5 hover:text-foreground",
              )}
            >
              <span
                className={cn(
                  "flex h-[26px] w-[26px] shrink-0 items-center justify-center rounded-full border transition-all duration-200",
                  isActive && "border-primary bg-primary/15 shadow-[0_0_0_4px_hsl(var(--primary)/0.12),0_0_10px_hsl(var(--primary)/0.4)]",
                  isVisited && !isActive && "border-primary/50 bg-primary/10",
                  !isActive && !isVisited && "border-border bg-card group-hover:border-foreground/30",
                )}
              >
                {Icon && (
                  <Icon className={cn("h-3 w-3", isActive ? "text-primary" : isVisited ? "text-primary/70" : "text-foreground/40")} />
                )}
              </span>
              <span className={cn("min-w-0 flex-1 truncate", isActive && "font-semibold")}>{label}</span>
            </a>
          );
        })}
      </nav>
    </div>
  );
}

export function Sidebar() {
  return (
    <>
      <aside className="sidebar-scroll sticky top-[80px] hidden max-h-[calc(100vh-6rem)] w-56 shrink-0 flex-col self-start overflow-y-auto overflow-x-hidden rounded-2xl border border-white/5 bg-white/[0.015] p-3 shadow-[0_8px_30px_rgba(0,0,0,0.25)] lg:flex">
        <div
          aria-hidden
          className="pointer-events-none absolute -top-16 left-1/2 h-32 w-56 -translate-x-1/2 rounded-full bg-primary/20 blur-3xl"
        />
        <div className="relative flex flex-col">
          <TopLevelNav orientation="vertical" />
          <OnThisPageNav orientation="vertical" />
        </div>
      </aside>
      <div className="-mx-4 mb-4 flex flex-col gap-2.5 border-b border-white/10 px-4 pb-3 lg:hidden">
        <TopLevelNav orientation="horizontal" />
        <OnThisPageNav orientation="horizontal" />
      </div>
    </>
  );
}
