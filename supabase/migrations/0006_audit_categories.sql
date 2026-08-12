-- Adds support for selectable audit categories: a visitor can now choose
-- which of the 8 audit categories run for a given audit, instead of the
-- worker always running all 8. `requested_categories` records the
-- selection so the worker (which only receives an audit_id from the arq
-- job payload, not the request body) can read it back from the DB row.
--
-- A skipped *weighted* category (see app/services/scoring.py) must be
-- stored as real NULL, not 0 -- 0 would silently drag overall_score down
-- as if the site scored zero on that dimension. Dropping the not-null
-- constraint on these 7 columns is what makes that distinction possible;
-- the app enforces that at least one weighted category is always selected,
-- so overall_score/grade themselves stay always-computable.
--
-- Run via `supabase db push` or paste into the Supabase SQL editor.

alter table public.audits
    add column requested_categories jsonb not null default
        '["technical","onpage","content","schema","security","mobile","performance","geo_aeo"]'::jsonb;

alter table public.seo_scores
    alter column technical_score drop not null,
    alter column onpage_score drop not null,
    alter column performance_score drop not null,
    alter column content_score drop not null,
    alter column geo_aeo_score drop not null,
    alter column security_score drop not null,
    alter column schema_score drop not null;
