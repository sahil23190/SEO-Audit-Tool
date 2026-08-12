import type { SectionResult } from "@/lib/api";

export type IssueSeverity = "critical" | "warning";

export interface ExtractedIssue {
  id: string;
  message: string;
  detail?: string;
  severity: IssueSeverity;
  urls: string[];
}

const CRITICAL_SCORE_THRESHOLD = 60;

function mk(id: string, message: string, severity: IssueSeverity, urls: string[], detail?: string): ExtractedIssue {
  return { id, message, severity, urls, detail };
}

/** `data.titles.duplicates` etc. are `{ [value]: url[] }` maps -- this
 * flattens all affected pages across every duplicate group into one deduped
 * list, since AffectedUrlList shows "which pages", not "which groups". */
function flattenGroups(groups: Record<string, string[]> | undefined): string[] {
  if (!groups) return [];
  return [...new Set(Object.values(groups).flat())];
}

function extractOnpageIssues(data: SectionResult, severity: IssueSeverity): ExtractedIssue[] {
  const titles = data.titles as { missing: string[]; duplicates: Record<string, string[]> } | undefined;
  const descriptions = data.meta_descriptions as { missing: string[] } | undefined;
  const headings = data.headings as { missing_h1: string[]; multiple_h1: string[] } | undefined;
  const images = data.images as { missing_alt: { page: string; src: string }[] } | undefined;
  const links = data.internal_links as { orphan_pages: string[] } | undefined;

  const out: ExtractedIssue[] = [];
  if (titles?.missing.length) {
    out.push(mk("onpage-title-missing", `${titles.missing.length} page(s) missing a title tag`, severity, titles.missing));
  }
  const dupTitleUrls = flattenGroups(titles?.duplicates);
  if (dupTitleUrls.length) {
    out.push(mk(
      "onpage-title-dup", `${Object.keys(titles!.duplicates).length} duplicate title(s)`, severity, dupTitleUrls,
    ));
  }
  if (descriptions?.missing.length) {
    out.push(mk(
      "onpage-desc-missing", `${descriptions.missing.length} page(s) missing a meta description`, severity,
      descriptions.missing, "Search engines fall back to an auto-generated snippet, which usually hurts click-through.",
    ));
  }
  if (headings?.missing_h1.length) {
    out.push(mk("onpage-h1-missing", `${headings.missing_h1.length} page(s) missing an H1`, severity, headings.missing_h1));
  }
  if (headings?.multiple_h1.length) {
    out.push(mk(
      "onpage-h1-multiple", `${headings.multiple_h1.length} page(s) with multiple H1 tags`, severity, headings.multiple_h1,
    ));
  }
  if (images?.missing_alt.length) {
    out.push(mk(
      "onpage-alt-missing", `${images.missing_alt.length} image(s) missing alt text`, severity,
      [...new Set(images.missing_alt.map((i) => i.page))],
      "Invisible to accessibility tools and AI search crawlers.",
    ));
  }
  if (links?.orphan_pages.length) {
    out.push(mk(
      "onpage-orphans", `${links.orphan_pages.length} orphan page(s) detected`, severity, links.orphan_pages,
      "Not linked from anywhere else on the site, making them hard for search engines to find.",
    ));
  }
  return out;
}

function extractTechnicalIssues(data: SectionResult, severity: IssueSeverity): ExtractedIssue[] {
  const robots = data.robots_txt as { status: string } | undefined;
  const sitemap = data.sitemap as { status: string } | undefined;
  const canonical = data.canonical as { missing: string[]; duplicates: Record<string, string[]> } | undefined;
  const redirects = data.redirects as { loops: string[] } | undefined;
  const brokenLinks = (data.broken_links as { url: string }[] | undefined) ?? [];

  const out: ExtractedIssue[] = [];
  if (robots && robots.status !== "exists") {
    out.push(mk("tech-robots", `robots.txt ${robots.status}`, severity, []));
  }
  if (sitemap && sitemap.status !== "exists") {
    out.push(mk("tech-sitemap", `XML sitemap ${sitemap.status}`, severity, []));
  }
  if (canonical?.missing.length) {
    out.push(mk("tech-canonical-missing", `${canonical.missing.length} page(s) missing a canonical tag`, severity, canonical.missing));
  }
  const dupCanonicalUrls = flattenGroups(canonical?.duplicates);
  if (dupCanonicalUrls.length) {
    out.push(mk(
      "tech-canonical-dup", `${Object.keys(canonical!.duplicates).length} canonical target(s) shared by multiple pages`,
      severity, dupCanonicalUrls,
    ));
  }
  if (redirects?.loops.length) {
    out.push(mk("tech-redirect-loops", `${redirects.loops.length} redirect loop(s) detected`, severity, redirects.loops));
  }
  if (brokenLinks.length) {
    out.push(mk(
      "tech-broken-links", `${brokenLinks.length} broken link(s) detected`, severity, brokenLinks.map((l) => l.url),
      "Links that error out or fail to load waste crawl budget and hurt user experience.",
    ));
  }
  return out;
}

