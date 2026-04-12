import { useState } from "react"
import { ShieldOff, Loader2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { toast } from "sonner"
import { createPortalSession } from "@/api/client-dashboard"

export function SubscriptionInactivePage() {
  const [portalLoading, setPortalLoading] = useState(false)

  async function handleRegularize() {
    setPortalLoading(true)
    try {
      const res = await createPortalSession()
      window.location.href = res.portal_url
    } catch {
      toast.error("Erro ao comunicar com o Stripe. Tente novamente em alguns instantes.")
    } finally {
      setPortalLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#030712]">
      <div className="bg-[#0D1117] border border-white/5 p-8 rounded-xl text-center max-w-md mx-auto">
        <ShieldOff className="size-12 text-[#475569] mx-auto mb-4" />
        <h1 className="text-xl font-bold text-white mb-2">
          Sua assinatura está inativa
        </h1>
        <p className="text-sm text-gray-400 mb-6">
          O pagamento não foi confirmado dentro do prazo. Regularize sua
          situação para voltar a acessar o dashboard.
        </p>
        <Button
          onClick={handleRegularize}
          className="bg-[#00C853] hover:bg-[#00C853]/90 text-white w-full"
          disabled={portalLoading}
        >
          {portalLoading && <Loader2 className="size-4 mr-2 animate-spin" />}
          Regularizar Pagamento
        </Button>
        <p className="text-xs text-gray-500 mt-4">
          Precisa de ajuda? Entre em contato pelo WhatsApp.
        </p>
      </div>
    </div>
  )
}
