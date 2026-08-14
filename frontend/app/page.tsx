import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight, BadgeCheck, Code2, FileText, Gauge, Route as RouteIcon,
  Search, Shield, Smartphone, Sparkles, Wrench,
} from "lucide-react";

import { ParticleNetworkBackground } from "@/components/landing/particle-network-background";
import { ProgressRing } from "@/components/ui/progress-ring";

const RING_COLOR: Record<"success" | "warning" | "danger", string> = {
  success: "hsl(160 84% 45%)",
  warning: "hsl(38 92% 55%)",
  danger: "hsl(0 84% 60%)",
};

// Real output from an actual audit run through this tool -- an
// illustrative "example report" preview, not fabricated marketing numbers.
const EXAMPLE_SCORES = [
  { label: "Technical", value: 83, variant: "warning" as const },
  { label: "On-Page", value: 42, variant: "danger" as const },
  { label: "Content", value: 54, variant: "danger" as const },
];

const STATS = [
  { value: "8", label: "SEO categories audited" },
  { value: "~1 min", label: "Full crawl & analysis" },
  { value: "$0", label: "To get your first report" },
];

export const metadata: Metadata = {
  title: "Sanddex — Free SEO Site Audit & Keyword Research",
  description:
    "Run a full technical, on-page, content, and AI-search-readiness audit of any website in about a minute — free, no card required. Plus real Search Console-backed keyword research.",
};

const FEATURES = [
  { icon: Wrench, label: "Technical SEO", desc: "Robots.txt, sitemaps, canonicals, redirects, broken links." },
  { icon: Search, label: "On-Page SEO", desc: "Titles, meta descriptions, headings, alt text, internal linking." },
  { icon: FileText, label: "Content SEO", desc: "Thin content, near-duplicate pages, E-E-A-T signals." },
  { icon: Code2, label: "Schema Markup", desc: "Structured data coverage and JSON-LD validation." },
  { icon: Shield, label: "Security", desc: "HTTPS, headers, and other baseline security checks." },
  { icon: Smartphone, label: "Mobile SEO", desc: "Viewport, tap targets, and mobile-friendliness." },
  { icon: Gauge, label: "Performance", desc: "Core Web Vitals via Google PageSpeed Insights." },
  { icon: Sparkles, label: "AI Search Readiness", desc: "Authorship, FAQs, and structured content AI engines can cite." },
];

const STEPS = [
  { n: "1", title: "Enter your URL", desc: "No account needed to see what we find." },
  { n: "2", title: "Get scored across 8 categories", desc: "A full crawl and analysis in about a minute." },
  { n: "3", title: "Follow an AI-prioritized roadmap", desc: "Know exactly what to fix first, and why." },
];

