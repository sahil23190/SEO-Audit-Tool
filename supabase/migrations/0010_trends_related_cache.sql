-- Caches related-query suggestions for a seed keyword (e.g. "shoes" ->
-- "how to choose running shoes", "nike vomero plus", ...), sourced from
-- the user's own self-hosted Google Trends wrapper (see
-- GOOGLE_TRENDS_API_BASE_URL in app/core/config.py). NOTE: that wrapper
-- scrapes trends.google.com -- it is not Google's official, documented
-- Trends API, and can be rate-limited by Google unpredictably (confirmed
-- during development: two consecutive live calls both returned 429).
-- This table is a shared cache (keyed by keyword only, not by user),
-- since the data itself is global, and exists mainly to reduce how often
-- the fragile upstream gets hit and to smooth over rate-limit blips for
-- popular searches.
--
-- Run via `supabase db push` or paste into the Supabase SQL editor.

create table public.trends_related_cache (
    id uuid primary key default gen_random_uuid(),
    keyword text not null unique,
    top_queries jsonb not null default '[]'::jsonb,
    rising_queries jsonb not null default '[]'::jsonb,
    fetched_at timestamptz not null default now()
);

create index trends_related_cache_keyword_idx on public.trends_related_cache (keyword);

-- No RLS-bypassing access needed -- shared, non-user-scoped cache of
-- public suggestion data. Only the backend (service-role client) touches it.
alter table public.trends_related_cache enable row level security;
create policy "trends_related_cache_no_direct_access" on public.trends_related_cache
    for all using (false);
