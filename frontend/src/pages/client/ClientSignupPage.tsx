import { useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate } from "react-router";
import { clientSignup } from "@/api/client-auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";

export function ClientSignupPage() {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    if (!name || !email || !companyName || !password) {
      setError("Todos os campos sao obrigatorios.");
      return;
    }

    if (password.length < 8) {
      setError("Senha deve ter no minimo 8 caracteres.");
      return;
    }

    setIsSubmitting(true);
    try {
      await clientSignup({ email, password, name, companyName });
      toast.success("Conta criada! Verifique seu email para ativar sua conta.");
      navigate("/login", { replace: true });
    } catch (err) {
      const message = err instanceof Error ? err.message : "Erro ao criar conta.";
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0A1024] px-4">
      <Card className="w-full max-w-[420px] bg-[#0c1228] border-[rgba(140,160,220,0.12)]">
        <CardHeader className="text-center pb-2">
          <CardTitle className="text-xl font-semibold text-white">
            Criar Conta
          </CardTitle>
          <p className="text-sm text-[#8fa3b8] mt-1">
            Preencha seus dados para criar sua conta
          </p>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <Label htmlFor="name" className="text-[#8fa3b8]">
                Nome completo
              </Label>
              <Input
                id="name"
                type="text"
                placeholder="Seu nome completo"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                autoComplete="name"
                className="bg-[#0A1024] border-[rgba(140,160,220,0.15)] text-white placeholder:text-[#4a5568] focus-visible:border-[#0066FF]"
              />
            </div>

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
              <Label htmlFor="company" className="text-[#8fa3b8]">
                Nome da empresa
              </Label>
              <Input
                id="company"
                type="text"
                placeholder="Sua empresa"
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                required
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
                minLength={8}
                autoComplete="new-password"
                className="bg-[#0A1024] border-[rgba(140,160,220,0.15)] text-white focus-visible:border-[#0066FF]"
              />
              <p className="text-xs text-[#4a5568]">Minimo 8 caracteres</p>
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
                  Criando...
                </>
              ) : (
                "Criar Conta"
              )}
            </Button>

            <p className="text-sm text-[#8fa3b8] text-center mt-2">
              Ja tem conta?{" "}
              <Link to="/login" className="text-[#0066FF] hover:underline">
                Entrar
              </Link>
            </p>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
