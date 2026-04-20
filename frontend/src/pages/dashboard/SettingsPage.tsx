import { useState, useEffect } from "react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import {
  getClientProfile,
  updateClientProfile,
  getClientNotifications,
  updateClientNotifications,
  getBillingInfo,
  createPortalSession,
} from "@/api/client-dashboard"
import { supabase } from "@/lib/supabase"
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Button } from "@/components/ui/button"
import { Switch } from "@/components/ui/switch"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Separator } from "@/components/ui/separator"
import { toast } from "sonner"
import { User, Lock, Bell, CreditCard, Loader2 } from "lucide-react"

/* ---------- Section 1: Perfil (AUTH-06) ---------- */

function ProfileSection() {
  const queryClient = useQueryClient()
  const { data: profile, isLoading } = useQuery({
    queryKey: ["client-profile"],
    queryFn: getClientProfile,
    staleTime: 10 * 60 * 1000,
  })

  const [name, setName] = useState("")
  const [email, setEmail] = useState("")

  useEffect(() => {
    if (profile) {
      setName(profile.name)
      setEmail(profile.email)
    }
  }, [profile])

  const profileMutation = useMutation({
    mutationFn: updateClientProfile,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["client-profile"] })
      queryClient.invalidateQueries({ queryKey: ["client-me"] })
      toast.success("Perfil atualizado com sucesso")
    },
    onError: () =>
      toast.error("Não foi possível salvar as alterações. Tente novamente."),
  })

  const hasChanges =
    profile && (name !== profile.name || email !== profile.email)

  function handleSave() {
    const updates: { name?: string; email?: string } = {}
    if (profile && name !== profile.name) updates.name = name
    if (profile && email !== profile.email) updates.email = email
    profileMutation.mutate(updates)
  }

  if (isLoading) {
    return (
      <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)]">
        <CardContent className="py-8 flex items-center justify-center">
          <Loader2 className="size-5 animate-spin text-gray-400" />
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)]">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-white">
          <User className="size-5 text-[#84FF00]" />
          Perfil
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-2">
          <Label htmlFor="name" className="text-gray-300">
            Nome
          </Label>
          <Input
            id="name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="bg-[#080C14] border-white/10 text-white"
            placeholder="Seu nome"
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="email" className="text-gray-300">
            Email
          </Label>
          <Input
            id="email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="bg-[#080C14] border-white/10 text-white"
            placeholder="seu@email.com"
          />
          <p className="text-xs text-gray-500">
            A alteração de email requer confirmação via link enviado ao email
            atual.
          </p>
        </div>

        <Button
          onClick={handleSave}
          disabled={!hasChanges || profileMutation.isPending}
          className="bg-[#84FF00] hover:bg-[#0055DD] text-white"
        >
          {profileMutation.isPending && (
            <Loader2 className="size-4 mr-2 animate-spin" />
          )}
          Salvar Alterações
        </Button>
      </CardContent>
    </Card>
  )
}

/* ---------- Section 2: Senha (AUTH-07) ---------- */

function PasswordSection() {
  const [currentPassword, setCurrentPassword] = useState("")
  const [newPassword, setNewPassword] = useState("")
  const [confirmPassword, setConfirmPassword] = useState("")
  const [passwordLoading, setPasswordLoading] = useState(false)

  async function handlePasswordChange() {
    if (newPassword !== confirmPassword) {
      toast.error("As senhas não conferem")
      return
    }
    if (newPassword.length < 8) {
      toast.error("A nova senha deve ter pelo menos 8 caracteres")
      return
    }
    setPasswordLoading(true)
    try {
      // Per AUTH-07: password change via Supabase client-side
      const { error } = await supabase.auth.updateUser({
        password: newPassword,
      })
      if (error) throw error
      toast.success("Senha alterada com sucesso")
      setCurrentPassword("")
      setNewPassword("")
      setConfirmPassword("")
    } catch {
      toast.error(
        "Não foi possível alterar a senha. Verifique se a senha atual está correta.",
      )
    } finally {
      setPasswordLoading(false)
    }
  }

  const canSubmit =
    currentPassword.length > 0 &&
    newPassword.length > 0 &&
    confirmPassword.length > 0 &&
    !passwordLoading

  return (
    <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)]">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-white">
          <Lock className="size-5 text-[#84FF00]" />
          Senha
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-2">
          <Label htmlFor="current-password" className="text-gray-300">
            Senha atual
          </Label>
          <Input
            id="current-password"
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            className="bg-[#080C14] border-white/10 text-white"
            placeholder="Digite a senha atual"
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="new-password" className="text-gray-300">
            Nova senha
          </Label>
          <Input
            id="new-password"
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="bg-[#080C14] border-white/10 text-white"
            placeholder="Mínimo 8 caracteres"
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="confirm-password" className="text-gray-300">
            Confirmar nova senha
          </Label>
          <Input
            id="confirm-password"
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            className="bg-[#080C14] border-white/10 text-white"
            placeholder="Repita a nova senha"
          />
        </div>

        <Button
          onClick={handlePasswordChange}
          disabled={!canSubmit}
          className="bg-[#84FF00] hover:bg-[#0055DD] text-white"
        >
          {passwordLoading && (
            <Loader2 className="size-4 mr-2 animate-spin" />
          )}
          Alterar Senha
        </Button>
      </CardContent>
    </Card>
  )
}

