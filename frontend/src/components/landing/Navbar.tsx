import { Link } from "react-router";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

export function Navbar() {
  return (
    <nav className="fixed top-0 w-full z-50 bg-[#0A0A0F]/80 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 group">
          <div className="relative">
            {/* Glow hover na logo */}
            <div className="absolute inset-0 bg-[#00C853] rounded-lg blur-md opacity-0 group-hover:opacity-30 transition-all duration-500 scale-75 group-hover:scale-110" />
            <img
              src={logoIcon}
              alt="Cyphron"
              className="h-8 w-8 rounded-lg relative z-10 transition-all duration-500 group-hover:scale-110 group-hover:brightness-110"
            />
          </div>
          <span className="font-heading font-bold text-xl text-[#F8FAFC] transition-all duration-300 group-hover:text-[#00FFB2]">
            Cyphron
          </span>
        </Link>
        <Link
          to="/login"
          className="text-sm text-[#475569] hover:text-[#00C853] transition-colors duration-300"
        >
          Entrar
        </Link>
      </div>
    </nav>
  );
}
