import { Navigate } from "react-router";
import { useAuthStore } from "@/stores/authStore";
import { LoginForm } from "@/components/features/auth/LoginForm";
import { Card, CardContent } from "@/components/ui/card";

export function LoginPage() {
  const { isAuthenticated, isLoading } = useAuthStore();

  if (!isLoading && isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-bg-primary px-4">
      <Card className="w-full max-w-[400px] bg-bg-card border-border">
        <CardContent className="pt-2">
          <div className="text-center mb-6">
            <h1 className="text-[28px] font-semibold text-text-primary leading-[1.2]">
              Cyphron
            </h1>
            <p className="text-sm text-text-muted mt-1">
              Monitoramento de Seguranca
            </p>
          </div>
          <LoginForm />
        </CardContent>
      </Card>
    </div>
  );
}
