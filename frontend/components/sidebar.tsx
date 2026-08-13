"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ListChecks, Search, SquarePen } from "lucide-react";

import { useDashboardNav } from "@/lib/dashboard-nav-context";
import { SECTION_ICONS } from "@/lib/dashboard-utils";
import { useScrollSpy } from "@/lib/use-scroll-spy";
import { cn } from "@/lib/utils";

const TOP_LEVEL_ITEMS = [
  { href: "/", label: "New Audit", icon: SquarePen },
  { href: "/audits", label: "My Audits", icon: ListChecks },
  { href: "/keywords", label: "Keyword Research", icon: Search },
];

function TopLevelNav({ orientation }: { orientation: "vertical" | "horizontal" }) {
  const pathname = usePathname();

  return (
    <nav className={cn("flex gap-1.5", orientation === "vertical" ? "flex-col" : "flex-row")}>
      {TOP_LEVEL_ITEMS.map(({ href, label, icon: Icon }) => {
        const active = pathname === href;
        return (
          <Link
            key={href}
            href={href}
            className={cn(
              "group relative flex shrink-0 items-center gap-2.5 overflow-hidden rounded-xl px-2.5 py-2 text-sm font-medium transition-all",
              active
                ? "bg-gradient-to-r from-primary/20 via-primary/10 to-transparent text-foreground shadow-[inset_0_0_0_1px_hsl(var(--primary)/0.3)]"
                : "text-foreground/60 hover:bg-white/[0.06] hover:text-foreground",
            )}
          >
            {active && <span className="absolute inset-y-1 left-0 w-[3px] rounded-full bg-primary shadow-[0_0_8px_hsl(var(--primary)/0.8)]" />}
            <span
              className={cn(
                "flex h-7 w-7 shrink-0 items-center justify-center rounded-lg transition-colors",
                active ? "bg-primary text-primary-foreground" : "bg-white/[0.06] text-foreground/60 group-hover:text-foreground",
              )}
            >
              <Icon className="h-3.5 w-3.5" />
            </span>
            {label}
          </Link>
        );
      })}
    </nav>
  );
}

function OnThisPageNav() {
  const { sections } = useDashboardNav();
  const ids = sections.map((s) => s.id);
  const activeId = useScrollSpy(ids);

  if (sections.length === 0) return null;

  const activeIndex = sections.findIndex((s) => s.id === activeId);

  return (
    <div className="animate-wizard-rise mt-7">
      <p className="mb-3 px-2.5 text-[11px] font-semibold uppercase tracking-widest text-foreground/35">On This Page</p>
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
              href={`#${id}`}
              className={cn(
                "group relative z-10 flex items-center gap-2.5 rounded-lg px-1.5 py-1.5 text-sm transition-colors",
                isActive ? "text-foreground" : "text-foreground/55 hover:text-foreground",
              )}
            >
              <span
                className={cn(
                  "flex h-[26px] w-[26px] shrink-0 items-center justify-center rounded-full border transition-all",
                  isActive && "border-primary bg-primary/15 shadow-[0_0_0_4px_hsl(var(--primary)/0.12)]",
                  isVisited && !isActive && "border-primary/50 bg-primary/10",
                  !isActive && !isVisited && "border-border bg-card group-hover:border-foreground/30",
                )}
              >
                {Icon && (
                  <Icon className={cn("h-3 w-3", isActive ? "text-primary" : isVisited ? "text-primary/70" : "text-foreground/40")} />
                )}
              </span>
              <span className={cn("truncate", isActive && "font-semibold")}>{label}</span>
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
      <aside className="sticky top-[72px] hidden h-fit w-64 shrink-0 flex-col self-start rounded-2xl border border-white/5 bg-white/[0.015] p-3 lg:flex">
        <TopLevelNav orientation="vertical" />
        <OnThisPageNav />
      </aside>
      <div className="-mx-4 mb-4 overflow-x-auto border-b border-white/10 px-4 pb-3 lg:hidden">
        <TopLevelNav orientation="horizontal" />
      </div>
    </>
  );
}
