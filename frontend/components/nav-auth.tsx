"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ChevronDown, ListChecks, LogOut } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/auth-context";
import { cn } from "@/lib/utils";

function initialOf(email: string): string {
  return email.trim().charAt(0).toUpperCase() || "?";
}

/** Account dropdown -- replaces what used to be three always-visible items
 * (My Audits link, raw email text, Sign out button) crowding the header
 * with a single compact avatar button that reveals them on click. */
function UserMenu({ email }: { email: string }) {
  const { signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    function handlePointerDown(e: MouseEvent) {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) setOpen(false);
    }
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  return (
    <div ref={rootRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-haspopup="menu"
        aria-expanded={open}
        className={cn(
          "group flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.03] py-1 pl-1 pr-2.5 transition-all hover:border-white/25 hover:bg-white/[0.07]",
          open && "border-primary/40 bg-white/[0.07]",
        )}
      >
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-primary to-sky-300 text-xs font-bold text-primary-foreground">
          {initialOf(email)}
        </span>
        <span className="hidden max-w-[140px] truncate text-sm text-foreground/70 sm:inline">{email}</span>
        <ChevronDown className={cn("h-3.5 w-3.5 text-foreground/40 transition-transform", open && "rotate-180")} />
      </button>

      {open && (
        <div
          role="menu"
          className="animate-wizard-rise absolute right-0 top-[calc(100%+8px)] z-50 w-60 overflow-hidden rounded-2xl border border-white/10 bg-[#0f172a] p-1.5 shadow-[0_16px_40px_rgba(0,0,0,0.5)]"
        >
          <div className="border-b border-white/5 px-3 py-2.5">
            <p className="truncate text-sm font-medium text-foreground">{email}</p>
          </div>
          <div className="flex flex-col gap-0.5 py-1.5">
            <Link
              href="/audits"
              role="menuitem"
              onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm text-foreground/70 transition-colors hover:bg-white/[0.06] hover:text-foreground"
            >
              <ListChecks className="h-4 w-4" /> My Audits
            </Link>
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setOpen(false);
                signOut();
              }}
              className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-left text-sm text-red-400 transition-colors hover:bg-red-500/10"
            >
              <LogOut className="h-4 w-4" /> Sign out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export function NavAuth() {
  const { user, loading } = useAuth();

  if (loading) {
    return null;
  }

  if (!user) {
    return (
      <Link href="/login?mode=sign-up">
        <Button variant="outline" size="sm">Sign up</Button>
      </Link>
    );
  }

  return <UserMenu email={user.email ?? ""} />;
}
