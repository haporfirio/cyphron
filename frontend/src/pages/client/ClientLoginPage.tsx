import { useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate } from "react-router";
import { supabase } from "@/lib/supabase";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";

export function ClientLoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    if (!email || !password) {
      setError("Email e senha sao obrigatorios.");
      return;
    }

    setIsSubmitting(true);
    try {
      const { error: authError } = await supabase.auth.signInWithPassword({
        email,
        password,
      });

      if (authError) {
        if (authError.message.includes("Email not confirmed")) {
          setError("Email nao verificado. Verifique sua caixa de entrada.");
        } else {
          setError("Email ou senha invalidos.");
        }
        return;
      }

      toast.success("Login realizado com sucesso!");
      navigate("/dashboard", { replace: true });
    } catch {
      setError("Erro ao conectar. Tente novamente.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0A1024] px-4">
      <Card className="w-full max-w-[420px] bg-[#0c1228] border-[rgba(140,160,220,0.12)]">
        <CardHeader className="text-center pb-2">
          <CardTitle className="text-xl font-semibold text-white">
            Acessar Dashboard
          </CardTitle>
          <p className="text-sm text-[#8fa3b8] mt-1">
            Entre com suas credenciais de cliente
          </p>
        </CardHeader>
        <CardContent>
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
                className="bg-[#0A1024] border-[rgba(140,160,220,0.15)] text-white placeholder:text-[#4a5568] focus-visible:border-[#0066FF]"
              />
            </div>

            <div className="flex flex-col gap-2">
              <Label htmlFor="password" className="text-[#8fa3b8]">
                Senha
              </Label>
              <Input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                autoComplete="current-password"
                className="bg-[#0A1024] border-[rgba(140,160,220,0.15)] text-white focus-visible:border-[#0066FF]"
              />
            </div>

            {error && <p className="text-sm text-red-400">{error}</p>}

            <Button
              type="submit"
              disabled={isSubmitting}
              className="w-full bg-[#0066FF] text-white hover:bg-[#0066FF]/90 h-10 text-sm font-medium"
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

            <div className="flex flex-col items-center gap-2 mt-2">
              <Link
                to="/reset-password"
                className="text-sm text-[#0066FF] hover:underline"
              >
                Esqueceu sua senha?
              </Link>
              <p className="text-sm text-[#8fa3b8]">
                Nao tem conta?{" "}
                <Link to="/signup" className="text-[#0066FF] hover:underline">
                  Criar conta
                </Link>
              </p>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
