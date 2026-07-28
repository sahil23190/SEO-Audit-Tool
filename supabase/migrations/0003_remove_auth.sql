-- Sanddex SEO Auditor -- remove Supabase Auth entirely.
-- The product no longer has accounts or sign-in: every audit is anonymous.
-- Run via `supabase db push` or paste into the Supabase SQL editor.

-- ---------------------------------------------------------------------------
-- Drop RLS policies that reference auth.uid()/user_id -- nothing queries
-- these tables with a user-scoped key anymore (the backend always uses the
-- service-role key, which bypasses RLS). RLS stays *enabled* on every
-- table, so the anon key still can't read/write anything at all.
-- ---------------------------------------------------------------------------
drop policy if exists "users_select_own" on public.users;
drop policy if exists "audits_select_own" on public.audits;
drop policy if exists "audits_insert_own" on public.audits;
drop policy if exists "audit_results_select_own" on public.audit_results;
drop policy if exists "seo_scores_select_own" on public.seo_scores;
drop policy if exists "reports_select_own" on public.reports;
drop policy if exists "usage_logs_select_own" on public.usage_logs;
drop policy if exists "reports_storage_select_own" on storage.objects;

-- ---------------------------------------------------------------------------
-- Drop the now-meaningless user_id columns (this also drops their indexes
-- and the FK to public.users automatically).
-- ---------------------------------------------------------------------------
alter table public.audits drop column user_id;
alter table public.usage_logs drop column user_id;

-- ---------------------------------------------------------------------------
-- Drop the auth.users sync trigger/function/table -- there's no more
-- Supabase Auth integration to sync from.
-- ---------------------------------------------------------------------------
drop trigger if exists on_auth_user_created on auth.users;
drop function if exists public.handle_new_user();
drop table if exists public.users;
