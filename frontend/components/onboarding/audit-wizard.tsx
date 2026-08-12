"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { StepAddSite } from "@/components/onboarding/step-add-site";
import { StepChooseScope } from "@/components/onboarding/step-choose-scope";
import { StepProcessing } from "@/components/onboarding/step-processing";
import { StepReveal } from "@/components/onboarding/step-reveal";
import { StepSignup } from "@/components/onboarding/step-signup";
import { WizardRail } from "@/components/onboarding/wizard-rail";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  type Audit, type AuditResultsOut, type AuditStatus, type SectionKey,
  getAudit, getAuditResults, getAuditStatus, startAudit,
} from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

const ALL_CATEGORIES: SectionKey[] = [
  "technical", "onpage", "content", "schema", "security", "mobile", "performance", "geo_aeo",
];
const POLL_INTERVAL_MS = 2000;

type Step = "signup" | "add-site" | "choose-scope" | "processing" | "reveal";

export function AuditWizard() {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();

  // null until we know whether to start at "signup" or "add-site" -- decided
  // once, at mount, and never re-derived, so finishing sign-up mid-wizard
  // doesn't jump the rail out from under the user.
  const [step, setStep] = useState<Step | null>(null);
  const [includesSignup, setIncludesSignup] = useState(false);

  const [url, setUrl] = useState("");
  const [categories, setCategories] = useState<SectionKey[]>(ALL_CATEGORIES);
  const [audit, setAudit] = useState<Audit | null>(null);
  const [status, setStatus] = useState<AuditStatus | null>(null);
  const [progress, setProgress] = useState(0);
  const [results, setResults] = useState<AuditResultsOut | null>(null);
  const [startError, setStartError] = useState<string | null>(null);

  useEffect(() => {
    if (authLoading || step !== null) return;
    setIncludesSignup(!user);
    setStep(user ? "add-site" : "signup");
  }, [authLoading, user, step]);

  // Real-progress polling, identical pattern to the dashboard's own poll.
  useEffect(() => {
    if (!audit || step !== "processing") return;
    let cancelled = false;

    async function poll() {
      try {
        const s = await getAuditStatus(audit!.id);
        if (cancelled) return;
        setStatus(s.status);
        setProgress(s.progress);

        if (s.status === "completed" || s.status === "failed") {
          const [auditRow, resultsRow] = await Promise.all([
            getAudit(audit!.id),
            s.status === "completed" ? getAuditResults(audit!.id) : Promise.resolve(null),
          ]);
          if (cancelled) return;
          setAudit(auditRow);
          if (resultsRow) setResults(resultsRow);
          return;
        }
      } catch (err) {
        if (!cancelled) setStartError(err instanceof Error ? err.message : "Something went wrong");
        return;
      }
      if (!cancelled) setTimeout(poll, POLL_INTERVAL_MS);
    }

    poll();
    return () => {
      cancelled = true;
    };
  }, [audit, step]);

  useEffect(() => {
    if (status === "completed" && results) setStep("reveal");
  }, [status, results]);

  async function handleStartAudit(selectedCategories: SectionKey[]) {
    setStartError(null);
    setCategories(selectedCategories);
    try {
      const created = await startAudit(url, selectedCategories);
      setAudit(created);
      setStatus(created.status);
      setProgress(created.progress);
      setStep("processing");
    } catch (err) {
      setStartError(err instanceof Error ? err.message : "Failed to start audit");
    }
  }

  if (step === null) return null;

  const railLabels = includesSignup
    ? ["Sign up", "Add site", "Choose scope", "Audit"]
    : ["Add site", "Choose scope", "Audit"];
  const stepToRailIndex: Record<Step, number> = includesSignup
    ? { signup: 0, "add-site": 1, "choose-scope": 2, processing: 3, reveal: 3 }
    : { signup: 0, "add-site": 0, "choose-scope": 1, processing: 2, reveal: 2 };
  const totalSteps = railLabels.length;
  const addSiteLabel = `Step ${includesSignup ? 2 : 1} of ${totalSteps}`;
  const scopeLabel = `Step ${includesSignup ? 3 : 2} of ${totalSteps}`;

  return (
    <div className="flex min-h-[calc(100vh-56px)] flex-col items-center px-4 py-8">
      <WizardRail labels={railLabels} activeIndex={stepToRailIndex[step]} />

      <div className="flex w-full flex-1 flex-col items-center justify-center py-8">
        {step === "signup" && <StepSignup onSuccess={() => setStep("add-site")} />}

        {step === "add-site" && (
          <StepAddSite
            initialUrl={url}
            stepLabel={addSiteLabel}
            onNext={(value) => {
              setUrl(value);
              setStep("choose-scope");
            }}
            onBack={includesSignup ? () => setStep("signup") : undefined}
          />
        )}

        {step === "choose-scope" && (
          <StepChooseScope
            initial={categories}
            stepLabel={scopeLabel}
            onSubmit={handleStartAudit}
            onBack={() => setStep("add-site")}
          />
        )}

        {step === "processing" && status === "failed" && (
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle>Audit failed</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-red-400">{audit?.error_message ?? "The audit could not be completed."}</p>
            </CardContent>
          </Card>
        )}

        {step === "processing" && status !== "failed" && (
          <StepProcessing url={url} categories={categories} status={status} progress={progress} />
        )}

        {step === "reveal" && audit && results && (
          <StepReveal
            audit={audit}
            results={results}
            onViewDashboard={() => router.push(`/dashboard?audit=${audit.id}`)}
          />
        )}

        {startError && step !== "processing" && <p className="mt-4 text-sm text-red-400">{startError}</p>}
      </div>
    </div>
  );
}
