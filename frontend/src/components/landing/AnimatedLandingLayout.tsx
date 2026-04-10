import { GradientMesh } from "./GradientMesh";

interface AnimatedLandingLayoutProps {
  children: React.ReactNode;
}

const AnimatedLandingLayout = ({ children }: AnimatedLandingLayoutProps) => {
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

      <div className="relative z-10">{children}</div>
    </div>
  );
};

export default AnimatedLandingLayout;
