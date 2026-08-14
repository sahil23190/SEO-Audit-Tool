import Link from "next/link";

import { NavAuth } from "@/components/nav-auth";

export function Nav() {
  return (
    <header className="border-b border-white/10 bg-[#0f172a]">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4">
        <Link href="/" className="flex items-center">
          {/* eslint-disable-next-line @next/next/no-img-element -- small local image, no optimization needed */}
          <img src="/logo-new.webp" alt="Sanddex" className="h-10 w-auto" />
        </Link>
        <NavAuth />
      </div>
    </header>
  );
}
