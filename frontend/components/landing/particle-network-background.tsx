"use client";

import { useEffect, useRef } from "react";

interface Particle {
  x: number;
  y: number;
  vx: number;
  vy: number;
}

const PARTICLE_COUNT = 90;
const LINK_DISTANCE = 130;
const DOT_RGB = "56, 189, 248"; // sky-400, matches the --primary hue used everywhere else
const SPEED = 0.45;
// Slowed rather than fully frozen under prefers-reduced-motion -- this is
// a low-intensity decorative background, not the kind of large-scale
// motion that preference exists to suppress, so it keeps a faint drift
// instead of stopping outright.
const REDUCED_MOTION_FACTOR = 0.15;

/** Animated constellation-style background -- drifting dots with thin
 * lines drawn between nearby ones, redrawn every frame on canvas. No
 * animation library; ~90 particles keeps the O(n^2) link check trivial. */
export function ParticleNetworkBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;

    const speedFactor = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? REDUCED_MOTION_FACTOR : 1;
    let width = 0;
    let height = 0;
    let particles: Particle[] = [];
    let frameId = 0;

    function resize() {
      const parent = canvas!.parentElement;
      width = parent?.clientWidth ?? window.innerWidth;
      height = parent?.clientHeight ?? window.innerHeight;
      const dpr = window.devicePixelRatio || 1;
      canvas!.width = width * dpr;
      canvas!.height = height * dpr;
      canvas!.style.width = `${width}px`;
      canvas!.style.height = `${height}px`;
      ctx!.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function seed() {
      particles = Array.from({ length: PARTICLE_COUNT }, () => ({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * SPEED,
        vy: (Math.random() - 0.5) * SPEED,
      }));
    }

    function draw() {
      ctx!.clearRect(0, 0, width, height);

      for (const p of particles) {
        p.x += p.vx * speedFactor;
        p.y += p.vy * speedFactor;
        if (p.x < 0 || p.x > width) p.vx *= -1;
        if (p.y < 0 || p.y > height) p.vy *= -1;
        p.x = Math.max(0, Math.min(width, p.x));
        p.y = Math.max(0, Math.min(height, p.y));
      }

      for (let i = 0; i < particles.length; i++) {
        for (let j = i + 1; j < particles.length; j++) {
          const a = particles[i];
          const b = particles[j];
          const dist = Math.hypot(a.x - b.x, a.y - b.y);
          if (dist < LINK_DISTANCE) {
            ctx!.strokeStyle = `rgba(${DOT_RGB}, ${(1 - dist / LINK_DISTANCE) * 0.35})`;
            ctx!.lineWidth = 1;
            ctx!.beginPath();
            ctx!.moveTo(a.x, a.y);
            ctx!.lineTo(b.x, b.y);
            ctx!.stroke();
          }
        }
      }

      for (const p of particles) {
        ctx!.fillStyle = `rgba(${DOT_RGB}, 0.8)`;
        ctx!.beginPath();
        ctx!.arc(p.x, p.y, 1.6, 0, Math.PI * 2);
        ctx!.fill();
      }

      frameId = requestAnimationFrame(draw);
    }

    function handleResize() {
      resize();
      seed();
    }

    // Pause the rAF loop entirely on a hidden tab -- there's no visible
    // canvas to update, so this just burns battery/CPU for nothing.
    function handleVisibility() {
      if (document.hidden) {
        if (frameId) cancelAnimationFrame(frameId);
        frameId = 0;
      } else if (!frameId) {
        draw();
      }
    }

    resize();
    seed();
    draw();
    window.addEventListener("resize", handleResize);
    document.addEventListener("visibilitychange", handleVisibility);

    return () => {
      window.removeEventListener("resize", handleResize);
      document.removeEventListener("visibilitychange", handleVisibility);
      if (frameId) cancelAnimationFrame(frameId);
    };
  }, []);

  return <canvas ref={canvasRef} aria-hidden className="pointer-events-none absolute inset-0 -z-10 h-full w-full" />;
}
