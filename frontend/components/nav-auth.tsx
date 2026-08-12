"use client";

import Link from "next/link";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/auth-context";

export function NavAuth() {
  const { user, loading, signOut } = useAuth();

  if (loading) {
    return null;
  }

  if (!user) {
    return (
      <Link href="/login">
        <Button variant="outline" size="sm">Sign in</Button>
      </Link>
    );
  }

  return (
    <div className="flex items-center gap-3">
      <Link href="/audits" className="text-sm text-foreground/70 hover:text-foreground">
        My Audits
      </Link>
      <span className="hidden text-sm text-foreground/50 sm:inline">{user.email}</span>
      <Button variant="outline" size="sm" onClick={() => signOut()}>Sign out</Button>
    </div>
  );
}
