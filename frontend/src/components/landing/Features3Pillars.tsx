import { motion } from "framer-motion";
import { Shield, FileText, ShieldCheck } from "lucide-react";

const features = [
  {
    icon: Shield,
    title: "Monitoramento 24/7 com IA",
    body: "Uptime, certificados SSL, blacklists e domínios monitorados em tempo real. A IA detecta anomalias antes que virem problemas.",
    bullets: [
      "11+ tipos de monitoramento contínuo",
      "Alertas automáticos por severidade",
      "Score de segurança de 0 a 100",
    ],
  },
  {
    icon: FileText,
    title: "Relatórios que Qualquer Um Entende",
    body: "Relatórios mensais em PDF com linguagem simples. Sem jargão técnico. Seu time entende na primeira leitura.",
    bullets: [
      "Gerados pela IA em português",
      "PDF profissional para stakeholders",
      "Recomendações priorizadas de ação",
    ],
  },
  {
    icon: ShieldCheck,
    title: "Conformidade LGPD Automatizada",
    body: "Dashboard interativo mapeando seus monitoramentos aos artigos da LGPD. Conformidade comprovada sem esforço manual.",
    bullets: [
      "Mapeamento artigo por artigo",
      "Evidence de compliance automática",
      "Argumento de venda para clientes enterprise",
    ],
  },
];

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: "-60px" },
};

export function Features3Pillars() {
  return (
    <section id="solucao" className="py-24 md:py-32 px-6 relative">
      {/* Blue cyber glow — left side */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse 50% 60% at 10% 50%, rgba(0,102,255,0.05) 0%, transparent 60%)",
        }}
        aria-hidden="true"
      />
      <div className="max-w-6xl mx-auto relative z-10">
        {/* Section header */}
        <motion.div
          {...fadeUp}
          transition={{ duration: 0.5 }}
          className="max-w-3xl mb-16"
        >
          <p className="text-[11px] font-semibold text-[#00C853] uppercase tracking-[0.2em] mb-4">
            A Solução
          </p>
          <h2 className="text-[clamp(1.5rem,3.5vw,2.25rem)] font-extrabold text-[#F8FAFC] leading-tight tracking-tight [text-wrap:balance]">
            Tudo que sua empresa precisa para estar segura
          </h2>
        </motion.div>

        {/* Features grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {features.map((feature, index) => {
            const Icon = feature.icon;
            return (
              <motion.div
                key={feature.title}
                {...fadeUp}
                transition={{ duration: 0.5, delay: index * 0.08 }}
                className="group rounded-xl border border-white/[0.06] bg-white/[0.02] p-7 transition-all duration-300 hover:border-[#00C853]/15 hover:bg-[#00C853]/[0.02]"
              >
                <div className="w-11 h-11 rounded-lg bg-[#00C853]/[0.08] flex items-center justify-center mb-5 border border-[#00C853]/15 group-hover:border-[#00C853]/25 transition-colors duration-300">
                  <Icon className="w-5 h-5 text-[#00C853]" />
                </div>
                <h3 className="font-heading text-lg font-bold text-[#F8FAFC] mb-2">
                  {feature.title}
                </h3>
                <p className="text-[14px] text-[#94A3B8] leading-relaxed mb-5">
                  {feature.body}
                </p>
                <ul className="space-y-2">
                  {feature.bullets.map((bullet) => (
                    <li
                      key={bullet}
                      className="flex items-center gap-2.5 text-[13px] text-[#CBD5E1]"
                    >
                      <span className="w-1 h-1 rounded-full bg-[#00C853] shrink-0" />
                      {bullet}
                    </li>
                  ))}
                </ul>
              </motion.div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
