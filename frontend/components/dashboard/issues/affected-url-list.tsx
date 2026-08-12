"use client";

import { useState } from "react";
import { Check, Copy, ExternalLink } from "lucide-react";

const INITIAL_ROWS = 12;

/** Keeps the domain and the last path segment visible, ellipsis-ing
 * whatever's in between -- more useful than a plain end-truncation for
 * URLs that only differ deep in the path. */
function truncateMiddle(url: string, maxLen = 64): string {
  if (url.length <= maxLen) return url;
  try {
    const parsed = new URL(url);
    const last = parsed.pathname.split("/").filter(Boolean).pop() ?? "";
    const head = `${parsed.hostname}`;
    const tail = last ? `/${last}${parsed.search}` : parsed.search;
    const budget = maxLen - head.length - tail.length - 1;
    if (budget > 3) return `${head}${tail}`;
    return `${head.slice(0, maxLen - 3)}...`;
  } catch {
    return `${url.slice(0, maxLen - 3)}...`;
  }
}

function UrlRow({ url }: { url: string }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    await navigator.clipboard.writeText(url);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="flex items-center gap-2 rounded-md px-2 py-1.5 text-xs hover:bg-white/[0.04]" title={url}>
      <span className="min-w-0 flex-1 truncate text-foreground/70">{truncateMiddle(url)}</span>
      <button
        type="button"
        onClick={handleCopy}
        className="shrink-0 text-foreground/40 hover:text-foreground"
        aria-label="Copy URL"
      >
        {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
      </button>
      <a
        href={url}
        target="_blank"
        rel="noreferrer"
        className="shrink-0 text-foreground/40 hover:text-primary"
        aria-label="Open URL in new tab"
      >
        <ExternalLink className="h-3.5 w-3.5" />
      </a>
    </div>
  );
}

export function AffectedUrlList({ urls }: { urls: string[] }) {
  const [expanded, setExpanded] = useState(false);
  const shown = expanded ? urls : urls.slice(0, INITIAL_ROWS);

  return (
    <div className="mt-2 rounded-lg border border-border bg-white/[0.02] p-1">
      {shown.map((url) => <UrlRow key={url} url={url} />)}
      {urls.length > INITIAL_ROWS && (
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="mt-0.5 w-full rounded-md px-2 py-1.5 text-left text-xs font-medium text-primary hover:bg-white/[0.04]"
        >
          {expanded ? "Show fewer" : `Show all ${urls.length}`}
        </button>
      )}
    </div>
  );
}
