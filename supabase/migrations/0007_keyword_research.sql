-- Keyword Research feature: Google Search Console (GSC) integration.
--
-- gsc_connections holds one encrypted OAuth token pair per user (a
-- separate, optional integration from Supabase's own login OAuth, which
-- only ever requested `openid email profile` -- never the Search Console
-- scope). Tokens are encrypted at rest by the backend (app/core/crypto.py,
-- Fernet) before insert; this migration only defines the column shape.
--
-- gsc_query_stats stores GSC's Search Analytics rows per (date, query,
-- page) rather than pre-aggregated ranges, specifically so trend/position
-- comparisons (the "Keyword Opportunities" improving/declining buckets)
-- are computable from stored data without re-querying GSC. A cached row
-- for any date more than a few days in the past is immutable (GSC data
-- settles and never changes retroactively) -- see app/services/gsc_sync.py
-- for the caching policy this schema exists to support.
--
-- Run via `supabase db push` or paste into the Supabase SQL editor.

create table public.gsc_connections (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null unique references auth.users (id) on delete cascade,
    refresh_token_encrypted text not null,
    access_token_encrypted text not null,
    access_token_expires_at timestamptz not null,
    selected_property text,
    connected_at timestamptz not null default now(),
    last_synced_at timestamptz
);

create table public.gsc_query_stats (
    id uuid primary key default gen_random_uuid(),
    connection_id uuid not null references public.gsc_connections (id) on delete cascade,
    property text not null,
    date date not null,
    query text not null,
    page text not null,
    clicks integer not null default 0,
    impressions integer not null default 0,
    ctr numeric(7, 4) not null default 0,
    position numeric(6, 2) not null default 0,
    fetched_at timestamptz not null default now(),
    unique (connection_id, property, date, query, page)
);

create index gsc_query_stats_lookup_idx on public.gsc_query_stats (connection_id, property, date);

-- ---------------------------------------------------------------------------
-- Row Level Security -- same pattern as every other table (0001_init.sql):
-- the backend always uses the service-role client (bypasses RLS); these
-- policies are defense-in-depth against any future client using a
-- user-scoped key.
-- ---------------------------------------------------------------------------
alter table public.gsc_connections enable row level security;
alter table public.gsc_query_stats enable row level security;

create policy "gsc_connections_select_own" on public.gsc_connections
    for select using (auth.uid() = user_id);

create policy "gsc_query_stats_select_own" on public.gsc_query_stats
    for select using (
        exists (
            select 1 from public.gsc_connections
            where gsc_connections.id = gsc_query_stats.connection_id
            and gsc_connections.user_id = auth.uid()
        )
    );
