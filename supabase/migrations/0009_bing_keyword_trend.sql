-- Adds the raw weekly search-volume series to the existing Bing keyword
-- cache (see 0008_bing_keyword_cache.sql) so the Keyword Overview card can
-- render a real trend sparkline and a "search frequency increase" percentage
-- -- both derived arithmetically from Bing's own weekly buckets (recent
-- weeks' average vs. earlier weeks' average), never fabricated. Nullable:
-- rows written before this migration simply have no trend until refreshed.
--
-- Run via `supabase db push` or paste into the Supabase SQL editor.

alter table public.bing_keyword_cache add column weekly_series jsonb;
