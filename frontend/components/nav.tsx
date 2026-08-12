import Link from "next/link";

import { NavAuth } from "@/components/nav-auth";

export function Nav() {
  return (
    <header className="border-b border-white/10 bg-[#0f172a]">
      <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-4">
        <Link href="/" className="flex items-center">
          {/* eslint-disable-next-line @next/next/no-img-element -- small local SVG, no optimization needed */}
          <img src="/logo.svg" alt="Sanddex" className="h-7 w-auto" />
        </Link>
        <NavAuth />
      </div>
    </header>
  );
}
