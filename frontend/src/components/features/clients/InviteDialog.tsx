import { useState } from "react";
import { toast } from "sonner";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { createInvitation } from "@/api/invitations";

interface InviteDialogProps {
  clientId: number;
  clientName: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function InviteDialog({ clientId, clientName, open, onOpenChange }: InviteDialogProps) {
  const [email, setEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  if (!open) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");

    if (!email.trim()) {
      setError("Email é obrigatório.");
      return;
    }

    setIsSubmitting(true);
    try {
      await createInvitation({ email: email.trim(), client_id: clientId });
      toast.success(`Convite enviado para ${email}`);
      setEmail("");
      onOpenChange(false);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Erro ao enviar convite.";
      if (msg.includes("pendente")) {
        setError("Ja existe um convite pendente para este email.");
      } else {
        setError(msg);
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/60" onClick={() => onOpenChange(false)} />

      {/* Dialog */}
      <div
        className="relative z-10 w-full max-w-md rounded-2xl p-6"
        style={{
          background: "#0F1729",
          border: "1px solid rgba(255,255,255,0.1)",
        }}
      >
        <h2 className="text-lg font-bold text-[#F8FAFC]">Convidar Cliente</h2>
        <p className="text-sm text-[#94A3B8] mt-1">
          Envie um convite por email para <span className="text-[#F8FAFC] font-medium">{clientName}</span> acessar seu painel.
        </p>

        <form onSubmit={handleSubmit} className="mt-5 flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-[#94A3B8] tracking-wide uppercase">
              Email do cliente
            </label>
            <input
              type="email"
              placeholder="email@empresa.com.br"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="h-11 rounded-lg border border-white/10 bg-white/5 px-3.5 text-sm text-[#F8FAFC] placeholder:text-[#475569] outline-none focus:border-[#00C853]/50 transition-colors"
            />
          </div>

          {error && (
            <div className="flex items-center gap-2 rounded-lg px-3.5 py-2.5 text-sm bg-red-500/10 border border-red-500/20 text-red-300">
              <div className="size-1.5 rounded-full bg-red-500 shrink-0" />
              {error}
            </div>
          )}

          <div className="flex justify-end gap-3 mt-2">
            <Button
              type="button"
              variant="ghost"
              onClick={() => onOpenChange(false)}
              className="text-[#94A3B8] hover:text-[#F8FAFC]"
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              disabled={isSubmitting}
              className="bg-[#00C853] text-white hover:bg-[#0052CC] disabled:opacity-50"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="size-4 animate-spin mr-2" />
                  Enviando...
                </>
              ) : (
                "Enviar Convite"
              )}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
