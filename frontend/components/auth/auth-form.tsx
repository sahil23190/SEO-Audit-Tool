"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/lib/auth-context";

/** Shared email/password + Google form used by both /login (direct sign-in)
 * and the onboarding wizard's sign-up step -- `onSuccess` fires once a real
 * session exists (sign-in, or sign-up that didn't need email confirmation);
 * the caller decides what "success" means (redirect vs. advance a step). */
export function AuthForm({
  onSuccess, showHeading = true, initialMode = "sign-in",
}: {
  onSuccess: () => void;
  showHeading?: boolean;
  initialMode?: "sign-in" | "sign-up";
}) {
  const { signInWithGoogle, signInWithPassword, signUp } = useAuth();

  const [mode, setMode] = useState<"sign-in" | "sign-up">(initialMode);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [checkEmail, setCheckEmail] = useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "sign-in") {
        const { error: signInError } = await signInWithPassword(email, password);
        if (signInError) {
          setError(signInError);
          return;
        }
        onSuccess();
      } else {
        const { error: signUpError, needsEmailConfirmation } = await signUp(email, password);
        if (signUpError) {
          setError(signUpError);
          return;
        }
        if (needsEmailConfirmation) {
          setCheckEmail(true);
        } else {
          onSuccess();
        }
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleGoogle() {
    setError(null);
    const { error: googleError } = await signInWithGoogle();
    if (googleError) setError(googleError);
  }

  if (checkEmail) {
    return (
      <p className="text-sm text-foreground/70">
        Check your email for a confirmation link, then sign in.
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      {showHeading && (
        <h2 className="text-lg font-semibold">{mode === "sign-in" ? "Sign in" : "Create your account"}</h2>
      )}

      <Button variant="outline" onClick={handleGoogle} className="group w-full gap-2 transition-all hover:border-white/40">
        <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" aria-hidden>
          <path fill="#4285F4" d="M23.52 12.27c0-.85-.08-1.67-.22-2.45H12v4.64h6.47a5.54 5.54 0 0 1-2.4 3.64v3h3.88c2.27-2.09 3.57-5.17 3.57-8.83Z" />
          <path fill="#34A853" d="M12 24c3.24 0 5.96-1.07 7.95-2.9l-3.88-3c-1.08.72-2.45 1.15-4.07 1.15-3.13 0-5.78-2.11-6.73-4.96H1.26v3.11A12 12 0 0 0 12 24Z" />
          <path fill="#FBBC05" d="M5.27 14.29a7.2 7.2 0 0 1 0-4.58V6.6H1.26a12 12 0 0 0 0 10.8l4.01-3.11Z" />
          <path fill="#EA4335" d="M12 4.75c1.76 0 3.35.61 4.6 1.8l3.44-3.44C17.95 1.19 15.24 0 12 0A12 12 0 0 0 1.26 6.6l4.01 3.11C6.22 6.86 8.87 4.75 12 4.75Z" />
        </svg>
        Continue with Google
      </Button>

      <div className="flex items-center gap-3 text-xs text-foreground/40">
        <div className="h-px flex-1 bg-white/10" />
        or
        <div className="h-px flex-1 bg-white/10" />
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col gap-3">
        <Input
          type="email"
          required
          placeholder="you@example.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <Input
          type="password"
          required
          minLength={6}
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <Button type="submit" disabled={submitting} className="w-full">
          {submitting ? "Please wait..." : mode === "sign-in" ? "Sign in" : "Sign up"}
        </Button>
        {error && <p className="text-sm text-red-400">{error}</p>}
      </form>

      <button
        type="button"
        className="text-sm text-foreground/50 hover:text-foreground/80"
        onClick={() => {
          setMode(mode === "sign-in" ? "sign-up" : "sign-in");
          setError(null);
        }}
      >
        {mode === "sign-in" ? "Don't have an account? Sign up" : "Already have an account? Sign in"}
      </button>
    </div>
  );
}
