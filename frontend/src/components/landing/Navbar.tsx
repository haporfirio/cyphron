import { Link } from "react-router";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

export function Navbar() {
  return (
    <nav className="fixed top-0 w-full z-50 bg-[#0A1024]/80 backdrop-blur-md border-b border-white/10">
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2">
          <img
            src={logoIcon}
            alt="Cyphron"
            className="h-8 w-8 rounded-lg"
          />
          <span className="font-heading font-bold text-xl text-[#F8FAFC]">
            Cyphron
          </span>
        </Link>
        <Link
          to="/login"
          className="text-sm text-[#94A3B8] hover:text-[#0066FF] transition-colors"
        >
          Entrar
        </Link>
      </div>
    </nav>
  );
}
