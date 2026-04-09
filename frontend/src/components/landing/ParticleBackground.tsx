import { useEffect, useMemo, useState } from "react";
import Particles, { initParticlesEngine } from "@tsparticles/react";
import { loadSlim } from "@tsparticles/slim";

interface ParticleBackgroundProps {
  className?: string;
  opacity?: number;
  id?: string;
}

const ParticleBackground = ({
  className,
  opacity = 1,
  id = "tsparticles-bg",
}: ParticleBackgroundProps) => {
  const [shouldRender, setShouldRender] = useState(false);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");

    if (mq.matches) return;

    const concurrency = navigator.hardwareConcurrency ?? 0;
    if (concurrency < 4) return;

    initParticlesEngine(async (engine) => {
      await loadSlim(engine);
    }).then(() => {
      setShouldRender(true);
    });

    const handler = (e: MediaQueryListEvent) => {
      if (e.matches) setShouldRender(false);
    };
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);

  const options = useMemo(
    () => ({
      fpsLimit: 30,
      background: {
        color: {
          value: "transparent",
        },
      },
      particles: {
        number: {
          value: 120,
          density: {
            enable: true,
            area: 700,
          },
        },
        color: {
          value: "#00C853",
        },
        opacity: {
          value: 0.25,
        },
        size: {
          value: { min: 0.3, max: 1.2 },
        },
        shape: {
          type: "circle",
        },
        links: {
          enable: true,
          distance: 65,
          color: "#00C853",
          opacity: 0.06,
          width: 0.3,
        },
        move: {
          enable: true,
          speed: 0.3,
          direction: "none" as const,
          random: false,
          straight: false,
          outModes: {
            default: "out" as const,
          },
        },
      },
      interactivity: {
        events: {
          onClick: { enable: false },
          onHover: { enable: false },
        },
      },
      detectRetina: true,
    }),
    []
  );

  if (!shouldRender) return null;

  return (
    <div
      className={className}
      style={{
        position: "absolute",
        inset: 0,
        pointerEvents: "none",
        zIndex: 1,
        opacity,
      }}
    >
      <Particles id={id} options={options} />
    </div>
  );
};

export default ParticleBackground;
