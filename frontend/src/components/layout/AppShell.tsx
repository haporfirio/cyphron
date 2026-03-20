import { Outlet } from "react-router";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { Navbar } from "@/components/layout/Navbar";

export function AppShell() {
  return (
    <ProtectedRoute>
      <Navbar />
      <main className="pt-[56px] min-h-screen bg-bg-primary">
        <div className="mx-auto max-w-[1200px] px-8 py-8">
          <Outlet />
        </div>
      </main>
    </ProtectedRoute>
  );
}
