import { useState, useEffect } from "react";
import type { FormEvent } from "react";
import { useSearchParams, useNavigate, Link } from "react-router";
import * as authApi from "@/api/auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Loader2 } from "lucide-react";

export function ResetPasswordForm() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get("token") || "";

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [error, setError] = useState("");

  // Redirect to login after success
  useEffect(() => {
    if (!isSuccess) return;
    const timer = setTimeout(() => {
      navigate("/admin/login", { replace: true });
    }, 2000);
    return () => clearTimeout(timer);
  }, [isSuccess, navigate]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    if (!newPassword || newPassword.length < 8) {
      setError("Senha deve ter no mínimo 8 caracteres.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("As senhas não conferem.");
      return;
    }
    if (!token) {
      setError("Token de redefinição inválido.");
      return;
    }

    setIsSubmitting(true);
    try {
      await authApi.resetPassword(token, newPassword);
      setIsSuccess(true);
    } catch {
      setError("Token inválido ou expirado. Solicite um novo link.");
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isSuccess) {
    return (
      <div className="flex flex-col gap-4 text-center">
        <p className="text-status-ok text-sm">
          Senha alterada com sucesso. Redirecionando para login...
        </p>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
      <div className="text-center mb-2">
        <h2 className="text-xl font-semibold text-text-primary">Nova Senha</h2>
      </div>

      <div className="flex flex-col gap-2">
        <Label htmlFor="new-password" className="text-text-primary">
          Nova Senha
        </Label>
        <Input
          id="new-password"
          type="password"
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          required
          minLength={8}
          autoComplete="new-password"
          className="bg-bg-primary border-border text-text-primary focus-visible:border-border-focus"
        />
      </div>

      <div className="flex flex-col gap-2">
        <Label htmlFor="confirm-password" className="text-text-primary">
          Confirmar Senha
        </Label>
        <Input
          id="confirm-password"
          type="password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          required
          minLength={8}
          autoComplete="new-password"
          className="bg-bg-primary border-border text-text-primary focus-visible:border-border-focus"
        />
      </div>

      {error && <p className="text-sm text-status-crit">{error}</p>}

      <Button
        type="submit"
        disabled={isSubmitting}
        className="w-full bg-accent text-text-inverse hover:bg-accent/90 h-10 text-sm font-medium"
      >
        {isSubmitting ? (
          <>
            <Loader2 className="size-4 animate-spin" />
            Redefinindo...
          </>
        ) : (
          "Redefinir Senha"
        )}
      </Button>

      <Link
        to="/admin/login"
        className="text-sm text-accent hover:underline text-center"
      >
        Voltar para o login
      </Link>
    </form>
  );
}
