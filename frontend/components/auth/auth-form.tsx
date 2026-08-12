"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/lib/auth-context";

/** Shared email/password + Google form used by both /login (direct sign-in)
 * and the onboarding wizard's sign-up step -- `onSuccess` fires once a real
 * session exists (sign-in, or sign-up that didn't need email confirmation);
 * the caller decides what "success" means (redirect vs. advance a step). */
export function AuthForm({ onSuccess, showHeading = true }: { onSuccess: () => void; showHeading?: boolean }) {
  const { signInWithGoogle, signInWithPassword, signUp } = useAuth();

  const [mode, setMode] = useState<"sign-in" | "sign-up">("sign-in");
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

      <Button variant="outline" onClick={handleGoogle} className="w-full">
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
