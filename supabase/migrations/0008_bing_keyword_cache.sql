-- Real, free search-volume data for arbitrary keywords via Bing Webmaster
-- Tools' GetKeywordStats API (see app/services/bing_keywords.py). Unlike
-- Google Search Console, this isn't scoped to a specific user's verified
-- site -- one backend-held API key answers volume lookups for every
-- Sanddex user, the same pattern as GOOGLE_PAGESPEED_API_KEY. This table
-- is a shared cache (keyed by the lookup itself, not by user/connection)
-- so a popular keyword searched by many users only hits Bing's API once
-- per cache window.
--
-- Run via `supabase db push` or paste into the Supabase SQL editor.

create table public.bing_keyword_cache (
    id uuid primary key default gen_random_uuid(),
    query text not null,
    country text not null,
    language text not null,
    estimated_monthly_searches integer,
    weeks_of_data smallint not null default 0,
    fetched_at timestamptz not null default now(),
    unique (query, country, language)
);

create index bing_keyword_cache_lookup_idx on public.bing_keyword_cache (query, country, language);

-- No RLS needed -- this is a shared, non-user-scoped cache of public
-- aggregate search-volume numbers, not personal data. Only the backend
-- (service-role client) reads/writes it.
alter table public.bing_keyword_cache enable row level security;
create policy "bing_keyword_cache_no_direct_access" on public.bing_keyword_cache
    for all using (false);
