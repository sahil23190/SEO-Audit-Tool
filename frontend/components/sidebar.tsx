"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ListChecks, SquarePen } from "lucide-react";

import { useDashboardNav } from "@/lib/dashboard-nav-context";
import { useScrollSpy } from "@/lib/use-scroll-spy";
import { cn } from "@/lib/utils";

const TOP_LEVEL_ITEMS = [
  { href: "/", label: "New Audit", icon: SquarePen },
  { href: "/audits", label: "My Audits", icon: ListChecks },
];

function TopLevelNav({ orientation }: { orientation: "vertical" | "horizontal" }) {
  const pathname = usePathname();

  return (
    <nav className={cn("flex gap-1", orientation === "vertical" ? "flex-col" : "flex-row")}>
      {TOP_LEVEL_ITEMS.map(({ href, label, icon: Icon }) => {
        const active = pathname === href;
        return (
          <Link
            key={href}
            href={href}
            className={cn(
              "flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
              active ? "bg-primary/15 text-primary" : "text-foreground/70 hover:bg-white/5 hover:text-foreground",
            )}
          >
            <Icon className="h-4 w-4 shrink-0" />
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

  return (
    <div className="mt-6">
      <p className="mb-2 px-3 text-xs font-semibold uppercase tracking-wide text-foreground/40">On This Page</p>
      <nav className="flex flex-col gap-0.5">
        {sections.map(({ id, label }) => (
          <a
            key={id}
            href={`#${id}`}
            className={cn(
              "rounded-lg px-3 py-1.5 text-sm transition-colors",
              activeId === id ? "bg-primary/15 text-primary" : "text-foreground/60 hover:bg-white/5 hover:text-foreground",
            )}
          >
            {label}
          </a>
        ))}
      </nav>
    </div>
  );
}

export function Sidebar() {
  return (
    <>
      <aside className="sticky top-[72px] hidden h-fit w-60 shrink-0 flex-col self-start lg:flex">
        <TopLevelNav orientation="vertical" />
        <OnThisPageNav />
      </aside>
      <div className="-mx-4 mb-4 overflow-x-auto border-b border-white/10 px-4 pb-3 lg:hidden">
        <TopLevelNav orientation="horizontal" />
      </div>
    </>
  );
}
