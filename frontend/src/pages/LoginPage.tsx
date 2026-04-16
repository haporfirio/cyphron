import { Navigate } from "react-router";
import { useAuth } from "@/hooks/useAuth";
import { LoginForm } from "@/components/features/auth/LoginForm";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

export function LoginPage() {
  const { isAuthenticated, isLoading } = useAuth();

  if (!isLoading && isAuthenticated) {
    return <Navigate to="/admin/metricas" replace />;
  }

  return (
    <div className="relative min-h-screen flex items-center justify-center overflow-hidden px-4">
      {/* Background */}
      <div className="absolute inset-0 bg-[#080C14]" />
      <div
        className="absolute inset-0"
        style={{
          backgroundImage:
            "radial-gradient(circle at 50% 0%, rgba(0,102,255,0.08) 0%, transparent 60%)",
        }}
      />

      {/* Card */}
      <div className="relative z-10 w-full max-w-[420px]">
        <div
          className="relative rounded-2xl p-8 pt-10"
          style={{
            background: "rgba(255,255,255,0.03)",
            border: "1px solid rgba(255,255,255,0.08)",
          }}
        >
          {/* Logo */}
          <div className="flex flex-col items-center mb-10">
            <img src={logoIcon} alt="Cyphron" className="h-10 w-10 mb-4" />
            <span className="font-bold text-2xl text-[#F8FAFC]" style={{ fontFamily: "'Rajdhani', sans-serif" }}>
              Cyphron
            </span>
          </div>

          {/* Form */}
          <LoginForm />
        </div>

        {/* Footer text */}
        <p className="text-center text-xs text-[#475569] mt-6">
          Plataforma restrita a operadores autorizados
        </p>
      </div>
    </div>
  );
}
