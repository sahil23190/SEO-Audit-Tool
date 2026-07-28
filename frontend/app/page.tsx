"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { startAudit } from "@/lib/api";

export default function HomePage() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const audit = await startAudit(url);
      router.push(`/dashboard?audit=${audit.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-[calc(100vh-56px)] flex-col items-center justify-center gap-8 px-4">
      <div className="text-center">
        <span className="mb-4 inline-flex items-center rounded-full border border-white/15 bg-white/5 px-4 py-1 text-xs font-medium text-primary">
          AI-Powered SEO Audit
        </span>
        <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
          Find What&apos;s Holding Your Site Back <span className="text-primary">in Search</span>
        </h1>
        <p className="mx-auto mt-3 max-w-lg text-foreground/60">
          Enter a website URL to generate a full technical, content, and AI-powered SEO audit report in about a minute.
        </p>
      </div>

      <Card className="w-full max-w-lg">
        <CardHeader>
          <CardTitle>Start a new audit</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3">
            <Input
              type="url"
              required
              placeholder="https://example.com"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
            />
            <Button type="submit" disabled={loading} className="w-full">
              {loading ? "Starting audit..." : "Run SEO Audit"}
            </Button>
            {error && <p className="text-sm text-red-400">{error}</p>}
          </form>
        </CardContent>
      </Card>
    </main>
  );
}
