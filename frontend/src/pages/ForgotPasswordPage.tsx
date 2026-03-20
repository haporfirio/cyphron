import { ForgotPasswordForm } from "@/components/features/auth/ForgotPasswordForm";
import { Card, CardContent } from "@/components/ui/card";

export function ForgotPasswordPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-bg-primary px-4">
      <Card className="w-full max-w-[400px] bg-bg-card border-border">
        <CardContent className="pt-2">
          <ForgotPasswordForm />
        </CardContent>
      </Card>
    </div>
  );
}
