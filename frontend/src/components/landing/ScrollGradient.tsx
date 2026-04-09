import { useEffect, useState } from "react";
import { type MotionValue, motion, useTransform } from "framer-motion";

interface ScrollGradientProps {
  className?: string;
  scrollYProgress: MotionValue<number>;
}

const AMBIENT_CSS = `
@keyframes cyphron-gradient-ambient {
  0% { background-position: 0% 0%; background-size: 200% 200%; }
  25% { background-position: 50% 100%; background-size: 220% 220%; }
  50% { background-position: 100% 50%; background-size: 200% 200%; }
  75% { background-position: 20% 80%; background-size: 210% 210%; }
  100% { background-position: 0% 0%; background-size: 200% 200%; }
}

@media (prefers-reduced-motion: reduce) {
  .cyphron-gradient-base { animation: none !important; }
}
`;

const LAYER_STYLE: React.CSSProperties = {
  position: "fixed",
  inset: 0,
  zIndex: 0,
  pointerEvents: "none",
};

const ScrollGradient = ({ className, scrollYProgress }: ScrollGradientProps) => {
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(false);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setPrefersReducedMotion(mq.matches);
    const handler = (e: MediaQueryListEvent) =>
      setPrefersReducedMotion(e.matches);
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);

  useEffect(() => {
    const id = "cyphron-scroll-gradient-styles";
    if (!document.getElementById(id)) {
      const style = document.createElement("style");
      style.id = id;
      style.textContent = AMBIENT_CSS;
      document.head.appendChild(style);
    }
  }, []);

  const greenOpacity = useTransform(
    scrollYProgress,
    [0, 0.6, 0.85, 1],
    [0, 0, 0.7, 1]
  );

  if (prefersReducedMotion) {
    return (
      <div
        className={className}
        style={{
          ...LAYER_STYLE,
          background:
            "radial-gradient(ellipse 120% 80% at 50% 0%, #0A0A0F 0%, #060608 40%, #030304 100%)",
        }}
        aria-hidden="true"
      />
    );
  }

  return (
    <>
      {/* Layer 1: Dark base — always visible, ambient animation */}
      <div
        className={`cyphron-gradient-base${className ? ` ${className}` : ""}`}
        style={{
          ...LAYER_STYLE,
          background:
            "radial-gradient(ellipse 120% 80% at 50% 0%, #0A0A0F 0%, #060608 40%, #030304 100%)",
          animation: "cyphron-gradient-ambient 10s ease-in-out infinite",
        }}
        aria-hidden="true"
      />

      {/* Vignette — darkens edges for depth */}
      <div
        style={{
          ...LAYER_STYLE,
          background:
            "radial-gradient(ellipse 70% 60% at 50% 40%, transparent 0%, rgba(0,0,0,0.4) 100%)",
        }}
        aria-hidden="true"
      />

      {/* Layer 2: Green tint — fades in at CTA section for conversion impact */}
      <motion.div
        style={{
          ...LAYER_STYLE,
          background:
            "radial-gradient(ellipse 100% 70% at 50% 60%, rgba(0,200,83,0.14) 0%, rgba(0,200,83,0.04) 50%, transparent 100%)",
          opacity: greenOpacity,
        }}
        aria-hidden="true"
      />
    </>
  );
};

export default ScrollGradient;
