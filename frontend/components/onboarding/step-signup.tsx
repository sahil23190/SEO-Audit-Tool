import { AuthForm } from "@/components/auth/auth-form";
import { Card, CardContent } from "@/components/ui/card";

export function StepSignup({ onSuccess }: { onSuccess: () => void }) {
  return (
    <div className="animate-wizard-rise w-full max-w-md">
      <Card>
        <CardContent className="pt-6">
          <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-primary">Step 1</p>
          <h1 className="mb-2 text-xl font-bold">Create your account</h1>
          <p className="mb-6 text-sm text-foreground/60">
            Free to start, no card required. You&apos;ll get a full SEO audit in about a minute.
          </p>
          <AuthForm onSuccess={onSuccess} showHeading={false} />
        </CardContent>
      </Card>
    </div>
  );
}
