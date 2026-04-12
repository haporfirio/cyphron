import { useState, useEffect } from "react";
import { useParams, Link } from "react-router";
import { toast } from "sonner";
import { User, Lock, Eye, EyeOff, Loader2, CheckCircle2, XCircle, Clock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { validateToken, activateAccount } from "@/api/invitations";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

type PageState = "loading" | "valid" | "expired" | "invalid" | "used" | "submitting" | "success" | "error";

export function ActivatePage() {
  const { token } = useParams<{ token: string }>();
  const [state, setState] = useState<PageState>("loading");
  const [email, setEmail] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [fieldError, setFieldError] = useState("");

  useEffect(() => {
    if (!token) {
      setState("invalid");
      return;
    }
    validateToken(token)
      .then((res) => {
        if (res.valid) {
          setEmail(res.email);
          setCompanyName(res.company_name);
          setState("valid");
        } else {
          const errorMap: Record<string, PageState> = {
            expired: "expired",
            used: "used",
          };
          setState(errorMap[res.error_state] || "invalid");
        }
      })
      .catch(() => setState("invalid"));
  }, [token]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setFieldError("");

    if (!name.trim()) {
      setFieldError("Nome é obrigatório.");
      return;
    }
    if (password.length < 8) {
      setFieldError("Senha deve ter no mínimo 8 caracteres.");
      return;
    }
    if (password !== confirmPassword) {
      setFieldError("As senhas não coincidem.");
      return;
    }

    setState("submitting");
    try {
      await activateAccount({ token: token!, password, name: name.trim() });
      setState("success");
      toast.success("Conta ativada com sucesso!");
    } catch (err) {
      setState("valid");
      setFieldError(err instanceof Error ? err.message : "Erro ao ativar conta.");
    }
  }

  const inputWrapperClass =
    "group flex items-center gap-3 rounded-lg border border-white/10 bg-white/5 px-3.5 " +
    "transition-all duration-200 " +
    "focus-within:border-[#00C853]/50 focus-within:bg-white/[0.07]";

  const inputClass =
    "flex-1 h-11 bg-transparent text-sm text-[#F8FAFC] placeholder:text-[#475569] " +
    "border-0 outline-none focus:ring-0 focus-visible:ring-0 focus-visible:outline-none";

  // Error states
  if (state === "loading") {
    return (
      <PageWrapper>
        <Card>
          <Loader2 className="size-8 text-[#00C853] animate-spin mx-auto" />
          <p className="text-sm text-[#94A3B8] text-center mt-4">Validando convite...</p>
        </Card>
      </PageWrapper>
    );
  }

  if (state === "expired") {
    return (
      <PageWrapper>
        <Card>
          <Clock className="size-12 text-amber-400 mx-auto" />
          <h1 className="text-2xl font-bold text-[#F8FAFC] text-center mt-4">Convite expirado</h1>
          <p className="text-sm text-[#94A3B8] text-center mt-2">
            Este link de ativação expirou. Solicite um novo convite ao seu consultor de segurança.
          </p>
          <Link to="/login" className="block text-sm text-[#00C853] hover:underline text-center mt-6">
            Ir para login
          </Link>
        </Card>
      </PageWrapper>
    );
  }

  if (state === "used") {
    return (
      <PageWrapper>
        <Card>
          <CheckCircle2 className="size-12 text-emerald-400 mx-auto" />
          <h1 className="text-2xl font-bold text-[#F8FAFC] text-center mt-4">Conta já ativada</h1>
          <p className="text-sm text-[#94A3B8] text-center mt-2">
            Esta conta já foi ativada. Faça login para acessar seu painel.
          </p>
          <Link to="/login" className="block text-sm text-[#00C853] hover:underline text-center mt-6">
            Ir para login
          </Link>
        </Card>
      </PageWrapper>
    );
  }

  if (state === "invalid") {
    return (
      <PageWrapper>
        <Card>
          <XCircle className="size-12 text-red-400 mx-auto" />
          <h1 className="text-2xl font-bold text-[#F8FAFC] text-center mt-4">Link inválido</h1>
          <p className="text-sm text-[#94A3B8] text-center mt-2">
            Este link de ativação não é válido. Verifique se copiou o link completo do email.
          </p>
          <Link to="/login" className="block text-sm text-[#00C853] hover:underline text-center mt-6">
            Ir para login
          </Link>
        </Card>
      </PageWrapper>
    );
  }

  if (state === "success") {
    return (
      <PageWrapper>
        <Card>
          <CheckCircle2 className="size-12 text-emerald-400 mx-auto" />
          <h1 className="text-2xl font-bold text-[#F8FAFC] text-center mt-4">Conta ativada!</h1>
          <p className="text-sm text-[#94A3B8] text-center mt-2">
            Sua conta foi ativada com sucesso. Você já pode acessar o painel de segurança da {companyName}.
          </p>
          <Link to="/login">
            <Button className="w-full mt-6 h-11 bg-[#00C853] text-white hover:bg-[#0052CC]">
              Ir para Login
            </Button>
          </Link>
        </Card>
      </PageWrapper>
    );
  }

  // Form state (valid or submitting)
  return (
    <PageWrapper>
      <Card>
        <div className="flex flex-col items-center mb-8">
          <img src={logoIcon} alt="Cyphron" className="h-10 w-10 mb-4" />
          <h1 className="text-2xl font-bold text-[#F8FAFC]">Ative sua conta</h1>
          <p className="text-sm text-[#94A3B8] text-center mt-2">
            Defina sua senha para acessar o painel de segurança da {companyName}.
          </p>
        </div>

        {/* Email display */}
        <div className="mb-5 rounded-lg bg-white/5 border border-white/10 px-3.5 py-2.5">
          <span className="text-xs text-[#475569]">Email</span>
          <p className="text-sm text-[#F8FAFC]">{email}</p>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          {/* Name */}
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-[#94A3B8] tracking-wide uppercase">Seu nome</label>
            <div className={inputWrapperClass}>
              <User className="size-4 text-[#475569] group-focus-within:text-[#00C853] transition-colors" />
              <input
                type="text"
                placeholder="Nome completo"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                className={inputClass}
              />
            </div>
          </div>

          {/* Password */}
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-[#94A3B8] tracking-wide uppercase">Senha</label>
            <div className={inputWrapperClass}>
              <Lock className="size-4 text-[#475569] group-focus-within:text-[#00C853] transition-colors" />
              <input
                type={showPassword ? "text" : "password"}
                placeholder="Mínimo 8 caracteres"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={8}
                className={inputClass}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="text-[#475569] hover:text-[#94A3B8] transition-colors p-0.5"
                tabIndex={-1}
              >
                {showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
              </button>
            </div>
          </div>

          {/* Confirm password */}
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-[#94A3B8] tracking-wide uppercase">Confirmar senha</label>
            <div className={inputWrapperClass}>
              <Lock className="size-4 text-[#475569] group-focus-within:text-[#00C853] transition-colors" />
              <input
                type={showPassword ? "text" : "password"}
                placeholder="Repita a senha"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                required
                minLength={8}
                className={inputClass}
              />
            </div>
          </div>

          {/* Error */}
          {fieldError && (
            <div className="flex items-center gap-2 rounded-lg px-3.5 py-2.5 text-sm bg-red-500/10 border border-red-500/20 text-red-300">
              <div className="size-1.5 rounded-full bg-red-500 shrink-0" />
              {fieldError}
            </div>
          )}

          {/* Submit */}
          <Button
            type="submit"
            disabled={state === "submitting"}
            className="w-full h-11 text-sm font-semibold bg-[#00C853] text-white hover:bg-[#0052CC] disabled:opacity-50"
          >
            {state === "submitting" ? (
              <>
                <Loader2 className="size-4 animate-spin mr-2" />
                Ativando...
              </>
            ) : (
              "Ativar Minha Conta"
            )}
          </Button>
        </form>

        <p className="text-xs text-[#475569] text-center mt-6">
          Ja ativou sua conta?{" "}
          <Link to="/login" className="text-[#00C853] hover:underline">Entrar</Link>
        </p>
      </Card>
    </PageWrapper>
  );
}

function PageWrapper({ children }: { children: React.ReactNode }) {
  return (
    <div className="relative min-h-screen flex items-center justify-center overflow-hidden px-4">
      <div className="absolute inset-0 bg-[#080C14]" />
      <div
        className="absolute inset-0"
        style={{
          backgroundImage: "radial-gradient(circle at 50% 0%, rgba(0,102,255,0.08) 0%, transparent 60%)",
        }}
      />
      <div className="relative z-10 w-full max-w-md">{children}</div>
    </div>
  );
}

function Card({ children }: { children: React.ReactNode }) {
  return (
    <div
      className="rounded-2xl p-8"
      style={{
        background: "rgba(255,255,255,0.03)",
        border: "1px solid rgba(255,255,255,0.08)",
      }}
    >
      {children}
    </div>
  );
}
