-- Sanddex SEO Auditor -- initial schema
-- Tables: users, audits, audit_results, seo_scores, reports, usage_logs
-- Run via `supabase db push` or paste into the Supabase SQL editor.

create extension if not exists "pgcrypto";

-- ---------------------------------------------------------------------------
-- users: profile row mirroring auth.users, one-to-one via trigger below
-- ---------------------------------------------------------------------------
create table public.users (
    id uuid primary key references auth.users (id) on delete cascade,
    email text not null,
    full_name text,
    plan text not null default 'free' check (plan in ('free', 'pro', 'agency')),
    created_at timestamptz not null default now()
);

create function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = public
as $$
begin
    insert into public.users (id, email, full_name)
    values (new.id, new.email, new.raw_user_meta_data ->> 'full_name');
    return new;
end;
$$;

create trigger on_auth_user_created
    after insert on auth.users
    for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------------------
-- audits: one row per audit job
-- ---------------------------------------------------------------------------
create table public.audits (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users (id) on delete cascade,
    url text not null,
    status text not null default 'pending'
        check (status in ('pending', 'crawling', 'analyzing', 'generating_report', 'completed', 'failed')),
    progress smallint not null default 0 check (progress between 0 and 100),
    error_message text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    completed_at timestamptz
);

create index audits_user_id_idx on public.audits (user_id);
create index audits_status_idx on public.audits (status);

create function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

create trigger audits_set_updated_at
    before update on public.audits
    for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- audit_results: one row per audit section (technical, onpage, content, ...)
-- ---------------------------------------------------------------------------
create table public.audit_results (
    id uuid primary key default gen_random_uuid(),
    audit_id uuid not null references public.audits (id) on delete cascade,
    section text not null check (
        section in (
            'overview', 'technical', 'onpage', 'content',
            'schema', 'security', 'mobile', 'performance'
        )
    ),
    data jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    unique (audit_id, section)
);

create index audit_results_audit_id_idx on public.audit_results (audit_id);

-- ---------------------------------------------------------------------------
-- seo_scores: one row per audit with the weighted scoring breakdown
-- ---------------------------------------------------------------------------
create table public.seo_scores (
    id uuid primary key default gen_random_uuid(),
    audit_id uuid not null unique references public.audits (id) on delete cascade,
    overall_score numeric(5, 2) not null,
    grade text not null check (grade in ('A+', 'A', 'B', 'C', 'D')),
    technical_score numeric(5, 2) not null,
    onpage_score numeric(5, 2) not null,
    performance_score numeric(5, 2) not null,
    content_score numeric(5, 2) not null,
    security_score numeric(5, 2) not null,
    schema_score numeric(5, 2) not null,
    created_at timestamptz not null default now()
);

create index seo_scores_audit_id_idx on public.seo_scores (audit_id);

-- ---------------------------------------------------------------------------
-- reports: generated PDF metadata + Supabase Storage location
-- ---------------------------------------------------------------------------
create table public.reports (
    id uuid primary key default gen_random_uuid(),
    audit_id uuid not null references public.audits (id) on delete cascade,
    storage_path text not null,
    pdf_url text,
    file_size_bytes bigint,
    generated_at timestamptz not null default now()
);

create index reports_audit_id_idx on public.reports (audit_id);

-- ---------------------------------------------------------------------------
-- usage_logs: audit trail of user/system actions (rate limiting, billing, etc.)
-- ---------------------------------------------------------------------------
create table public.usage_logs (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references public.users (id) on delete cascade,
    audit_id uuid references public.audits (id) on delete set null,
    action text not null,
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create index usage_logs_user_id_idx on public.usage_logs (user_id);
create index usage_logs_created_at_idx on public.usage_logs (created_at);

-- ---------------------------------------------------------------------------
-- Row Level Security
-- The FastAPI backend uses the service-role key (bypasses RLS) for worker
-- writes. These policies protect direct client access (e.g. from Next.js
-- using the anon/user key).
-- ---------------------------------------------------------------------------
alter table public.users enable row level security;
alter table public.audits enable row level security;
alter table public.audit_results enable row level security;
alter table public.seo_scores enable row level security;
alter table public.reports enable row level security;
alter table public.usage_logs enable row level security;

create policy "users_select_own" on public.users
    for select using (auth.uid() = id);

create policy "audits_select_own" on public.audits
    for select using (auth.uid() = user_id);

create policy "audits_insert_own" on public.audits
    for insert with check (auth.uid() = user_id);

create policy "audit_results_select_own" on public.audit_results
    for select using (
        exists (
            select 1 from public.audits
            where audits.id = audit_results.audit_id
            and audits.user_id = auth.uid()
        )
    );

create policy "seo_scores_select_own" on public.seo_scores
    for select using (
        exists (
            select 1 from public.audits
            where audits.id = seo_scores.audit_id
            and audits.user_id = auth.uid()
        )
    );

create policy "reports_select_own" on public.reports
    for select using (
        exists (
            select 1 from public.audits
            where audits.id = reports.audit_id
            and audits.user_id = auth.uid()
        )
    );

create policy "usage_logs_select_own" on public.usage_logs
    for select using (auth.uid() = user_id);
