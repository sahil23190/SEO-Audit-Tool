import { AuthForm } from "@/components/auth/auth-form";
import { Card, CardContent } from "@/components/ui/card";

export function StepSignup({ onSuccess }: { onSuccess: () => void }) {
  return (
    <div className="animate-wizard-rise relative w-full max-w-md">
      <div
        aria-hidden
        className="absolute -inset-px -z-10 rounded-2xl bg-gradient-to-br from-primary/40 via-white/5 to-transparent opacity-60 blur-[2px]"
      />
      <Card className="border-white/10 bg-white/[0.03] shadow-[0_20px_60px_rgba(0,0,0,0.4)] backdrop-blur-sm">
        <CardContent className="pt-6">
          <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-primary">Step 1</p>
          <h1 className="mb-2 text-xl font-bold">Create your account</h1>
          <p className="mb-6 text-sm text-foreground/60">
            Free to start, no card required. You&apos;ll get a full SEO audit in about a minute.
          </p>
          <AuthForm onSuccess={onSuccess} showHeading={false} initialMode="sign-up" />
        </CardContent>
      </Card>
    </div>
  );
}
