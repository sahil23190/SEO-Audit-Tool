"use client";

import { AppShell } from "@/components/app-shell";
import { DashboardNavProvider } from "@/lib/dashboard-nav-context";

export default function AppGroupLayout({ children }: { children: React.ReactNode }) {
  return (
    <DashboardNavProvider>
      <AppShell>{children}</AppShell>
    </DashboardNavProvider>
  );
}
