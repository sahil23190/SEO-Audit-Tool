"use client";

import { Sidebar } from "@/components/sidebar";

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="mx-auto flex w-full max-w-[1600px] flex-col gap-4 px-4 py-6 lg:flex-row lg:gap-8 lg:px-8">
      <Sidebar />
      <main className="min-w-0 flex-1 pb-16">{children}</main>
    </div>
  );
}
