-- Adds the GEO/AEO (AI-answer-engine citability) score to seo_scores, and
-- allows 'geo_aeo' as an audit_results.section value, for the new
-- services/geo_aeo_audit.py scoring dimension.
-- Run via `supabase db push` or paste into the Supabase SQL editor.

alter table public.seo_scores
    add column geo_aeo_score numeric(5, 2) not null default 0;

alter table public.audit_results drop constraint audit_results_section_check;

alter table public.audit_results add constraint audit_results_section_check check (
    section in (
        'overview', 'technical', 'onpage', 'content',
        'schema', 'security', 'mobile', 'performance', 'geo_aeo', 'ai_recommendations'
    )
);
