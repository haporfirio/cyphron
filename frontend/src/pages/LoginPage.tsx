import { Navigate } from "react-router";
import { useAuth } from "@/hooks/useAuth";
import { LoginForm } from "@/components/features/auth/LoginForm";
import LogoIcon from "@/assets/cyphron_logo/logo-icon.svg";

export function LoginPage() {
  const { isAuthenticated, isLoading } = useAuth();

  if (!isLoading && isAuthenticated) {
    return <Navigate to="/admin/dashboard" replace />;
  }

  return (
    <div className="relative min-h-screen flex items-center justify-center overflow-hidden px-4">
      {/* Background layers */}
      <div className="absolute inset-0 bg-[#020817]" />
      <div
        className="absolute inset-0"
        style={{
          backgroundImage:
            "radial-gradient(circle at 50% 0%, rgba(59,130,246,0.08) 0%, transparent 60%), " +
            "radial-gradient(circle at 80% 80%, rgba(59,130,246,0.04) 0%, transparent 40%)",
        }}
      />
      {/* Subtle grid */}
      <div
        className="absolute inset-0 opacity-[0.03]"
        style={{
          backgroundImage:
            "linear-gradient(rgba(148,163,184,0.5) 1px, transparent 1px), " +
            "linear-gradient(90deg, rgba(148,163,184,0.5) 1px, transparent 1px)",
          backgroundSize: "64px 64px",
        }}
      />

      {/* Floating orb — top */}
      <div
        className="absolute -top-32 left-1/2 -translate-x-1/2 w-[600px] h-[600px] rounded-full"
        style={{
          background: "radial-gradient(circle, rgba(59,130,246,0.12) 0%, transparent 70%)",
          filter: "blur(80px)",
        }}
      />

      {/* Card */}
      <div className="relative z-10 w-full max-w-[420px]">
        {/* Glass card */}
        <div
          className="relative rounded-2xl p-8 pt-10"
          style={{
            background: "linear-gradient(135deg, rgba(11,18,33,0.85) 0%, rgba(11,18,33,0.65) 100%)",
            backdropFilter: "blur(40px) saturate(1.4)",
            WebkitBackdropFilter: "blur(40px) saturate(1.4)",
            border: "1px solid rgba(59,130,246,0.12)",
            boxShadow:
              "0 0 0 1px rgba(255,255,255,0.03) inset, " +
              "0 32px 64px -16px rgba(0,0,0,0.6), " +
              "0 0 80px -20px rgba(59,130,246,0.15)",
          }}
        >
          {/* Top accent line */}
          <div
            className="absolute top-0 left-8 right-8 h-px"
            style={{
              background: "linear-gradient(90deg, transparent, rgba(59,130,246,0.5), transparent)",
            }}
          />

          {/* Logo */}
          <div className="flex flex-col items-center justify-center gap-6 mb-10">
            <div className="relative">
              <div className="absolute inset-0 bg-[#0066FF]/30 blur-[40px] rounded-full scale-[1.8]"></div>
              <img src={LogoIcon} alt="Cyphron" className="relative z-10 w-24 h-24" />
            </div>
            <div className="flex flex-col items-center text-center">
              <span className="font-heading text-4xl font-black tracking-[0.3em] text-white leading-none ml-4">
                CYPHRON
              </span>
              <span className="text-[11px] font-mono font-bold uppercase tracking-[0.4em] text-[#0066FF] mt-3 ml-3 opacity-90">
                Cybersecurity Platform
              </span>
            </div>
          </div>

          {/* Form */}
          <LoginForm />

          {/* Bottom accent */}
          <div
            className="absolute bottom-0 left-8 right-8 h-px"
            style={{
              background: "linear-gradient(90deg, transparent, rgba(59,130,246,0.15), transparent)",
            }}
          />
        </div>

        {/* Footer text */}
        <p className="text-center text-[11px] text-[#334155] mt-6 tracking-wide font-mono">
          Plataforma restrita a operadores autorizados
        </p>
      </div>
    </div>
  );
}