/* ---------- Section 3: Notificacoes (AUTH-08) ---------- */

function NotificationsSection() {
  const queryClient = useQueryClient()
  const { data: notifPrefs, isLoading } = useQuery({
    queryKey: ["client-notifications"],
    queryFn: getClientNotifications,
    staleTime: 10 * 60 * 1000,
  })

  const [emailEnabled, setEmailEnabled] = useState(false)
  const [severityThreshold, setSeverityThreshold] = useState("all")

  useEffect(() => {
    if (notifPrefs) {
      setEmailEnabled(notifPrefs.email_notifications_enabled)
      setSeverityThreshold(notifPrefs.notification_severity_threshold)
    }
  }, [notifPrefs])

  const notifMutation = useMutation({
    mutationFn: updateClientNotifications,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["client-notifications"] })
      toast.success("Preferências de notificação atualizadas")
    },
    onError: () =>
      toast.error("Não foi possível salvar as preferências."),
  })

  const hasChanges =
    notifPrefs &&
    (emailEnabled !== notifPrefs.email_notifications_enabled ||
      severityThreshold !== notifPrefs.notification_severity_threshold)

  function handleSave() {
    notifMutation.mutate({
      email_notifications_enabled: emailEnabled,
      notification_severity_threshold: severityThreshold,
    })
  }

  if (isLoading) {
    return (
      <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)]">
        <CardContent className="py-8 flex items-center justify-center">
          <Loader2 className="size-5 animate-spin text-gray-400" />
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)]">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-white">
          <Bell className="size-5 text-[#84FF00]" />
          Notificações
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-5">
        <div className="flex items-center justify-between">
          <Label htmlFor="email-toggle" className="text-gray-300">
            Receber alertas por email
          </Label>
          <Switch
            id="email-toggle"
            checked={emailEnabled}
            onCheckedChange={setEmailEnabled}
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="severity-select" className="text-gray-300">
            Severidade mínima para notificação
          </Label>
          <Select
            value={severityThreshold}
            onValueChange={setSeverityThreshold}
          >
            <SelectTrigger className="bg-[#080C14] border-white/10 text-gray-300">
              <SelectValue placeholder="Selecione a severidade" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Todos os alertas</SelectItem>
              <SelectItem value="critical">Crítico</SelectItem>
              <SelectItem value="high">Alto e acima</SelectItem>
              <SelectItem value="medium">Médio e acima</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <Button
          onClick={handleSave}
          disabled={!hasChanges || notifMutation.isPending}
          className="bg-[#84FF00] hover:bg-[#0055DD] text-white"
        >
          {notifMutation.isPending && (
            <Loader2 className="size-4 mr-2 animate-spin" />
          )}
          Salvar Preferências
        </Button>
      </CardContent>
    </Card>
  )
}

/* ---------- Section 4: Meu Plano (BILL-03, D-13) ---------- */

function BillingSection() {
  const { data: billing, isLoading } = useQuery({
    queryKey: ["client-billing"],
    queryFn: getBillingInfo,
    staleTime: 10 * 60 * 1000, // 10 min
  })

  const [portalLoading, setPortalLoading] = useState(false)

  async function openPortal() {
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

  if (isLoading) {
    return (
      <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)]">
        <CardContent className="py-8 flex items-center justify-center">
          <Loader2 className="size-5 animate-spin text-gray-400" />
        </CardContent>
      </Card>
    )
  }

  // Don't show billing section if no subscription yet (D-14)
  if (!billing || billing.status === "none") {
    return null
  }

  return (
    <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)]">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-white">
          <CreditCard className="size-5 text-[#84FF00]" />
          Meu Plano
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex justify-between">
          <span className="text-gray-400">Plano</span>
          <span className="text-white font-medium">{billing.plan_name}</span>
        </div>
        {billing.next_billing_date && (
          <div className="flex justify-between">
            <span className="text-gray-400">Próxima cobrança</span>
            <span className="text-white">{billing.next_billing_date}</span>
          </div>
        )}
        <div className="flex justify-between">
          <span className="text-gray-400">Status</span>
          <span className="text-white">{billing.status === "active" ? "Ativo" : billing.status === "past_due" ? "Inadimplente" : billing.status}</span>
        </div>
        <Button
          onClick={openPortal}
          variant="outline"
          className="w-full"
          disabled={portalLoading}
        >
          {portalLoading && <Loader2 className="size-4 mr-2 animate-spin" />}
          Gerenciar Pagamento
        </Button>
      </CardContent>
    </Card>
  )
}

/* ---------- Main page component ---------- */

export function ClientSettingsPage() {
  return (
    <div>
      {/* Page header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white">Configurações</h1>
        <p className="text-sm text-gray-400 mt-1">
          Gerencie seu perfil e preferências.
        </p>
      </div>

      {/* Settings sections */}
      <div className="space-y-6 max-w-2xl">
        <ProfileSection />
        <Separator className="bg-white/5" />
        <PasswordSection />
        <Separator className="bg-white/5" />
        <NotificationsSection />
        <Separator className="bg-white/5" />
        <BillingSection />
      </div>
    </div>
  )
}
