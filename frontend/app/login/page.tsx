"use client";

import { Suspense, useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";

import { AuthForm } from "@/components/auth/auth-form";
import { ParticleNetworkBackground } from "@/components/landing/particle-network-background";
import { Card, CardContent } from "@/components/ui/card";
import { useAuth } from "@/lib/auth-context";

function LoginContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, loading } = useAuth();

  useEffect(() => {
    if (!loading && user) {
      router.replace("/audits");
    }
  }, [loading, user, router]);

  if (loading || user) {
    return null;
  }

  const initialMode = searchParams.get("mode") === "sign-up" ? "sign-up" : "sign-in";

  return (
    <main className="relative flex min-h-[calc(100vh-64px)] flex-col items-center justify-center gap-6 overflow-hidden px-4">
      <div aria-hidden className="pointer-events-none fixed inset-0 -z-10">
        <ParticleNetworkBackground />
        <div className="animate-float-slow absolute -top-32 left-1/4 h-72 w-72 rounded-full bg-primary/15 blur-3xl" />
        <div className="animate-float-slower absolute right-1/4 top-40 h-96 w-96 rounded-full bg-emerald-500/10 blur-3xl" />
      </div>

      <div className="animate-wizard-rise relative w-full max-w-md">
        <div
          aria-hidden
          className="absolute -inset-px -z-10 rounded-2xl bg-gradient-to-br from-primary/40 via-white/5 to-transparent opacity-60 blur-[2px]"
        />
        <Card className="border-white/10 bg-white/[0.03] shadow-[0_20px_60px_rgba(0,0,0,0.4)] backdrop-blur-sm">
          <CardContent className="pt-6">
            <AuthForm onSuccess={() => router.push("/audits")} initialMode={initialMode} />
          </CardContent>
        </Card>
      </div>
    </main>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={null}>
      <LoginContent />
    </Suspense>
  );
}
