import React, { Suspense } from "react";
import { motion, useScroll, useTransform } from "framer-motion";
import ScrollGradient from "./ScrollGradient";
import PulseRings from "./PulseRings";

const ParticleBackground = React.lazy(() => import("./ParticleBackground"));

interface AnimatedLandingLayoutProps {
  children: React.ReactNode;
}

const AnimatedLandingLayout = ({ children }: AnimatedLandingLayoutProps) => {
  const { scrollYProgress } = useScroll();

  const particleOpacity = useTransform(
    scrollYProgress,
    [0, 0.25, 0.5, 0.85],
    [1, 0.3, 0.5, 1]
  );

  return (
    <div className="relative min-h-screen overflow-x-hidden">
      <ScrollGradient scrollYProgress={scrollYProgress} />

      <motion.div
        style={{
          position: "fixed",
          inset: 0,
          pointerEvents: "none",
          opacity: particleOpacity,
        }}
      >
        <Suspense fallback={null}>
          <ParticleBackground />
        </Suspense>
      </motion.div>

      <PulseRings />

      <div className="relative z-10">{children}</div>
    </div>
  );
};

export default AnimatedLandingLayout;
