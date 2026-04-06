import { useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router";
import { supabase } from "@/lib/supabase";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Loader2 } from "lucide-react";

export function ClientResetPasswordPage() {
  const [email, setEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSent, setIsSent] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();

    if (!email) return;

    setIsSubmitting(true);
    try {
      await supabase.auth.resetPasswordForEmail(email, {
        redirectTo: window.location.origin + "/update-password",
      });
    } catch {
      // Always show success message -- don't reveal if email exists
    } finally {
      setIsSent(true);
      setIsSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0A1024] px-4">
      <Card className="w-full max-w-[420px] bg-[#0c1228] border-[rgba(140,160,220,0.12)]">
        <CardHeader className="text-center pb-2">
          <CardTitle className="text-xl font-semibold text-white">
            Redefinir Senha
          </CardTitle>
          <p className="text-sm text-[#8fa3b8] mt-1">
            Informe seu email para receber o link de redefinicao
          </p>
        </CardHeader>
        <CardContent>
          {isSent ? (
            <div className="flex flex-col gap-4 text-center">
              <p className="text-sm text-green-400">
                Se o email estiver cadastrado, voce recebera um link para redefinir sua senha.
              </p>
              <Link
                to="/login"
                className="text-sm text-[#0066FF] hover:underline"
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
                  className="bg-[#0A1024] border-[rgba(140,160,220,0.15)] text-white placeholder:text-[#4a5568] focus-visible:border-[#0066FF]"
                />
              </div>

              <Button
                type="submit"
                disabled={isSubmitting}
                className="w-full bg-[#0066FF] text-white hover:bg-[#0066FF]/90 h-10 text-sm font-medium"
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
                className="text-sm text-[#0066FF] hover:underline text-center"
              >
                Voltar para o login
              </Link>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
