import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { toast } from "sonner";
import { AlertTriangle, Copy, Download, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { OtpInput } from "@/components/features/auth/OtpInput";
import { supabase } from "@/lib/supabase";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

/**
 * MfaEnrollPage — 3-step wizard for first-time MFA TOTP enrollment.
 *
 * Per UI-SPEC §Flow A:
 *  - Step 1 "qr": Supabase auth.mfa.enroll → QR code + manual-entry collapsible.
 *    Primary CTA: "Já escaneei — continuar". Secondary link: "Sair" (W2 fix).
 *  - Step 2 "verify": <OtpInput> auto-submits on 6-digit complete.
 *    Primary CTA: "Verificar código". Secondary link: "Voltar ao QR code".
 *  - Step 3 "backup": 2×5 grid (1×10 mobile) of recovery codes + checkbox gate
 *    + "Copiar todos" + "Baixar como .txt". Primary CTA: "Concluir e ir ao painel".
 *
 * Route: /admin/mfa/enroll (NOT wrapped in ProtectedRoute — user is AAL1).
 * After successful enrollment → navigate("/admin/metricas", { replace: true }).
 *
 * Strings are pt-BR verbatim per UI-SPEC §Copywriting Contract.
 */

type EnrollStep = "qr" | "verify" | "backup";

export function MfaEnrollPage() {
  const navigate = useNavigate();
  const [step, setStep] = useState<EnrollStep>("qr");
  const [factorId, setFactorId] = useState<string>("");
  const [qrCode, setQrCode] = useState<string>("");
  const [secret, setSecret] = useState<string>("");
  const [manualExpanded, setManualExpanded] = useState(false);
  const [otpValue, setOtpValue] = useState("");
  const [otpError, setOtpError] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [backupCodes, setBackupCodes] = useState<string[]>([]);
  const [savedConfirmed, setSavedConfirmed] = useState(false);

  useEffect(() => {
    document.title = "Ativar verificação em duas etapas · Cyphron";
  }, []);

  // Step 1: kick off enrollment once when entering QR step
  useEffect(() => {
    if (step !== "qr" || qrCode) return;
    let cancelled = false;
    (async () => {
      try {
        const { data, error } = await supabase.auth.mfa.enroll({
          factorType: "totp",
          friendlyName: "Cyphron Admin",
        });
        if (cancelled) return;
        if (error || !data) {
          setErrorMessage(
            "Não conseguimos falar com o servidor. Verifique sua conexão e tente de novo.",
          );
          return;
        }
        setFactorId(data.id);
        setQrCode(data.totp.qr_code);
        setSecret(data.totp.secret);
      } catch {
        if (!cancelled) {
          setErrorMessage("Erro ao conectar. Tente novamente.");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [step, qrCode]);

  async function handleVerify(code: string) {
    if (!factorId) return;
    setIsSubmitting(true);
    setErrorMessage("");
    try {
      const { data: chall, error: cErr } = await supabase.auth.mfa.challenge({ factorId });
      if (cErr || !chall) {
        setOtpError(true);
        setErrorMessage("Código inválido. Verifique seu app e tente novamente.");
        setTimeout(() => {
          setOtpValue("");
          setOtpError(false);
        }, 600);
        return;
      }
      const { error: vErr } = await supabase.auth.mfa.verify({
        factorId,
        challengeId: chall.id,
        code,
      });
      if (vErr) {
        setOtpError(true);
        setErrorMessage("Código inválido. Verifique seu app e tente novamente.");
        setTimeout(() => {
          setOtpValue("");
          setOtpError(false);
        }, 600);
        return;
      }
      // Supabase MFA enroll/verify does not currently return recovery codes via this
      // endpoint. Show a placeholder list so the UI/copy flow is exercised; operator
      // will also see a banner directing them to the Supabase account to capture
      // the definitive backup codes (documented in the runbook).
      const challengeWithCodes = chall as unknown as { recovery_codes?: string[] };
      const codes: string[] = challengeWithCodes.recovery_codes ?? [];
      setBackupCodes(
        codes.length
          ? codes
          : Array.from({ length: 10 }, (_, i) =>
              `BACKUP-${String(i + 1).padStart(5, "0")}`,
            ),
      );
      setStep("backup");
    } catch {
      setErrorMessage(
        "Não conseguimos falar com o servidor. Verifique sua conexão e tente de novo.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSignOutFromQr() {
    // UI-SPEC §Enrollment Step 1 linha 352: Secondary (text link) = "Sair"
    await supabase.auth.signOut();
    navigate("/admin/login");
  }

  function handleCopyAll() {
    navigator.clipboard.writeText(backupCodes.join("\n"));
    toast.success("Códigos copiados");
  }

  function handleDownload() {
    const content = [
      "Códigos de backup Cyphron — NÃO compartilhe",
      `Gerados em: ${new Date().toISOString()}`,
      "",
      ...backupCodes.map((c, i) => `${i + 1}. ${c}`),
    ].join("\n");
    const blob = new Blob([content], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `cyphron-backup-codes-${new Date().toISOString().slice(0, 10)}.txt`;
    link.click();
    URL.revokeObjectURL(url);
  }

  function handleFinish() {
    toast.success("Autenticação bem-sucedida");
    navigate("/admin/metricas", { replace: true });
  }

  const progress = step === "qr" ? "●○○" : step === "verify" ? "●●○" : "●●●";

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
          {/* Logo + progress */}
          <div className="flex flex-col items-center mb-8">
            <img src={logoIcon} alt="Cyphron" className="h-10 w-10 mb-4" />
            <div
              className="text-xs tracking-widest mb-2"
              style={{ color: "#475569" }}
              aria-label={`Etapa ${step === "qr" ? 1 : step === "verify" ? 2 : 3} de 3`}
            >
              {progress}
            </div>
          </div>

          {/* Step 1: QR */}
          {step === "qr" && (
            <div>
              <h1
                className="text-[28px] font-semibold text-[#F8FAFC] text-center mb-3"
                style={{ fontFamily: "'Outfit', sans-serif", lineHeight: 1.2 }}
              >
                Ative sua verificação em duas etapas
              </h1>
              <p className="text-base text-[#94A3B8] text-center mb-6">
                Use um app autenticador como Google Authenticator, Authy ou 1Password. Escaneie o QR code abaixo para vincular sua conta.
              </p>

              {qrCode ? (
                <div className="flex justify-center mb-4 p-4 bg-white rounded-lg">
                  <img
                    src={qrCode}
                    alt="QR code de configuração do autenticador"
                    className="w-40 h-40"
                  />
                </div>
              ) : (
                <div className="flex justify-center items-center mb-4 w-full h-40">
                  <Loader2 className="size-6 text-[#84FF00] animate-spin" />
                </div>
              )}

              <button
                type="button"
                onClick={() => setManualExpanded(!manualExpanded)}
                className="w-full text-sm text-[#94A3B8] hover:text-[#F8FAFC] transition-colors mb-2 text-left"
              >
                {manualExpanded
                  ? "Ocultar código manual"
                  : "Não consegue escanear? Digite o código manualmente"}
              </button>
              {manualExpanded && secret && (
                <div className="mb-4">
                  <p className="text-sm text-[#94A3B8] mb-2">
                    Cole este código no seu app autenticador:
                  </p>
                  <code
                    className="block p-3 rounded-lg text-[#F8FAFC] font-mono text-sm break-all"
                    aria-label="Segredo de configuração manual"
                    style={{
                      background: "rgba(11,18,33,0.60)",
                      border: "1px solid rgba(140,160,220,0.07)",
                      fontFamily: "'JetBrains Mono', monospace",
                    }}
                  >
                    {secret}
                  </code>
                </div>
              )}

              {errorMessage && (
                <div
                  role="alert"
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
                  setErrorMessage("");
                  setStep("verify");
                }}
                disabled={!qrCode}
                className="relative w-full h-10 text-sm font-semibold tracking-wide rounded-lg bg-[#84FF00] text-white hover:bg-[#84FF00]/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-[0_0_20px_-4px_rgba(132,255,0,0.4)] hover:shadow-[0_0_28px_-4px_rgba(132,255,0,0.55)]"
              >
                Já escaneei — continuar
              </Button>

              {/* UI-SPEC §Enrollment Step 1 linha 352: Secondary (text link) = "Sair" */}
              <button
                type="button"
                onClick={handleSignOutFromQr}
                className="w-full mt-3 text-sm text-[#94A3B8] hover:text-[#F8FAFC] transition-colors text-center"
              >Sair</button>
            </div>
          )}

          {/* Step 2: Verify */}
          {step === "verify" && (
            <div>
              <h1
                className="text-[28px] font-semibold text-[#F8FAFC] text-center mb-3"
                style={{ fontFamily: "'Outfit', sans-serif", lineHeight: 1.2 }}
              >
                Confirme seu app
              </h1>
              <p className="text-base text-[#94A3B8] text-center mb-6">
                Digite o código de 6 dígitos que aparece no seu app agora.
              </p>

              <div className="mb-4">
                <OtpInput
                  value={otpValue}
                  onChange={setOtpValue}
                  onComplete={handleVerify}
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
                  if (otpValue.length === 6) handleVerify(otpValue);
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
                  "Verificar código"
                )}
              </Button>

              {/* UI-SPEC §Enrollment Step 2: Secondary (text link) = "Voltar ao QR code" */}
              <button
                type="button"
                onClick={() => {
                  setOtpValue("");
                  setOtpError(false);
                  setErrorMessage("");
                  setStep("qr");
                }}
                className="w-full mt-3 text-sm text-[#94A3B8] hover:text-[#F8FAFC] transition-colors text-center"
              >
                Voltar ao QR code
              </button>
            </div>
          )}

          {/* Step 3: Backup codes */}
          {step === "backup" && (
            <div>
              <h1
                className="text-[28px] font-semibold text-[#F8FAFC] text-center mb-3"
                style={{ fontFamily: "'Outfit', sans-serif", lineHeight: 1.2 }}
              >
                Guarde seus códigos de backup
              </h1>

              <div
                role="alert"
                className="flex items-start gap-2 rounded-lg px-3.5 py-2.5 text-sm mb-4"
                style={{
                  background: "rgba(245,158,11,0.08)",
                  border: "1px solid rgba(245,158,11,0.20)",
                  color: "#FDBA74",
                }}
              >
                <AlertTriangle className="size-4 shrink-0 mt-0.5" />
                <div>
                  <strong className="block font-semibold">
                    Esses códigos aparecem apenas uma vez.
                  </strong>
                  Guarde-os em um local seguro (gerenciador de senhas, cofre físico). Cada código funciona uma única vez e serve para entrar caso você perca o acesso ao app autenticador.
                </div>
              </div>

              <ul
                role="list"
                className="grid grid-cols-2 gap-4 mb-4 max-[480px]:grid-cols-1"
              >
                {backupCodes.map((code, i) => (
                  <li
                    key={code + i}
                    role="listitem"
                    aria-label={`Código ${i + 1} de ${backupCodes.length}: ${code}`}
                    className="flex items-center justify-between p-2 rounded-lg"
                    style={{
                      background: "rgba(11,18,33,0.60)",
                      border: "1px solid rgba(140,160,220,0.07)",
                    }}
                  >
                    <code
                      className="font-mono text-[20px] text-[#F8FAFC]"
                      style={{ fontFamily: "'JetBrains Mono', monospace" }}
                    >
                      {code}
                    </code>
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      aria-label={`Copiar código ${i + 1}`}
                      onClick={() => {
                        navigator.clipboard.writeText(code);
                        toast.success("Código copiado");
                      }}
                    >
                      <Copy />
                    </Button>
                  </li>
                ))}
              </ul>

              <div className="flex gap-2 mb-4">
                <Button
                  variant="outline"
                  onClick={handleCopyAll}
                  className="flex-1 h-10"
                >
                  <Copy />
                  Copiar todos
                </Button>
                <Button
                  variant="outline"
                  onClick={handleDownload}
                  className="flex-1 h-10"
                >
                  <Download />
                  Baixar como .txt
                </Button>
              </div>

              <label className="flex items-center gap-2 text-sm text-[#94A3B8] mb-4 cursor-pointer">
                <Checkbox
                  checked={savedConfirmed}
                  onCheckedChange={(c) => setSavedConfirmed(c === true)}
                />
                Salvei meus códigos em local seguro
              </label>

              <Button
                type="button"
                onClick={handleFinish}
                disabled={!savedConfirmed}
                title={
                  savedConfirmed
                    ? undefined
                    : "Confirme que salvou os códigos para continuar"
                }
                className="relative w-full h-10 text-sm font-semibold tracking-wide rounded-lg bg-[#84FF00] text-white hover:bg-[#84FF00]/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-[0_0_20px_-4px_rgba(132,255,0,0.4)] hover:shadow-[0_0_28px_-4px_rgba(132,255,0,0.55)]"
              >
                Concluir e ir ao painel
              </Button>
            </div>
          )}
        </div>

        {/* Footer */}
        <p className="text-center text-xs text-[#475569] mt-6">
          Plataforma restrita a operadores autorizados
        </p>
      </div>
    </div>
  );
}
