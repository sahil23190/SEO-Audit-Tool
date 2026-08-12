-- Re-adds account association for audits. Auth was previously removed
-- entirely (see 0003_remove_auth.sql); this restores less than existed
-- before -- no public.users mirror table/trigger, no user_id on
-- usage_logs, no RLS policies -- since nothing in this phase needs them
-- (see the "Bring Back Accounts" plan for the full reasoning). The
-- backend exclusively uses the service-role client, so RLS staying
-- enabled with zero policies (as it already is) is correct and
-- unaffected by this migration.
--
-- Audit-taking itself stays fully anonymous: user_id is nullable, so a
-- logged-out visitor's audit is simply a row with user_id = null.
-- Run via `supabase db push` or paste into the Supabase SQL editor.

alter table public.audits
    add column user_id uuid references auth.users (id) on delete set null;

create index audits_user_id_idx on public.audits (user_id);
