import { Link } from "react-router";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

const handleAnchorClick = (href: string) => {
  const el = document.querySelector(href);
  if (el) {
    const top = el.getBoundingClientRect().top + window.scrollY - 72;
    window.scrollTo({ top, behavior: "smooth" });
  }
};

export function Footer() {
  return (
    <footer className="border-t border-white/[0.05] pt-14 pb-8 px-6">
      <div className="max-w-6xl mx-auto">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-10 mb-12">
          {/* Logo + tagline */}
          <div>
            <div className="flex items-center gap-2 mb-3">
              <img
                src={logoIcon}
                alt="Cyphron"
                className="h-7 w-7 rounded-md"
              />
              <span className="font-bold text-lg text-[#F8FAFC] tracking-tight" style={{ fontFamily: "'Rajdhani', sans-serif" }}>
                Cyphron
              </span>
            </div>
            <p className="text-[13px] text-[#64748B] leading-relaxed max-w-xs">
              Monitoramento contínuo de segurança para empresas brasileiras.
            </p>
          </div>

          {/* Navigation */}
          <div>
            <h4 className="text-[12px] font-semibold text-[#94A3B8] uppercase tracking-wider mb-4">
              Navegação
            </h4>
            <ul className="space-y-2.5">
              {[
                { label: "Problema", href: "#problema" },
                { label: "Solução", href: "#solucao" },
                { label: "Como Funciona", href: "#como-funciona" },
                { label: "FAQ", href: "#faq" },
              ].map((link) => (
                <li key={link.href}>
                  <button
                    onClick={() => handleAnchorClick(link.href)}
                    className="text-[13px] text-[#64748B] hover:text-[#F8FAFC] transition-colors duration-200"
                  >
                    {link.label}
                  </button>
                </li>
              ))}
            </ul>
          </div>

          {/* Contact + legal */}
          <div>
            <h4 className="text-[12px] font-semibold text-[#94A3B8] uppercase tracking-wider mb-4">
              Contato
            </h4>
            <ul className="space-y-2.5">
              <li>
                <a
                  href="mailto:support@cyphronsec.com"
                  className="text-[13px] text-[#64748B] hover:text-[#F8FAFC] transition-colors duration-200"
                >
                  E-mail
                </a>
              </li>
              <li>
                <a
                  href="#contato"
                  onClick={(e) => {
                    e.preventDefault();
                    handleAnchorClick("#contato");
                  }}
                  className="text-[13px] text-[#64748B] hover:text-[#F8FAFC] transition-colors duration-200"
                >
                  Formulário de Contato
                </a>
              </li>
            </ul>

            <h4 className="text-[12px] font-semibold text-[#94A3B8] uppercase tracking-wider mt-6 mb-4">
              Legal
            </h4>
            <ul className="space-y-2.5">
              <li>
                <Link
                  to="/termos"
                  className="text-[13px] text-[#64748B] hover:text-[#F8FAFC] transition-colors duration-200"
                >
                  Termos de Uso
                </Link>
              </li>
              <li>
                <Link
                  to="/privacidade"
                  className="text-[13px] text-[#64748B] hover:text-[#F8FAFC] transition-colors duration-200"
                >
                  Política de Privacidade
                </Link>
              </li>
            </ul>
          </div>
        </div>

        {/* Bottom bar */}
        <div className="border-t border-white/[0.05] pt-6">
          <p className="text-[12px] text-[#334155]">
            {new Date().getFullYear()} Cyphron. Todos os direitos reservados.
          </p>
        </div>
      </div>
    </footer>
  );
}
