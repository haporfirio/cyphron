import { Outlet } from "react-router";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { Navbar } from "@/components/layout/Navbar";

export function AppShell() {
  return (
    <ProtectedRoute>
      <Navbar />
      <main className="pt-[48px] min-h-screen bg-bg-primary">
        <div className="mx-auto max-w-[1200px] px-6 py-6">
          <Outlet />
        </div>
      </main>
    </ProtectedRoute>
  );
}
