import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight, BadgeCheck, Code2, FileText, Gauge, Route as RouteIcon,
  Search, Shield, Smartphone, Sparkles, Wrench,
} from "lucide-react";

import { ParticleNetworkBackground } from "@/components/landing/particle-network-background";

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

      <section className="relative mx-auto flex max-w-4xl flex-col items-center px-4 py-20 text-center sm:py-28">
        <div aria-hidden className="pointer-events-none absolute inset-0 -z-10 overflow-hidden">
          <div className="animate-float-slow absolute -top-32 left-1/4 h-72 w-72 rounded-full bg-primary/15 blur-3xl" />
          <div className="animate-float-slower absolute right-1/4 top-40 h-96 w-96 rounded-full bg-emerald-500/10 blur-3xl" />
        </div>

        <span className="animate-wizard-rise mb-4 inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs font-medium text-foreground/60">
          <BadgeCheck className="h-3.5 w-3.5 text-primary" /> Free full site audit, no card required
        </span>
        <h1 className="animate-wizard-rise w-full break-words text-3xl font-extrabold leading-tight sm:text-4xl lg:text-5xl [animation-delay:80ms]">
          Know exactly what&apos;s holding your site back in{" "}
          <span className="animate-gradient-x bg-gradient-to-r from-primary via-sky-300 to-primary bg-[length:200%_auto] bg-clip-text text-transparent">
            search results
          </span>
        </h1>
        <p className="animate-wizard-rise mx-auto mt-5 w-full max-w-2xl text-base text-foreground/60 sm:text-lg [animation-delay:160ms]">
          Sanddex crawls your site and scores it across 8 real SEO categories — technical, on-page,
          content, schema, security, mobile, performance, and AI search readiness — then hands you
          a prioritized, AI-written roadmap of exactly what to fix first.
        </p>
        <div className="animate-wizard-rise mt-8 flex flex-col gap-3 sm:flex-row [animation-delay:240ms]">
          <Link
            href="/start"
            className="group inline-flex items-center justify-center gap-2 rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground shadow-[0_0_24px_hsl(var(--primary)/0.35)] transition-transform hover:scale-[1.03]"
          >
            Start Free Audit
            <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
          </Link>
          <Link
            href="/login"
            className="inline-flex items-center justify-center rounded-full border border-white/15 px-6 py-3 text-sm font-semibold text-foreground/80 transition-colors hover:border-white/30 hover:text-foreground"
          >
            Sign in
          </Link>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16">
        <h2 className="text-center text-2xl font-bold">Everything a real SEO audit should cover</h2>
        <p className="mx-auto mt-2 max-w-xl text-center text-sm text-foreground/55">
          No guesswork, no fabricated scores — every finding traces back to something we actually
          found crawling your site.
        </p>
        <div className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map(({ icon: Icon, label, desc }, i) => (
            <div
              key={label}
              className="animate-wizard-rise group rounded-2xl border border-white/5 bg-white/[0.02] p-5 transition-all duration-200 hover:-translate-y-1 hover:border-primary/30 hover:bg-white/[0.04]"
              style={{ animationDelay: `${i * 60}ms` }}
            >
              <span className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-primary transition-transform duration-200 group-hover:scale-110">
                <Icon className="h-5 w-5" />
              </span>
              <p className="font-semibold">{label}</p>
              <p className="mt-1 text-sm text-foreground/55">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-5xl px-4 py-16">
        <h2 className="text-center text-2xl font-bold">How it works</h2>
        <p className="mx-auto mt-2 max-w-xl text-center text-sm text-foreground/55">
          From URL to prioritized action plan, in three steps.
        </p>
        <div className="relative mt-12">
          <div
            aria-hidden
            className="absolute left-0 right-0 top-[38px] hidden h-px bg-gradient-to-r from-transparent via-primary/30 to-transparent sm:block"
          />
          <div className="relative grid grid-cols-1 gap-6 sm:grid-cols-3">
            {STEPS.map(({ n, title, desc }, i) => (
              <div
                key={n}
                className="animate-wizard-rise group rounded-2xl border border-white/5 bg-white/[0.02] p-6 text-center transition-all duration-200 hover:-translate-y-1 hover:border-primary/30 hover:bg-white/[0.04]"
                style={{ animationDelay: `${i * 120}ms` }}
              >
                <span className="relative z-10 mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full border border-primary/40 bg-background text-lg font-bold text-primary shadow-[0_0_16px_hsl(var(--primary)/0.35)] transition-transform duration-200 group-hover:scale-110">
                  {n}
                </span>
                <p className="font-semibold">{title}</p>
                <p className="mt-1.5 text-sm text-foreground/55">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-5xl px-4 py-16">
        <div className="animate-wizard-rise flex flex-col items-center gap-6 rounded-3xl border border-white/5 bg-gradient-to-br from-primary/10 via-white/[0.02] to-transparent p-8 text-center sm:p-12">
          <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/15 text-primary">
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
            className="inline-flex items-center gap-2 rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground transition-transform hover:scale-[1.03]"
          >
            Get started free <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>
    </main>
  );
}
