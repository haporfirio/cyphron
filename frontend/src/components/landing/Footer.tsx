import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

const WHATSAPP_URL = "https://wa.me/5511999999999";

export function Footer() {
  return (
    <footer className="border-t border-white/10 py-16 px-6">
      <div className="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-4 gap-8">
        {/* Column 1: Logo + tagline */}
        <div>
          <div className="flex items-center gap-2 mb-4">
            <img
              src={logoIcon}
              alt="Cyphron"
              className="h-8 w-8 rounded-lg"
            />
            <span className="font-heading font-bold text-xl text-[#F8FAFC]">
              Cyphron
            </span>
          </div>
          <p className="text-sm text-[#94A3B8]">
            Monitoramento contínuo de segurança para empresas.
          </p>
        </div>

        {/* Column 2: Produto */}
        <div>
          <h4 className="text-sm font-bold text-[#F8FAFC] mb-4">Produto</h4>
          <ul className="space-y-2">
            <li>
              <a
                href="#features"
                className="text-sm text-[#94A3B8] hover:text-[#F8FAFC] transition-colors"
              >
                Recursos
              </a>
            </li>
            <li>
              <a
                href="#como-funciona"
                className="text-sm text-[#94A3B8] hover:text-[#F8FAFC] transition-colors"
              >
                Como Funciona
              </a>
            </li>
            <li>
              <a
                href="#faq"
                className="text-sm text-[#94A3B8] hover:text-[#F8FAFC] transition-colors"
              >
                FAQ
              </a>
            </li>
          </ul>
        </div>

        {/* Column 3: Empresa */}
        <div>
          <h4 className="text-sm font-bold text-[#F8FAFC] mb-4">Empresa</h4>
          <ul className="space-y-2">
            <li>
              <a
                href="#"
                className="text-sm text-[#94A3B8] hover:text-[#F8FAFC] transition-colors"
              >
                Sobre nós
              </a>
            </li>
            <li>
              <a
                href={WHATSAPP_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-[#94A3B8] hover:text-[#F8FAFC] transition-colors"
              >
                Contato
              </a>
            </li>
          </ul>
        </div>

        {/* Column 4: Legal */}
        <div>
          <h4 className="text-sm font-bold text-[#F8FAFC] mb-4">Legal</h4>
          <ul className="space-y-2">
            <li>
              <a
                href="#"
                className="text-sm text-[#94A3B8] hover:text-[#F8FAFC] transition-colors"
              >
                Termos de Uso
              </a>
            </li>
            <li>
              <a
                href="#"
                className="text-sm text-[#94A3B8] hover:text-[#F8FAFC] transition-colors"
              >
                Política de Privacidade
              </a>
            </li>
          </ul>
        </div>
      </div>

      {/* Bottom bar */}
      <div className="max-w-7xl mx-auto border-t border-white/10 pt-8 mt-8">
        <p className="text-sm text-[#475569]">
          2026 Cyphron. Todos os direitos reservados.
        </p>
      </div>
    </footer>
  );
}
