import { createClient } from "@supabase/supabase-js";

// Browser-only client, used solely for Supabase Auth session management --
// all data access still goes through the FastAPI backend (lib/api.ts), so
// this never queries Postgres tables directly. Default options already
// have persistSession/autoRefreshToken/detectSessionInUrl on, which is what
// resolves the Google OAuth redirect into a session client-side with no
// dedicated /auth/callback route needed.
//
// Falls back to placeholder values rather than a bare `!` assertion:
// createClient() throws synchronously if given an empty/undefined URL, and
// since every page transitively imports this (via lib/api.ts), that throw
// would take down Next.js's build-time prerendering entirely -- including
// pages that have nothing to do with auth -- if the env vars aren't set
// yet. With placeholders, the app still builds/boots; only an actual
// sign-in attempt would fail (against a real network error, not a crash).
export const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL || "https://placeholder.supabase.co",
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || "placeholder-anon-key",
);
