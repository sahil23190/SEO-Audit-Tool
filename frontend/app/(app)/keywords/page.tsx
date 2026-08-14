"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";

import { KeywordOpportunities } from "@/components/keywords/keyword-opportunities";
import { KeywordOverview } from "@/components/keywords/keyword-overview";
import { KeywordSearch } from "@/components/keywords/keyword-search";
import { KeywordTable } from "@/components/keywords/keyword-table";
import { RelatedKeywords } from "@/components/keywords/related-keywords";
import { SearchConsoleConnection } from "@/components/keywords/search-console-connection";
import { SearchPerformance } from "@/components/keywords/search-performance";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  GscNotConnectedError, disconnectGsc, getGscStatus, getKeywordOpportunities, getKeywordPerformance,
  getRelatedKeywords, searchKeyword,
  type DateRange, type GscStatus, type KeywordOpportunities as KeywordOpportunitiesData,
  type KeywordOverview as KeywordOverviewData, type KeywordPerformance, type RelatedKeyword,
} from "@/lib/api-gsc";
import { useAuth } from "@/lib/auth-context";

function KeywordResearchContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, loading: authLoading } = useAuth();

  const [status, setStatus] = useState<GscStatus | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [range, setRange] = useState<DateRange>("28d");

  const [performance, setPerformance] = useState<KeywordPerformance | null>(null);
  const [opportunities, setOpportunities] = useState<KeywordOpportunitiesData | null>(null);
  const [dashboardError, setDashboardError] = useState<string | null>(null);

  const [searchResult, setSearchResult] = useState<KeywordOverviewData | null>(null);
  const [related, setRelated] = useState<RelatedKeyword[] | null>(null);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);

  const gscParam = searchParams.get("gsc");

  const refreshStatus = useCallback(() => {
    getGscStatus().then(setStatus).catch((err) => setStatusError(err instanceof Error ? err.message : "Failed to load"));
  }, []);

  useEffect(() => {
    if (!authLoading && !user) router.replace("/login");
  }, [authLoading, user, router]);

  useEffect(() => {
    if (user) refreshStatus();
  }, [user, refreshStatus]);

  const ready = !!(status?.connected && status.selected_property);

  useEffect(() => {
    if (!ready) return;
    setDashboardError(null);
    Promise.all([getKeywordPerformance(range), getKeywordOpportunities(range)])
      .then(([perf, opp]) => {
        setPerformance(perf);
        setOpportunities(opp);
      })
      .catch((err) => {
        if (err instanceof GscNotConnectedError) {
          refreshStatus();
          return;
        }
        setDashboardError(err instanceof Error ? err.message : "Failed to load Search Console data");
      });
  }, [ready, range, refreshStatus]);

  async function handleSearch(keyword: string, country: string) {
    setSearching(true);
    setSearchError(null);
    // Previous results stay on screen (rather than being cleared upfront)
    // so the page doesn't jump to empty and back -- the search panel's
    // own disabled/"Searching..." state is the loading indicator, and the
    // results section dims slightly below while a new search is in flight.
    try {
      const [overview, relatedList] = await Promise.all([
        searchKeyword(keyword, country || undefined),
        getRelatedKeywords(keyword),
      ]);
      setSearchResult(overview);
      setRelated(relatedList);
    } catch (err) {
      setSearchError(err instanceof Error ? err.message : "Search failed. Please try again.");
    } finally {
      setSearching(false);
    }
  }

  async function handleDisconnect() {
    await disconnectGsc();
    setPerformance(null);
    setOpportunities(null);
    refreshStatus();
  }

  if (authLoading || !user) return null;

  return (
    <div className="flex w-full max-w-6xl flex-col gap-6">
      <div className="flex flex-col gap-1.5">
        <h1 className="text-2xl font-bold">Keyword Research</h1>
        <p className="text-sm text-foreground/55">Discover keyword opportunities and analyze your site&apos;s search performance.</p>
      </div>

      {gscParam === "connected" && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-400">
          Google Search Console connected.
        </div>
      )}
      {gscParam === "error" && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-2.5 text-sm text-red-400">
          Something went wrong connecting Search Console. Please try again.
        </div>
      )}

      <KeywordSearch onSearch={handleSearch} loading={searching} />

      {searchError && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-2.5 text-sm text-red-400">
          {searchError}
        </div>
      )}

      {(searchResult || related) && (
        <div className={`flex flex-col gap-6 transition-opacity ${searching ? "opacity-60" : "opacity-100"}`}>
          {searchResult && <KeywordOverview data={searchResult} />}
          {related && <RelatedKeywords related={related} onSelectKeyword={(kw) => handleSearch(kw, "")} />}
        </div>
      )}

      {statusError && <p className="text-sm text-red-400">{statusError}</p>}

      {status && !ready && (
        <SearchConsoleConnection status={status} onPropertySelected={refreshStatus} onDisconnected={refreshStatus} />
      )}

      {ready && status && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-foreground/50">
            <span className="min-w-0 truncate">
              Connected property: <span className="text-foreground/80">{status.selected_property}</span>
            </span>
            <Button variant="outline" size="sm" onClick={handleDisconnect}>Disconnect</Button>
          </div>

          {dashboardError && (
            <Card><CardContent className="py-4 text-sm text-red-400">{dashboardError}</CardContent></Card>
          )}

          {performance ? (
            <>
              <SearchPerformance data={performance} range={range} onRangeChange={setRange} />
              <KeywordTable rows={performance.rows} />
            </>
          ) : !dashboardError && (
            <Card><CardContent className="py-8 text-center text-sm text-foreground/50">Loading Search Console data...</CardContent></Card>
          )}

          {opportunities && <KeywordOpportunities data={opportunities} />}
        </>
      )}
    </div>
  );
}

export default function KeywordResearchPage() {
  return (
    <Suspense fallback={null}>
      <KeywordResearchContent />
    </Suspense>
  );
}
