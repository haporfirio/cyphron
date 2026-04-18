import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { supabase } from "@/lib/supabase";
import { LoginForm } from "@/components/features/auth/LoginForm";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

/**
 * Admin login page (Phase 18 Plan 18-07 Task 4 — D-07).
 *
 * On mount, checks for an existing Supabase session. If one exists AND
 * its current AAL is "aal2", redirects straight to /admin/metricas
 * (skip the login form). Anything weaker falls through to render the
 * <LoginForm /> so the user can re-authenticate / step up via MFA.
 *
 * No longer talks to backend POST /api/auth/login or GET /api/auth/me.
 */
export function LoginPage() {
  const navigate = useNavigate();
  const [isCheckingSession, setIsCheckingSession] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const { data } = await supabase.auth.getSession();
        if (!cancelled && data.session) {
          const { data: aal } =
            await supabase.auth.mfa.getAuthenticatorAssuranceLevel();
          if (!cancelled && aal?.currentLevel === "aal2") {
            navigate("/admin/metricas", { replace: true });
            return;
          }
        }
      } finally {
        if (!cancelled) setIsCheckingSession(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [navigate]);

  if (isCheckingSession) {
    return (
      <div className="relative min-h-screen flex items-center justify-center overflow-hidden px-4 bg-[#080C14]">
        <div className="text-sm text-[#475569]">Carregando...</div>
      </div>
    );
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
