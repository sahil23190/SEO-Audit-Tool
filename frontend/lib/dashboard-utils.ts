import {
  Code2, FileText, Gauge, LayoutDashboard, Lightbulb, Route, Search, Shield, Smartphone, Sparkles, Wrench,
  type LucideIcon,
} from "lucide-react";

import type { SectionResult } from "@/lib/api";

// Shared between SectionCard (report tiles) and the sidebar's "On This
// Page" jump list, so a category means the same icon everywhere.
export const SECTION_ICONS: Record<string, LucideIcon> = {
  overview: LayoutDashboard,
  technical: Wrench,
  onpage: Search,
  content: FileText,
  schema: Code2,
  security: Shield,
  mobile: Smartphone,
  performance: Gauge,
  geo_aeo: Sparkles,
  "ai-recommendations": Lightbulb,
  roadmap: Route,
};

export const SECTION_LABELS: Record<string, string> = {
  technical: "Technical SEO",
  onpage: "On-Page SEO",
  content: "Content SEO",
  schema: "Schema Markup",
  security: "Security",
  mobile: "Mobile SEO",
  performance: "Performance",
  geo_aeo: "AI Search Readiness (GEO/AEO)",
};

// The 7 categories that feed the weighted overall score (mobile is audited
// but isn't part of the weighted formula -- see backend services/scoring.py).
export const WEIGHTED_SECTIONS = ["technical", "onpage", "performance", "content", "geo_aeo", "security", "schema"];

/** Shared score->color-tier mapping, used by both the stat tiles and every
 * SectionCard so a "60" always reads as the same color everywhere. */
export function scoreVariant(score: number): "success" | "warning" | "danger" {
  if (score >= 85) return "success";
  if (score >= 60) return "warning";
  return "danger";
}

export interface SectionNavItem {
  id: string;
  label: string;
}

/** Builds the sidebar's "On This Page" jump list once results are loaded --
 * overview first, then one entry per audited section (in whatever order the
 * backend returned them), then AI Recommendations/Roadmap if present. */
export function buildSectionNavItems(
  sectionEntries: { section: string; data: SectionResult }[],
  hasAi: boolean,
): SectionNavItem[] {
  const items: SectionNavItem[] = [{ id: "section-overview", label: "Overview" }];
  for (const { section } of sectionEntries) {
    items.push({ id: `section-${section}`, label: SECTION_LABELS[section] ?? section });
  }
  if (hasAi) {
    items.push({ id: "section-ai-recommendations", label: "AI Recommendations" });
    items.push({ id: "section-roadmap", label: "Roadmap" });
  }
  return items;
}

export interface DashboardStats {
  totalIssues: number;
  totalPassed: number;
}

/** Raw counts feeding the stat tiles -- structured critical-issue detail
 * (for the Critical Issues card) comes from `extractIssues` instead, see
 * lib/extract-issues.ts. */
export function computeDashboardStats(sections: { section: string; data: SectionResult }[]): DashboardStats {
  let totalIssues = 0;
  let totalPassed = 0;

  for (const { data } of sections) {
    totalIssues += data.issues?.length ?? 0;
    totalPassed += data.passed?.length ?? 0;
  }

  return { totalIssues, totalPassed };
}
