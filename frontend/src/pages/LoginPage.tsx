import { Navigate } from "react-router";
import { useAuth } from "@/hooks/useAuth";
import { LoginForm } from "@/components/features/auth/LoginForm";
import { Card, CardContent } from "@/components/ui/card";
import CyphronLogo from "@/assets/cyphron_logo/CyphronLogo.tsx";

export function LoginPage() {
  const { isAuthenticated, isLoading } = useAuth();

  if (!isLoading && isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-bg-primary px-4">
      <Card className="w-full max-w-[400px] bg-bg-card border-border" style={{ boxShadow: "0 20px 60px rgba(0,0,0,0.4)" }}>
        <CardContent className="pt-2">
          <div className="flex justify-center mb-6">
            <CyphronLogo variant="vertical" width={220} />
          </div>
          <LoginForm />
        </CardContent>
      </Card>
    </div>
  );
}
