import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { OtpInput } from "@/components/features/auth/OtpInput";
import { supabase } from "@/lib/supabase";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

/**
 * MfaChallengePage — subsequent-login MFA challenge.
 *
 * Per UI-SPEC §Flow B:
 *  - Default mode "totp": <OtpInput> auto-submits via supabase.auth.mfa.verify.
 *    Primary CTA "Entrar no painel"; secondary "Usar código de backup";
 *    muted link "Sair".
 *  - Backup mode: <Input> accepts XXXXX-XXXXX backup code; CTA "Entrar no painel";
 *    secondary "Voltar para código do app".
 *  - HTTP 429 from Supabase → full-card takeover with copy "Muitas tentativas."
 *    body "Aguarde 15 minutos antes de tentar de novo. Se precisar entrar com
 *    urgência, use um código de backup." CTA "Usar código de backup".
 *
 * Route: /admin/mfa/challenge (NOT in ProtectedRoute — user at AAL1).
 * After successful verify → navigate("/admin/metricas", { replace: true }).
 *
 * Strings are pt-BR verbatim per UI-SPEC §Copywriting Contract > Challenge.
 */

type ChallengeMode = "totp" | "backup";
type RateLimited = false | { until: Date };

export function MfaChallengePage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<ChallengeMode>("totp");
  const [otpValue, setOtpValue] = useState("");
  const [backupValue, setBackupValue] = useState("");
  const [otpError, setOtpError] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [rateLimited, setRateLimited] = useState<RateLimited>(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    document.title = "Confirme sua identidade · Cyphron";
  }, []);

  async function verifyCode(code: string) {
    if (!code) return;
    setIsSubmitting(true);
    setErrorMessage("");
    try {
      const { data: factors, error: fErr } = await supabase.auth.mfa.listFactors();
      if (fErr || !factors?.totp?.length) {
        setErrorMessage(
          "MFA indisponível. Contate o administrador — a verificação em duas etapas não está habilitada no servidor.",
        );
        return;
      }
      const factorId = factors.totp[0].id;

      const { data: chall, error: cErr } = await supabase.auth.mfa.challenge({ factorId });
      if (cErr) {
        const status = (cErr as { status?: number }).status;
        if (status === 429) {
          setRateLimited({ until: new Date(Date.now() + 15 * 60_000) });
          return;
        }
        setOtpError(true);
        setErrorMessage("Código inválido. Verifique seu app e tente novamente.");
        setTimeout(() => {
          setOtpValue("");
          setOtpError(false);
        }, 600);
        return;
      }
      if (!chall) {
        setErrorMessage("Erro ao conectar. Tente novamente.");
        return;
      }

      const { error: vErr } = await supabase.auth.mfa.verify({
        factorId,
        challengeId: chall.id,
        code,
      });
      if (vErr) {
        const status = (vErr as { status?: number }).status;
        if (status === 429) {
          setRateLimited({ until: new Date(Date.now() + 15 * 60_000) });
          return;
        }
        if (mode === "backup") {
          setErrorMessage(
            "Código de backup inválido. Cada código funciona apenas uma vez.",
          );
        } else {
          setOtpError(true);
          setErrorMessage("Código inválido. Verifique seu app e tente novamente.");
          setTimeout(() => {
            setOtpValue("");
            setOtpError(false);
          }, 600);
        }
        return;
      }
      navigate("/admin/metricas", { replace: true });
    } catch {
      setErrorMessage(
        "Não conseguimos falar com o servidor. Verifique sua conexão e tente de novo.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSignOut() {
    await supabase.auth.signOut();
    navigate("/admin/login", { replace: true });
  }

  // Rate-limit full-card takeover (UI-SPEC §Error States)
  if (rateLimited) {
    return (
      <div className="relative min-h-screen flex items-center justify-center overflow-hidden px-4">
        <div className="absolute inset-0 bg-[#080C14]" />
        <div
          className="absolute inset-0"
          style={{
            backgroundImage:
              "radial-gradient(circle at 50% 0%, rgba(0,102,255,0.08) 0%, transparent 60%)",
          }}
        />
        <div className="relative z-10 w-full max-w-[420px]">
          <div
            className="relative rounded-2xl p-8 pt-10"
            style={{
              background: "rgba(255,255,255,0.03)",
              border: "1px solid rgba(255,255,255,0.08)",
            }}
          >
            <div className="flex flex-col items-center mb-8">
              <img src={logoIcon} alt="Cyphron" className="h-10 w-10 mb-4" />
            </div>
            <h1
              className="text-[28px] font-semibold text-[#F8FAFC] text-center mb-3"
              style={{ fontFamily: "'Outfit', sans-serif", lineHeight: 1.2 }}
            >
              Muitas tentativas.
            </h1>
            <p className="text-base text-[#94A3B8] text-center mb-6">
              Aguarde 15 minutos antes de tentar de novo. Se precisar entrar com urgência, use um código de backup.
            </p>
            <Button
              type="button"
              onClick={() => {
                setRateLimited(false);
                setMode("backup");
                setErrorMessage("");
              }}
              className="relative w-full h-10 text-sm font-semibold tracking-wide rounded-lg bg-[#84FF00] text-white hover:bg-[#84FF00]/90 transition-all duration-200 shadow-[0_0_20px_-4px_rgba(132,255,0,0.4)] hover:shadow-[0_0_28px_-4px_rgba(132,255,0,0.55)]"
            >
              Usar código de backup
            </Button>
            <button
              type="button"
              onClick={handleSignOut}
              className="w-full mt-3 text-sm text-[#475569] hover:text-[#94A3B8] transition-colors text-center"
            >Sair</button>
          </div>
          <p className="text-center text-xs text-[#475569] mt-6">
            Plataforma restrita a operadores autorizados
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="relative min-h-screen flex items-center justify-center overflow-hidden px-4">
      <div className="absolute inset-0 bg-[#080C14]" />
      <div
        className="absolute inset-0"
        style={{
          backgroundImage:
            "radial-gradient(circle at 50% 0%, rgba(0,102,255,0.08) 0%, transparent 60%)",
        }}
      />

      <div className="relative z-10 w-full max-w-[420px]">
        <div
          className="relative rounded-2xl p-8 pt-10"
          style={{
            background: "rgba(255,255,255,0.03)",
            border: "1px solid rgba(255,255,255,0.08)",
          }}
        >
          <div className="flex flex-col items-center mb-8">
            <img src={logoIcon} alt="Cyphron" className="h-10 w-10 mb-4" />
          </div>

          {mode === "totp" ? (
            <>
              <h1
                className="text-[28px] font-semibold text-[#F8FAFC] text-center mb-3"
                style={{ fontFamily: "'Outfit', sans-serif", lineHeight: 1.2 }}
              >
                Confirme sua identidade
              </h1>
              <p className="text-base text-[#94A3B8] text-center mb-6">
                Digite o código do seu app autenticador.
              </p>

              <div className="mb-4">
                <OtpInput
                  value={otpValue}
                  onChange={setOtpValue}
                  onComplete={verifyCode}
                  error={otpError}
                  autoFocus
                  disabled={isSubmitting}
                />
              </div>

              {errorMessage && (
                <div
                  role="alert"
                  aria-live="polite"
                  className="flex items-center gap-2 rounded-lg px-3.5 py-2.5 text-sm mb-4"
                  style={{
                    background: "rgba(239,68,68,0.08)",
                    border: "1px solid rgba(239,68,68,0.15)",
                    color: "#FCA5A5",
                  }}
                >
                  <div className="size-1.5 rounded-full bg-red-500 shrink-0" />
                  {errorMessage}
                </div>
              )}

              <Button
                type="button"
                onClick={() => {
                  if (otpValue.length === 6) verifyCode(otpValue);
                }}
                disabled={isSubmitting || otpValue.length !== 6}
                className="relative w-full h-10 text-sm font-semibold tracking-wide rounded-lg bg-[#84FF00] text-white hover:bg-[#84FF00]/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-[0_0_20px_-4px_rgba(132,255,0,0.4)] hover:shadow-[0_0_28px_-4px_rgba(132,255,0,0.55)]"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="size-4 animate-spin" />
                    Verificando...
                  </>
                ) : (
                  "Entrar no painel"
                )}
              </Button>

              <button
                type="button"
                onClick={() => {
                  setMode("backup");
                  setErrorMessage("");
                  setOtpError(false);
                }}
                className="w-full mt-3 text-sm text-[#84FF00] hover:underline transition-colors text-center"
              >
                Usar código de backup
              </button>
              <button
                type="button"
                onClick={handleSignOut}
                className="w-full mt-2 text-sm text-[#475569] hover:text-[#94A3B8] transition-colors text-center"
              >Sair</button>
            </>
          ) : (
            <>
              <h1
                className="text-[28px] font-semibold text-[#F8FAFC] text-center mb-3"
                style={{ fontFamily: "'Outfit', sans-serif", lineHeight: 1.2 }}
              >
                Use um código de backup
              </h1>
              <p className="text-base text-[#94A3B8] text-center mb-6">
                Cada código funciona apenas uma vez. Após entrar, gere novos códigos nas configurações.
              </p>

              <Input
                value={backupValue}
                onChange={(e) => setBackupValue(e.target.value)}
                placeholder="XXXXX-XXXXX"
                className="mb-4 h-11 text-center font-mono text-[#F8FAFC] border-[rgba(140,160,220,0.07)] bg-[rgba(11,18,33,0.60)] focus-visible:border-[#84FF00] focus-visible:ring-[rgba(132,255,0,0.25)]"
                style={{ fontFamily: "'JetBrains Mono', monospace" }}
                aria-label="Código de backup"
                autoFocus
                disabled={isSubmitting}
              />

              {errorMessage && (
                <div
                  role="alert"
                  aria-live="polite"
                  className="flex items-center gap-2 rounded-lg px-3.5 py-2.5 text-sm mb-4"
                  style={{
                    background: "rgba(239,68,68,0.08)",
                    border: "1px solid rgba(239,68,68,0.15)",
                    color: "#FCA5A5",
                  }}
                >
                  <div className="size-1.5 rounded-full bg-red-500 shrink-0" />
                  {errorMessage}
                </div>
              )}

              <Button
                type="button"
                onClick={() => verifyCode(backupValue.trim())}
                disabled={isSubmitting || !backupValue.trim()}
                className="relative w-full h-10 text-sm font-semibold tracking-wide rounded-lg bg-[#84FF00] text-white hover:bg-[#84FF00]/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-[0_0_20px_-4px_rgba(132,255,0,0.4)] hover:shadow-[0_0_28px_-4px_rgba(132,255,0,0.55)]"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="size-4 animate-spin" />
                    Verificando...
                  </>
                ) : (
                  "Entrar no painel"
                )}
              </Button>

              <button
                type="button"
                onClick={() => {
                  setMode("totp");
                  setBackupValue("");
                  setErrorMessage("");
                }}
                className="w-full mt-3 text-sm text-[#84FF00] hover:underline transition-colors text-center"
              >
                Voltar para código do app
              </button>
              <button
                type="button"
                onClick={handleSignOut}
                className="w-full mt-2 text-sm text-[#475569] hover:text-[#94A3B8] transition-colors text-center"
              >Sair</button>
            </>
          )}
        </div>

        <p className="text-center text-xs text-[#475569] mt-6">
          Plataforma restrita a operadores autorizados
        </p>
      </div>
    </div>
  );
}