export default function HomePage() {
  return (
    <main className="relative overflow-hidden">
      <div aria-hidden className="pointer-events-none fixed inset-0 -z-10">
        <ParticleNetworkBackground />
      </div>

      <section className="relative mx-auto grid max-w-6xl grid-cols-1 items-center gap-12 px-4 py-16 sm:py-24 lg:grid-cols-2 lg:gap-8">
        <div aria-hidden className="pointer-events-none absolute inset-0 -z-10 overflow-hidden">
          <div className="animate-float-slow absolute -top-32 left-1/4 h-72 w-72 rounded-full bg-primary/15 blur-3xl" />
          <div className="animate-float-slower absolute right-1/4 top-40 h-96 w-96 rounded-full bg-emerald-500/10 blur-3xl" />
          {/* Readability fade so the network's nodes/lines don't compete
             with the headline -- dims the top of the hero (where the
             badge/headline always sit, on mobile or desktop) without
             hiding the network at the edges. */}
          <div className="absolute inset-x-0 top-0 h-72 bg-gradient-to-b from-background/70 via-background/25 to-transparent" />
        </div>

        <div className="flex flex-col items-center text-center lg:items-start lg:text-left">
          <span className="animate-wizard-rise mb-5 inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-white/[0.05] px-3 py-1.5 text-xs font-medium text-foreground/70">
            <BadgeCheck className="h-3.5 w-3.5 shrink-0 text-primary" /> Free full site audit, no card required
          </span>
          <h1 className="animate-wizard-rise w-full break-words text-4xl font-extrabold leading-[1.15] sm:text-5xl [animation-delay:80ms]">
            Know exactly what&apos;s
            <br />
            holding your site back
            <br />
            in{" "}
            <span className="animate-gradient-x bg-gradient-to-r from-primary via-sky-300 to-primary bg-[length:200%_auto] bg-clip-text text-transparent">
              search results
            </span>
          </h1>
          <p className="animate-wizard-rise mt-5 w-full max-w-lg text-base leading-relaxed text-foreground/60 sm:text-lg [animation-delay:160ms]">
            Sanddex crawls your site and scores it across 8 real SEO categories — technical, on-page,
            content, schema, security, mobile, performance, and AI search readiness — then hands you
            a prioritized, AI-written roadmap of exactly what to fix first.
          </p>
          <div className="animate-wizard-rise mt-8 flex flex-col gap-3 sm:flex-row [animation-delay:240ms]">
            <Link
              href="/start"
              className="group inline-flex items-center justify-center gap-2 rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground shadow-[0_0_24px_hsl(var(--primary)/0.35)] transition-all hover:scale-[1.03] hover:shadow-[0_0_32px_hsl(var(--primary)/0.55)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background"
            >
              Start Free Audit
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </Link>
            <Link
              href="/login"
              className="inline-flex items-center justify-center rounded-full border border-white/15 px-6 py-3 text-sm font-semibold text-foreground/80 transition-colors hover:border-white/30 hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background"
            >
              Sign in
            </Link>
          </div>

          <div className="animate-wizard-rise mt-12 flex flex-wrap justify-center gap-x-10 gap-y-4 lg:justify-start [animation-delay:300ms]">
            {STATS.map((s) => (
              <div key={s.label}>
                <p className="text-2xl font-bold text-primary">{s.value}</p>
                <p className="text-xs text-foreground/55">{s.label}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="animate-wizard-rise relative flex justify-center [animation-delay:200ms] lg:justify-end">
          <div
            aria-hidden
            className="absolute h-[85%] w-[85%] -translate-y-4 rounded-full bg-primary/10 blur-3xl lg:translate-x-4"
          />
          <div className="relative w-full max-w-md rounded-3xl border border-white/10 bg-white/[0.03] p-6 shadow-[0_24px_70px_rgba(0,0,0,0.45),inset_0_1px_0_rgba(255,255,255,0.06)]">
            <div className="mb-5 flex items-center justify-between">
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-red-400/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-amber-400/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/70" />
              </span>
              <span className="text-[11px] font-medium uppercase tracking-wide text-foreground/40">Example report</span>
            </div>

            <div className="mb-5 flex items-center justify-between rounded-xl border border-amber-500/25 bg-amber-500/[0.06] px-4 py-3">
              <span className="text-xs font-medium uppercase tracking-wide text-foreground/50">Overall Score</span>
              <span className="flex items-baseline gap-1">
                <span className="text-2xl font-bold text-amber-400">60</span>
                <span className="text-xs font-medium text-foreground/40">/100</span>
              </span>
            </div>

            <div className="flex flex-wrap justify-center gap-6">
              {EXAMPLE_SCORES.map((s) => (
                <div key={s.label} className="flex flex-col items-center gap-2">
                  <ProgressRing percent={s.value} size={84} strokeWidth={6} glow={false} color={RING_COLOR[s.variant]}>
                    <span className="text-base font-bold" style={{ color: RING_COLOR[s.variant] }}>{s.value}</span>
                  </ProgressRing>
                  <span className="text-xs text-foreground/55">{s.label}</span>
                </div>
              ))}
            </div>

            <div className="mt-6 flex items-center justify-between rounded-xl border border-white/5 bg-white/[0.02] px-4 py-3">
              <span className="text-xs font-medium uppercase tracking-wide text-foreground/40">Critical Issues</span>
              <span className="text-lg font-bold text-red-400">8</span>
            </div>
          </div>
        </div>
      </section>

      <section className="relative mx-auto max-w-6xl px-4 py-14">
        <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-40 bg-gradient-to-b from-background/60 to-transparent" />
        <h2 className="text-center text-2xl font-bold">Everything a real SEO audit should cover</h2>
        <p className="mx-auto mt-2 max-w-xl text-center text-sm text-foreground/55">
          No guesswork, no fabricated scores — every finding traces back to something we actually
          found crawling your site.
        </p>
        <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map(({ icon: Icon, label, desc }, i) => (
            <div
              key={label}
              className="animate-wizard-rise group rounded-2xl border border-white/10 bg-white/[0.045] p-5 transition-all duration-200 hover:-translate-y-1 hover:border-primary/30 hover:bg-white/[0.07]"
              style={{ animationDelay: `${i * 60}ms` }}
            >
              <span
                aria-hidden
                className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-primary transition-transform duration-200 group-hover:scale-110"
              >
                <Icon className="h-5 w-5" />
              </span>
              <p className="font-semibold">{label}</p>
              <p className="mt-1.5 text-sm leading-relaxed text-foreground/55">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="relative mx-auto max-w-6xl px-4 py-14">
        <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-40 bg-gradient-to-b from-background/60 to-transparent" />
        <h2 className="text-center text-2xl font-bold">How it works</h2>
        <p className="mx-auto mt-2 max-w-xl text-center text-sm text-foreground/55">
          From URL to prioritized action plan, in three steps.
        </p>
        <div className="relative mt-8">
          <div
            aria-hidden
            className="absolute left-0 right-0 top-[38px] hidden h-px bg-gradient-to-r from-transparent via-primary/50 to-transparent sm:block"
          />
          <div className="relative grid grid-cols-1 gap-6 sm:grid-cols-3">
            {STEPS.map(({ n, title, desc }, i) => (
              <div
                key={n}
                className="animate-wizard-rise group rounded-2xl border border-white/10 bg-white/[0.045] p-6 text-center transition-all duration-200 hover:-translate-y-1 hover:border-primary/30 hover:bg-white/[0.07]"
                style={{ animationDelay: `${i * 120}ms` }}
              >
                <span className="relative z-10 mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full border border-primary/40 bg-background text-lg font-bold text-primary shadow-[0_0_16px_hsl(var(--primary)/0.35)] transition-transform duration-200 group-hover:scale-110">
                  {n}
                </span>
                <p className="font-semibold">{title}</p>
                <p className="mt-1.5 text-sm leading-relaxed text-foreground/55">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-14">
        <div className="animate-wizard-rise mx-auto flex max-w-4xl flex-col items-center gap-4 rounded-3xl border border-white/10 bg-gradient-to-br from-primary/[0.08] via-white/[0.03] to-white/[0.02] p-8 text-center sm:p-10">
          <span aria-hidden className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/15 text-primary">
            <RouteIcon className="h-6 w-6" />
          </span>
          <h2 className="text-2xl font-bold">Keyword research, backed by real data</h2>
          <p className="max-w-2xl text-foreground/60">
            Connect Google Search Console to see the queries, clicks, and rankings your own site
            already gets — plus real (never fabricated) search-volume estimates, related keyword
            suggestions, and trend data for any keyword you search.
          </p>
          <Link
            href="/start"
            className="mt-1 inline-flex items-center gap-2 rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground transition-all hover:scale-[1.03] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background"
          >
            Get started free <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>
    </main>
  );
}
