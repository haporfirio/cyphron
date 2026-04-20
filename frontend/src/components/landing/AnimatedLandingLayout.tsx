import { useEffect, useRef } from "react";
import { GradientMesh } from "./GradientMesh";

interface AnimatedLandingLayoutProps {
  children: React.ReactNode;
}

const AnimatedLandingLayout = ({ children }: AnimatedLandingLayoutProps) => {
  const cursorRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    function onMove(e: MouseEvent) {
      if (cursorRef.current) {
        cursorRef.current.style.background = `radial-gradient(350px circle at ${e.clientX}px ${e.clientY}px, rgba(132,255,0,0.04), transparent 60%)`;
      }
    }

    window.addEventListener("mousemove", onMove, { passive: true });
    return () => window.removeEventListener("mousemove", onMove);
  }, []);

  return (
    <div className="relative min-h-screen overflow-x-hidden">
      {/* Static gradient base */}
      <div
        className="fixed inset-0 pointer-events-none z-0"
        style={{
          background:
            "radial-gradient(ellipse 120% 80% at 50% 0%, #0A0A0F 0%, #060608 40%, #030304 100%)",
        }}
        aria-hidden="true"
      />

      {/* Vignette for depth */}
      <div
        className="fixed inset-0 pointer-events-none z-0"
        style={{
          background:
            "radial-gradient(ellipse 70% 60% at 50% 40%, transparent 0%, rgba(0,0,0,0.4) 100%)",
        }}
        aria-hidden="true"
      />

      {/* Gradient mesh — replaces particles */}
      <GradientMesh />

      {/* Cursor glow — subtle green lantern following mouse */}
      <div
        ref={cursorRef}
        className="fixed inset-0 pointer-events-none z-[2]"
        aria-hidden="true"
      />

      <div className="relative z-10">{children}</div>
    </div>
  );
};

export default AnimatedLandingLayout;
