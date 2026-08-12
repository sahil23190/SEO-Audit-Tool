"use client";

import { createContext, useContext, useMemo, useState } from "react";

export interface SectionNavItem {
  id: string;
  label: string;
}

interface DashboardNavContextValue {
  sections: SectionNavItem[];
  setSections: (sections: SectionNavItem[]) => void;
}

const DashboardNavContext = createContext<DashboardNavContextValue | null>(null);

export function DashboardNavProvider({ children }: { children: React.ReactNode }) {
  const [sections, setSections] = useState<SectionNavItem[]>([]);
  const value = useMemo(() => ({ sections, setSections }), [sections]);
  return <DashboardNavContext.Provider value={value}>{children}</DashboardNavContext.Provider>;
}

export function useDashboardNav(): DashboardNavContextValue {
  const ctx = useContext(DashboardNavContext);
  if (!ctx) throw new Error("useDashboardNav must be used within a DashboardNavProvider");
  return ctx;
}
