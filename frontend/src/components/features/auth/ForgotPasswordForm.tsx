import { useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router";
import * as authApi from "@/api/auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Loader2 } from "lucide-react";

export function ForgotPasswordForm() {
  const [email, setEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSent, setIsSent] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    if (!email) {
      setError("Email e obrigatorio.");
      return;
    }

    setIsSubmitting(true);
    try {
      await authApi.forgotPassword(email);
      setIsSent(true);
    } catch {
      setError("Erro ao conectar. Tente novamente.");
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isSent) {
    return (
      <div className="flex flex-col gap-4 text-center">
        <p className="text-status-ok text-sm">
          Link enviado! Verifique sua caixa de entrada.
        </p>
        <Link
          to="/admin/login"
          className="text-sm text-accent hover:underline"
        >
          Voltar para o login
        </Link>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
      <div className="text-center mb-2">
        <h2 className="text-xl font-semibold text-text-primary">
          Recuperar Senha
        </h2>
        <p className="text-sm text-text-muted mt-2">
          Informe seu email cadastrado. Enviaremos um link para redefinir sua
          senha.
        </p>
      </div>

      <div className="flex flex-col gap-2">
        <Label htmlFor="email" className="text-text-primary">
          Email
        </Label>
        <Input
          id="email"
          type="email"
          placeholder="operador@exemplo.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          autoComplete="email"
          className="bg-bg-primary border-border text-text-primary placeholder:text-text-muted focus-visible:border-border-focus"
        />
      </div>

      {error && (
        <p className="text-sm text-status-crit">{error}</p>
      )}

      <Button
        type="submit"
        disabled={isSubmitting}
        className="w-full bg-accent text-text-inverse hover:bg-accent/90 h-10 text-sm font-medium"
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
        to="/admin/login"
        className="text-sm text-accent hover:underline text-center"
      >
        Voltar para o login
      </Link>
    </form>
  );
}
