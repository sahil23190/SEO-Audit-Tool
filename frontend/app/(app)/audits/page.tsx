"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Globe } from "lucide-react";

import { Badge, type BadgeProps } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useAuth } from "@/lib/auth-context";
import { type AuditListItem, type AuditStatus, listMyAudits } from "@/lib/api";

const STATUS_VARIANT: Record<AuditStatus, BadgeProps["variant"]> = {
  completed: "success",
  failed: "danger",
  pending: "warning",
  crawling: "warning",
  analyzing: "warning",
  generating_report: "warning",
};

export default function AuditsPage() {
  const router = useRouter();
  const { user, loading } = useAuth();

  const [audits, setAudits] = useState<AuditListItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  useEffect(() => {
    if (!user) return;
    listMyAudits()
      .then(setAudits)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load audits"));
  }, [user]);

  if (loading || !user) {
    return null;
  }

  return (
    <div className="flex w-full max-w-3xl flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">My Audits</h1>
        <Link href="/start">
          <Button size="sm">New audit</Button>
        </Link>
      </div>

      {error && <p className="text-sm text-red-400">{error}</p>}

      {audits === null && !error && <p className="text-foreground/60">Loading...</p>}

      {audits && audits.length === 0 && (
        <Card>
          <CardContent className="flex flex-col items-center gap-3 py-10 text-center">
            <p className="text-foreground/60">No audits yet.</p>
            <Link href="/start">
              <Button>Run your first audit</Button>
            </Link>
          </CardContent>
        </Card>
      )}

      {audits && audits.length > 0 && (
        <div className="flex flex-col gap-3">
          {audits.map((audit) => (
            <Link key={audit.id} href={`/dashboard?audit=${audit.id}`}>
              <Card className="transition-colors hover:bg-white/5">
                <CardContent className="flex items-center justify-between gap-4 py-4">
                  <div className="flex min-w-0 items-start gap-2.5">
                    <Globe className="mt-0.5 h-4 w-4 shrink-0 text-foreground/40" />
                    <div className="min-w-0">
                      <p className="truncate font-medium">{audit.url}</p>
                      <p className="text-xs text-foreground/50">
                        {new Date(audit.created_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-3">
                    {audit.score !== null && (
                      <span className="text-sm text-foreground/70">
                        {Math.round(audit.score)} · {audit.grade}
                      </span>
                    )}
                    <Badge variant={STATUS_VARIANT[audit.status]}>{audit.status.replace("_", " ")}</Badge>
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
