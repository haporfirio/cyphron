import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate, Link } from "react-router";
import { useAuth } from "@/hooks/useAuth";
import { ApiError } from "@/lib/api-client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Loader2 } from "lucide-react";

export function LoginForm() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    if (!email) {
      setError("Email e obrigatorio.");
      return;
    }
    if (!password || password.length < 8) {
      setError("Senha deve ter no minimo 8 caracteres.");
      return;
    }

    setIsSubmitting(true);
    try {
      await login({ email, password });
      navigate("/", { replace: true });
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 401) {
          setError("Email ou senha incorretos.");
        } else if (err.status === 429) {
          setError("Muitas tentativas. Tente novamente em 15 minutos.");
        } else {
          setError("Erro ao conectar. Tente novamente.");
        }
      } else {
        setError("Erro ao conectar. Tente novamente.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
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

      <div className="flex flex-col gap-2">
        <Label htmlFor="password" className="text-text-primary">
          Senha
        </Label>
        <Input
          id="password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          minLength={8}
          autoComplete="current-password"
          className="bg-bg-primary border-border text-text-primary focus-visible:border-border-focus"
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
            Entrando...
          </>
        ) : (
          "Entrar"
        )}
      </Button>

      <Link
        to="/forgot-password"
        className="text-sm text-accent hover:underline text-center"
      >
        Esqueci minha senha
      </Link>
    </form>
  );
}
