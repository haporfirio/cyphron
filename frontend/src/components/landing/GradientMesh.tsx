/**
 * Scroll-reactive gradient mesh background.
 * Blobs transition from green (security active) at the top
 * to deep navy (trust / professionalism) at the bottom.
 *
 * Zero React re-renders — updates via refs + rAF for 60fps.
 */

import { useEffect, useRef } from "react";

type RGBA = [number, number, number, number];

interface Blob {
  size: string;
  x: string;
  y: string;
  from: RGBA;
  to: RGBA;
  /** Parallax drift in px: [dx, dy] applied over full scroll */
  drift: [number, number];
}

const BLOBS: Blob[] = [
  {
    size: "60vmax", x: "15%", y: "8%",
    from: [0, 200, 83, 0.13],
    to:   [0, 45, 130, 0.10],
    drift: [30, -20],
  },
  {
    size: "50vmax", x: "80%", y: "20%",
    from: [0, 175, 100, 0.08],
    to:   [0, 55, 150, 0.07],
    drift: [-25, 35],
  },
  {
    size: "65vmax", x: "55%", y: "50%",
    from: [0, 150, 80, 0.09],
    to:   [8, 20, 55, 0.08],
    drift: [-15, -25],
  },
  {
    size: "55vmax", x: "10%", y: "65%",
    from: [0, 160, 115, 0.07],
    to:   [0, 30, 90, 0.06],
    drift: [40, 15],
  },
  {
    size: "45vmax", x: "50%", y: "88%",
    from: [0, 120, 200, 0.07],
    to:   [0, 55, 160, 0.06],
    drift: [-20, -30],
  },
];

function toRGBA(from: RGBA, to: RGBA, t: number): string {
  const r = Math.round(from[0] + (to[0] - from[0]) * t);
  const g = Math.round(from[1] + (to[1] - from[1]) * t);
  const b = Math.round(from[2] + (to[2] - from[2]) * t);
  const a = +(from[3] + (to[3] - from[3]) * t).toFixed(3);
  return `rgba(${r},${g},${b},${a})`;
}

export function GradientMesh() {
  const refs = useRef<(HTMLDivElement | null)[]>([]);

  useEffect(() => {
    let ticking = false;

    function update() {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      const t = max > 0 ? Math.min(window.scrollY / max, 1) : 0;

      for (let i = 0; i < BLOBS.length; i++) {
        const el = refs.current[i];
        if (!el) continue;
        const blob = BLOBS[i];
        const color = toRGBA(blob.from, blob.to, t);
        const dx = blob.drift[0] * t;
        const dy = blob.drift[1] * t;
        el.style.background = `radial-gradient(circle, ${color} 0%, transparent 65%)`;
        el.style.transform = `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px))`;
      }
      ticking = false;
    }

    function onScroll() {
      if (!ticking) {
        requestAnimationFrame(update);
        ticking = true;
      }
    }

    window.addEventListener("scroll", onScroll, { passive: true });
    update(); // initial paint
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <div
      className="fixed inset-0 pointer-events-none z-[1] overflow-hidden"
      aria-hidden="true"
    >
      {BLOBS.map((blob, i) => (
        <div
          key={i}
          ref={(el) => { refs.current[i] = el; }}
          className="absolute rounded-full will-change-[background,transform]"
          style={{
            width: blob.size,
            height: blob.size,
            left: blob.x,
            top: blob.y,
            background: `radial-gradient(circle, rgba(${blob.from.join(",")}) 0%, transparent 65%)`,
            transform: "translate(-50%, -50%)",
          }}
        />
      ))}
    </div>
  );
}