function extractContentIssues(data: SectionResult, severity: IssueSeverity): ExtractedIssue[] {
  const pages = (data.pages as { url: string; word_count: number; content_depth: string }[] | undefined) ?? [];
  const duplicates = (data.duplicate_content as { page_a: string; page_b: string }[] | undefined) ?? [];
  const eeat = (data.eeat as Record<string, boolean> | undefined) ?? {};

  const out: ExtractedIssue[] = [];
  const thin = pages.filter((p) => p.content_depth === "thin");
  if (thin.length) {
    out.push(mk(
      "content-thin", `${thin.length} page(s) with thin content (<300 words)`, severity, thin.map((p) => p.url),
      "Thin pages rarely satisfy search intent and struggle to rank.",
    ));
  }
  if (duplicates.length) {
    const urls = [...new Set(duplicates.flatMap((d) => [d.page_a, d.page_b]))];
    out.push(mk(
      "content-duplicate", `${duplicates.length} pair(s) of near-duplicate content`, severity, urls,
      "Search engines may struggle to pick which page to rank, splitting ranking signals between them.",
    ));
  }
  for (const [key, present] of Object.entries(eeat)) {
    if (!present) out.push(mk(`content-eeat-${key}`, `No ${key} signal detected anywhere on the site`, severity, []));
  }
  return out;
}

function extractSchemaIssues(data: SectionResult, severity: IssueSeverity): ExtractedIssue[] {
  const missing = (data.missing as string[] | undefined) ?? [];
  const errors = (data.errors as { page: string; error: string }[] | undefined) ?? [];

  const out: ExtractedIssue[] = [];
  if (missing.length) {
    out.push(mk("schema-missing", `Missing schema types: ${missing.join(", ")}`, severity, []));
  }
  if (errors.length) {
    out.push(mk(
      "schema-errors", `${errors.length} page(s) with invalid JSON-LD`, severity,
      [...new Set(errors.map((e) => e.page))],
    ));
  }
  return out;
}

function extractGeoAeoIssues(data: SectionResult, severity: IssueSeverity): ExtractedIssue[] {
  const missingAuthorship = (data.pages_missing_authorship as string[] | undefined) ?? [];
  const substantial = (data.substantial_content_pages as string[] | undefined) ?? [];
  const faqCount = (data.faq_heading_count as number | undefined) ?? 0;
  const structuredPages = (data.structured_content_pages as string[] | undefined) ?? [];

  const out: ExtractedIssue[] = [];
  if (missingAuthorship.length) {
    const message = missingAuthorship.length === substantial.length
      ? `No author byline or publish/modified date found on ${missingAuthorship.length} content page(s)`
      : `${missingAuthorship.length} of ${substantial.length} content page(s) missing author/date signals`;
    out.push(mk(
      "geo-authorship", message, severity, missingAuthorship,
      "AI answer engines weight authorship and freshness signals when choosing what to cite.",
    ));
  }
  if (faqCount === 0) {
    out.push(mk(
      "geo-faq", "No FAQ-style headings found (H2/H3 phrased as a question)", severity, [],
      "Q&A-formatted content is far more likely to be lifted directly into an AI-generated answer.",
    ));
  }
  if (structuredPages.length === 0) {
    out.push(mk(
      "geo-structured", "No comparison tables or structured lists found", severity, [],
      "Tabular/list content is easier for AI systems to parse and cite than prose paragraphs.",
    ));
  }
  return out;
}

/** Turns a section's raw `issues`/structured sibling fields into a
 * consistent shape every issue-rendering component can share. Severity is
 * derived from the SAME rule the dashboard's top-level Critical Issues card
 * already used (category score < 60) -- not a new classification.
 *
 * For the 5 modules with known structured sibling fields (titles.missing,
 * broken_links, ...), this re-derives issues directly from that data so the
 * full affected-URL list is available (the backend's own `issues: string[]`
 * truncates at 5 examples per finding). Everything else falls back to the
 * plain `issues` strings with no URL list -- those modules don't have
 * per-page location data to offer. */
export function extractIssues(section: string, data: SectionResult): ExtractedIssue[] {
  const severity: IssueSeverity = (data.score ?? 100) < CRITICAL_SCORE_THRESHOLD ? "critical" : "warning";

  switch (section) {
    case "onpage":
      return extractOnpageIssues(data, severity);
    case "technical":
      return extractTechnicalIssues(data, severity);
    case "content":
      return extractContentIssues(data, severity);
    case "schema":
      return extractSchemaIssues(data, severity);
    case "geo_aeo":
      return extractGeoAeoIssues(data, severity);
    default:
      return (data.issues ?? []).map((message, i) => mk(`${section}-issue-${i}`, message, severity, []));
  }
}
