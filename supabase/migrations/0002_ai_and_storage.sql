-- Sanddex SEO Auditor -- Phase 3: AI recommendations section + report storage
-- Run via `supabase db push` or paste into the Supabase SQL editor.

-- ---------------------------------------------------------------------------
-- Widen audit_results.section to allow the AI recommendations/roadmap output
-- ---------------------------------------------------------------------------
alter table public.audit_results drop constraint audit_results_section_check;

alter table public.audit_results add constraint audit_results_section_check check (
    section in (
        'overview', 'technical', 'onpage', 'content',
        'schema', 'security', 'mobile', 'performance', 'ai_recommendations'
    )
);

-- ---------------------------------------------------------------------------
-- reports.audit_id needs to be unique so the worker can upsert on re-runs
-- ---------------------------------------------------------------------------
alter table public.reports add constraint reports_audit_id_key unique (audit_id);

-- ---------------------------------------------------------------------------
-- Storage bucket for generated PDF reports. Private bucket; objects are
-- stored at `{user_id}/{audit_id}/report.pdf` so RLS can scope access by the
-- first path segment. The backend uploads via the service-role key, which
-- bypasses these policies -- they protect direct client access only.
-- ---------------------------------------------------------------------------
insert into storage.buckets (id, name, public)
values ('reports', 'reports', false)
on conflict (id) do nothing;

create policy "reports_storage_select_own" on storage.objects
    for select using (
        bucket_id = 'reports'
        and auth.uid()::text = (storage.foldername(name))[1]
    );
