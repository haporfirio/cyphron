import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate } from "react-router";
import { supabase } from "@/lib/supabase";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Loader2 } from "lucide-react";

type Mode = "request" | "update";

export function ClientResetPasswordPage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<Mode>("request");
  const [initialized, setInitialized] = useState(false);

  // Detect whether the user arrived here via a recovery link.
  // Supabase JS SDK parses the URL hash (#access_token=...&type=recovery)
  // on page load and fires a PASSWORD_RECOVERY event when it establishes
  // the recovery session. We listen for it AND fall back to reading the
  // hash directly — otherwise a refresh on the recovery page would lose
  // the cue and send the user back to the "digite seu email" form.
  useEffect(() => {
    const hash = typeof window !== "undefined" ? window.location.hash : "";
    if (hash.includes("type=recovery") || hash.includes("access_token")) {
      setMode("update");
    }

    const { data: sub } = supabase.auth.onAuthStateChange((event) => {
      if (event === "PASSWORD_RECOVERY") {
        setMode("update");
      }
    });
    setInitialized(true);
    return () => {
      sub.subscription.unsubscribe();
    };
  }, []);

  if (!initialized) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#080C14] px-4">
        <Loader2 className="size-5 animate-spin text-[#84FF00]" />
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#080C14] px-4">
      <Card className="w-full max-w-[420px] bg-[#0c1228] border-[rgba(140,160,220,0.12)]">
        {mode === "update" ? (
          <UpdatePasswordForm onDone={() => navigate("/login", { replace: true })} />
        ) : (
          <RequestResetForm />
        )}
      </Card>
    </div>
  );
}

function RequestResetForm() {
  const [email, setEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSent, setIsSent] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!email) return;

    setIsSubmitting(true);
    try {
      await supabase.auth.resetPasswordForEmail(email, {
        redirectTo: window.location.origin + "/reset-password",
      });
    } catch {
      // Always show success — don't leak whether the email exists
    } finally {
      setIsSent(true);
      setIsSubmitting(false);
    }
  }

  return (
    <>
      <CardHeader className="text-center pb-2">
        <CardTitle className="text-xl font-semibold text-white">
          Redefinir Senha
        </CardTitle>
        <p className="text-sm text-[#8fa3b8] mt-1">
          Informe seu email para receber o link de redefinição
        </p>
      </CardHeader>
      <CardContent>
        {isSent ? (
          <div className="flex flex-col gap-4 text-center">
            <p className="text-sm text-green-400">
              Se o email estiver cadastrado, você receberá um link para
              redefinir sua senha.
            </p>
            <Link
              to="/login"
              className="text-sm text-[#84FF00] hover:underline"
            >
              Voltar para o login
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <Label htmlFor="email" className="text-[#8fa3b8]">
                Email
              </Label>
              <Input
                id="email"
                type="email"
                placeholder="seu@email.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="email"
                className="bg-[#080C14] border-[rgba(140,160,220,0.15)] text-white placeholder:text-[#4a5568] focus-visible:border-[#84FF00]"
              />
            </div>

            <Button
              type="submit"
              disabled={isSubmitting}
              className="w-full bg-[#84FF00] text-white hover:bg-[#84FF00]/90 h-10 text-sm font-medium"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="size-4 animate-spin" />
                  Enviando...
                </>
              ) : (
                "Enviar Link"
              )}
            </Button>

            <Link
              to="/login"
              className="text-sm text-[#84FF00] hover:underline text-center"
            >
              Voltar para o login
            </Link>
          </form>
        )}
      </CardContent>
    </>
  );
}

function UpdatePasswordForm({ onDone }: { onDone: () => void }) {
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);

  useEffect(() => {
    if (!isSuccess) return;
    const t = setTimeout(onDone, 2000);
    return () => clearTimeout(t);
  }, [isSuccess, onDone]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (password.length < 8) {
      setError("Senha deve ter no mínimo 8 caracteres.");
      return;
    }
    if (password !== confirm) {
      setError("As senhas não conferem.");
      return;
    }
    setIsSubmitting(true);
    try {
      const { error: updateErr } = await supabase.auth.updateUser({ password });
      if (updateErr) throw updateErr;
      await supabase.auth.signOut();
      setIsSuccess(true);
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Falha ao redefinir senha.";
      setError(msg);
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isSuccess) {
    return (
      <>
        <CardHeader className="text-center pb-2">
          <CardTitle className="text-xl font-semibold text-white">
            Senha atualizada
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-green-400 text-center">
            Redirecionando para o login...
          </p>
        </CardContent>
      </>
    );
  }

  return (
    <>
      <CardHeader className="text-center pb-2">
        <CardTitle className="text-xl font-semibold text-white">
          Definir nova senha
        </CardTitle>
        <p className="text-sm text-[#8fa3b8] mt-1">
          Escolha uma senha com pelo menos 8 caracteres.
        </p>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="new-password" className="text-[#8fa3b8]">
              Nova senha
            </Label>
            <Input
              id="new-password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={8}
              autoComplete="new-password"
              className="bg-[#080C14] border-[rgba(140,160,220,0.15)] text-white focus-visible:border-[#84FF00]"
            />
          </div>

          <div className="flex flex-col gap-2">
            <Label htmlFor="confirm-password" className="text-[#8fa3b8]">
              Confirmar senha
            </Label>
            <Input
              id="confirm-password"
              type="password"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              required
              minLength={8}
              autoComplete="new-password"
              className="bg-[#080C14] border-[rgba(140,160,220,0.15)] text-white focus-visible:border-[#84FF00]"
            />
          </div>

          {error && <p className="text-sm text-red-400">{error}</p>}

          <Button
            type="submit"
            disabled={isSubmitting}
            className="w-full bg-[#84FF00] text-white hover:bg-[#84FF00]/90 h-10 text-sm font-medium"
          >
            {isSubmitting ? (
              <>
                <Loader2 className="size-4 animate-spin" />
                Salvando...
              </>
            ) : (
              "Salvar nova senha"
            )}
          </Button>
        </form>
      </CardContent>
    </>
  );
}
