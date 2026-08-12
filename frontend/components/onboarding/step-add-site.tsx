"use client";

import { useState } from "react";
import { Globe } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function StepAddSite({
  initialUrl, onNext, onBack, stepLabel,
}: {
  initialUrl: string;
  onNext: (url: string) => void;
  onBack?: () => void;
  stepLabel: string;
}) {
  const [url, setUrl] = useState(initialUrl);

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!url.trim()) return;
    onNext(url.trim());
  }

  const previewHost = url.replace(/^https?:\/\//, "").split("/")[0];

  return (
    <div className="animate-wizard-rise w-full max-w-md">
      <Card>
        <CardContent className="pt-6">
          <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-primary">{stepLabel}</p>
          <h1 className="mb-2 text-xl font-bold">What&apos;s your website?</h1>
          <p className="mb-6 text-sm text-foreground/60">
            We&apos;ll crawl it and get everything ready for your audit.
          </p>

          <form onSubmit={handleSubmit} className="flex flex-col gap-3">
            <Input
              type="url"
              required
              autoFocus
              placeholder="https://yourwebsite.com"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
            />
            {previewHost.length > 2 && (
              <div className="flex items-center gap-2.5 rounded-lg border border-border bg-white/[0.03] px-3 py-2.5 text-xs text-foreground/60">
                <Globe className="h-4 w-4 shrink-0 text-primary" />
                <span><b className="text-foreground/80">{previewHost}</b> — looks good, we&apos;ll take it from here.</span>
              </div>
            )}
            <Button type="submit" className="mt-2 w-full">Continue →</Button>
          </form>

          {onBack && (
            <button
              type="button"
              onClick={onBack}
              className="mt-4 w-full text-center text-sm text-foreground/50 hover:text-foreground/80"
            >
              ← Back
            </button>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
