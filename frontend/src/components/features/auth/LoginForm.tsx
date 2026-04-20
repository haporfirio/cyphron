import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate, Link } from "react-router";
import { supabase } from "@/lib/supabase";
import { Button } from "@/components/ui/button";
import { Loader2, Mail, Lock, Eye, EyeOff } from "lucide-react";

/**
 * Admin login form (Phase 18 Plan 18-07 Task 4 — D-07).
 *
 * Uses Supabase Auth directly (signInWithPassword). After password
 * verification, inspects the session's authenticator assurance level
 * + enrolled factors to route to the correct next step:
 *
 *   - currentLevel === "aal2"  → /admin/metricas (already MFA-verified)
 *   - has TOTP factor enrolled → /admin/mfa/challenge (verify code)
 *   - no factor enrolled       → /admin/mfa/enroll (first-time setup)
 *
 * Backend POST /api/auth/login (legacy bcrypt) is no longer called.
 */
export function LoginForm() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    if (!email) {
      setError("Email é obrigatório.");
      return;
    }
    if (!password || password.length < 8) {
      setError("Senha deve ter no mínimo 8 caracteres.");
      return;
    }

    setIsSubmitting(true);
    try {
      const { data, error: authError } = await supabase.auth.signInWithPassword({
        email,
        password,
      });

      if (authError) {
        if (authError.status === 429) {
          setError("Muitas tentativas. Tente de novo em 15 minutos.");
        } else {
          setError("Email ou senha inválidos.");
        }
        return;
      }

      if (!data.session) {
        setError("Sessão não pôde ser criada. Tente novamente.");
        return;
      }

      // Decide next step based on AAL + enrolled factors.
      const { data: aal } = await supabase.auth.mfa.getAuthenticatorAssuranceLevel();
      const { data: factors } = await supabase.auth.mfa.listFactors();
      const hasTotpFactor = !!factors && factors.totp.length > 0;

      if (aal?.currentLevel === "aal2") {
        navigate("/admin/metricas", { replace: true });
      } else if (hasTotpFactor) {
        navigate("/admin/mfa/challenge", { replace: true });
      } else {
        navigate("/admin/mfa/enroll", { replace: true });
      }
    } catch {
      setError("Erro ao conectar. Tente novamente.");
    } finally {
      setIsSubmitting(false);
    }
  }

  const inputWrapperClass =
    "group flex items-center gap-3 rounded-lg border border-[#1E293B] bg-[#030712]/60 px-3.5 " +
    "transition-all duration-200 " +
    "focus-within:border-[#84FF00]/50 focus-within:bg-[#030712]/80 " +
    "focus-within:shadow-[0_0_0_3px_rgba(132,255,0,0.08)]";

  const inputClass =
    "flex-1 h-11 bg-transparent text-sm text-[#F8FAFC] placeholder:text-[#475569] " +
    "border-0 outline-none focus:ring-0 focus-visible:ring-0 focus-visible:outline-none";

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-5">
      {/* Email */}
      <div className="flex flex-col gap-1.5">
        <label htmlFor="email" className="text-xs font-medium text-[#94A3B8] tracking-wide uppercase">
          Email
        </label>
        <div className={inputWrapperClass}>
          <Mail className="size-4 text-[#475569] transition-colors group-focus-within:text-[#84FF00]" />
          <input
            id="email"
            type="email"
            placeholder="operador@exemplo.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="email"
            className={inputClass}
          />
        </div>
      </div>

      {/* Password */}
      <div className="flex flex-col gap-1.5">
        <label htmlFor="password" className="text-xs font-medium text-[#94A3B8] tracking-wide uppercase">
          Senha
        </label>
        <div className={inputWrapperClass}>
          <Lock className="size-4 text-[#475569] transition-colors group-focus-within:text-[#84FF00]" />
          <input
            id="password"
            type={showPassword ? "text" : "password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={8}
            autoComplete="current-password"
            className={inputClass}
          />
          <button
            type="button"
            onClick={() => setShowPassword(!showPassword)}
            className="text-[#475569] hover:text-[#94A3B8] transition-colors p-0.5"
            tabIndex={-1}
            aria-label={showPassword ? "Ocultar senha" : "Mostrar senha"}
          >
            {showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
          </button>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div
          className="flex items-center gap-2 rounded-lg px-3.5 py-2.5 text-sm"
          style={{
            background: "rgba(239,68,68,0.08)",
            border: "1px solid rgba(239,68,68,0.15)",
            color: "#FCA5A5",
          }}
        >
          <div className="size-1.5 rounded-full bg-[#EF4444] shrink-0" />
          {error}
        </div>
      )}

      {/* Submit */}
      <Button
        type="submit"
        disabled={isSubmitting}
        className="relative w-full h-11 text-sm font-semibold tracking-wide rounded-lg
                   bg-[#84FF00] text-white
                   hover:bg-[#84FF00]/90
                   disabled:opacity-50 disabled:cursor-not-allowed
                   transition-all duration-200
                   shadow-[0_0_20px_-4px_rgba(132,255,0,0.4)]
                   hover:shadow-[0_0_28px_-4px_rgba(132,255,0,0.55)]"
      >
        {isSubmitting ? (
          <>
            <Loader2 className="size-4 animate-spin" />
            Entrando...
          </>
        ) : (
          "Entrar"
        )}
      </Button>

      {/* Forgot password */}
      <Link
        to="/forgot-password"
        className="text-xs text-[#475569] hover:text-[#94A3B8] transition-colors text-center"
      >
        Esqueci minha senha
      </Link>
    </form>
  );
}
