"use client";

import { useEffect, useState } from "react";

/** Highlights whichever `#id`-bearing section is currently nearest the top
 * of the viewport, via a single IntersectionObserver (no scroll polling).
 * Anchor navigation itself is handled by plain `<a href="#id">` + CSS
 * `scroll-behavior: smooth` -- this hook only tracks which one is active. */
export function useScrollSpy(ids: string[]): string | null {
  const [activeId, setActiveId] = useState<string | null>(null);
  // Effect dependency: `ids` is rebuilt as a new array every render (it's
  // `sections.map(s => s.id)` at the call site), which previously made this
  // effect tear down and recreate the observer on every render -- a stable
  // string key avoids that churn.
  const idsKey = ids.join("|");

  useEffect(() => {
    if (ids.length === 0) {
      setActiveId(null);
      return;
    }

    const elements = ids.map((id) => document.getElementById(id)).filter((el): el is HTMLElement => el !== null);
    if (elements.length === 0) return;

    // IntersectionObserver callbacks only report entries whose state
    // *changed* since the last callback, not every currently-observed
    // element -- picking straight from that batch (e.g. entries[0]) selects
    // an arbitrary element rather than the true topmost visible one. This
    // matters a lot here because SectionCards sit in a grid: several ids
    // (e.g. Technical/On-Page/Content SEO in the same row) share the same
    // vertical scroll position and become intersecting together, so a
    // delta-only approach can get stuck on whichever one fired first and
    // never hand off to the others as you scroll through that row. Instead,
    // this tracks every currently-intersecting id's top offset and
    // recomputes the topmost one from that full picture on every callback.
    const intersecting = new Map<string, number>();

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            intersecting.set(entry.target.id, entry.boundingClientRect.top);
          } else {
            intersecting.delete(entry.target.id);
          }
        }
        if (intersecting.size === 0) return;
        const topmost = [...intersecting.entries()].sort((a, b) => a[1] - b[1])[0][0];
        setActiveId(topmost);
      },
      { rootMargin: "-72px 0px -70% 0px", threshold: 0 },
    );

    for (const el of elements) observer.observe(el);

    // Edge case the observer's rootMargin band can miss: a short last
    // section (e.g. the Roadmap panel) may never enter the top-of-viewport
    // trigger zone if the page simply runs out of room to scroll further --
    // there's no more content below it to push it up into that band. Once
    // the page is scrolled to (near) its bottom, force-activate the last id
    // directly rather than leaving whatever was previously active stuck.
    const lastId = ids[ids.length - 1];
    function handleScrollEnd() {
      const scrolledToBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;
      if (scrolledToBottom) setActiveId(lastId);
    }
    window.addEventListener("scroll", handleScrollEnd, { passive: true });
    handleScrollEnd();

    return () => {
      observer.disconnect();
      window.removeEventListener("scroll", handleScrollEnd);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- idsKey is the intentional dependency, not ids
  }, [idsKey]);

  return activeId;
}
