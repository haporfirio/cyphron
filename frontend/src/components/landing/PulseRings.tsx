import { useEffect, useState } from "react";

interface PulseRingsProps {
  className?: string;
}

const PULSE_CSS = `
@keyframes cyphron-pulse-expand {
  0% {
    transform: translate(-50%, -50%) scale(0.3);
    opacity: 0.06;
  }
  100% {
    transform: translate(-50%, -50%) scale(1.5);
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .cyphron-pulse-ring { animation: none !important; display: none !important; }
}
`;

const PulseRings = ({ className }: PulseRingsProps) => {
  const [shouldRender, setShouldRender] = useState(false);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (mq.matches) return;

    const concurrency = navigator.hardwareConcurrency ?? 0;
    if (concurrency < 4) return;

    setShouldRender(true);

    const handler = (e: MediaQueryListEvent) => {
      if (e.matches) setShouldRender(false);
    };
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);

  useEffect(() => {
    const id = "cyphron-pulse-rings-styles";
    if (!document.getElementById(id)) {
      const style = document.createElement("style");
      style.id = id;
      style.textContent = PULSE_CSS;
      document.head.appendChild(style);
    }
  }, []);

  if (!shouldRender) return null;

  return (
    <div
      className={className}
      style={{
        position: "fixed",
        inset: 0,
        pointerEvents: "none",
        zIndex: 1,
        overflow: "hidden",
      }}
      aria-hidden="true"
    >
      {[0, 1, 2].map((i) => (
        <div
          key={i}
          className="cyphron-pulse-ring"
          style={{
            position: "absolute",
            top: "50%",
            left: "50%",
            width: "min(600px, 80vw)",
            height: "min(600px, 80vw)",
            borderRadius: "50%",
            border: "0.5px solid #00C853",
            opacity: 0,
            animation: `cyphron-pulse-expand 4s ease-out ${i * 1.3}s infinite`,
          }}
        />
      ))}
    </div>
  );
};

export default PulseRings;
