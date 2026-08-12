"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

import { AuthForm } from "@/components/auth/auth-form";
import { Card, CardContent } from "@/components/ui/card";
import { useAuth } from "@/lib/auth-context";

export default function LoginPage() {
  const router = useRouter();
  const { user, loading } = useAuth();

  useEffect(() => {
    if (!loading && user) {
      router.replace("/audits");
    }
  }, [loading, user, router]);

  if (loading || user) {
    return null;
  }

  return (
    <main className="flex min-h-[calc(100vh-56px)] flex-col items-center justify-center gap-6 px-4">
      <Card className="w-full max-w-md">
        <CardContent className="pt-6">
          <AuthForm onSuccess={() => router.push("/audits")} />
        </CardContent>
      </Card>
    </main>
  );
}
