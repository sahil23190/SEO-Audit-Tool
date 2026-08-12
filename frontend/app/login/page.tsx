"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/lib/auth-context";

export default function LoginPage() {
  const router = useRouter();
  const { user, loading, signInWithGoogle, signInWithPassword, signUp } = useAuth();

  const [mode, setMode] = useState<"sign-in" | "sign-up">("sign-in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [checkEmail, setCheckEmail] = useState(false);

  useEffect(() => {
    if (!loading && user) {
      router.replace("/audits");
    }
  }, [loading, user, router]);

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
        router.push("/audits");
      } else {
        const { error: signUpError, needsEmailConfirmation } = await signUp(email, password);
        if (signUpError) {
          setError(signUpError);
          return;
        }
        if (needsEmailConfirmation) {
          setCheckEmail(true);
        } else {
          router.push("/audits");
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

  if (loading || user) {
    return null;
  }

  return (
    <main className="flex min-h-[calc(100vh-56px)] flex-col items-center justify-center gap-6 px-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>{mode === "sign-in" ? "Sign in" : "Create an account"}</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {checkEmail ? (
            <p className="text-sm text-foreground/70">
              Check your email for a confirmation link, then sign in.
            </p>
          ) : (
            <>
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
                  {submitting
                    ? "Please wait..."
                    : mode === "sign-in" ? "Sign in" : "Sign up"}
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
                {mode === "sign-in"
                  ? "Don't have an account? Sign up"
                  : "Already have an account? Sign in"}
              </button>
            </>
          )}
        </CardContent>
      </Card>
    </main>
  );
}
