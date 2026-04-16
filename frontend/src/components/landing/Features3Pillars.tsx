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

export function Features3Pillars() {
  return (
    <section id="solucao" className="py-24 md:py-32 px-6 relative overflow-hidden">
      {/* Thin green separator at top */}
      <div
        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
        style={{ background: "linear-gradient(90deg, transparent 10%, rgba(0,200,83,0.2) 50%, transparent 90%)" }}
        aria-hidden="true"
      />
      {/* Dot grid pattern — tech/radar feel */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          backgroundImage: "radial-gradient(circle, rgba(0,200,83,0.04) 1px, transparent 1px)",
          backgroundSize: "28px 28px",
        }}
        aria-hidden="true"
      />
      <div className="max-w-6xl mx-auto relative z-10">
        {/* Section header */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-80px" }}
          transition={{ duration: 0.3 }}
          className="max-w-3xl mb-16"
        >
          <p className="text-[11px] font-semibold text-[#00C853] uppercase tracking-[0.2em] mb-4">
            A Solução
          </p>
          <h2 className="text-[clamp(1.5rem,3.5vw,2.25rem)] font-extrabold text-[#F8FAFC] leading-tight tracking-tight [text-wrap:balance]">
            Tudo que sua empresa precisa para estar segura
          </h2>
        </motion.div>

        {/* Features grid — staggered entrance */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {features.map((feature, i) => {
            const Icon = feature.icon;
            return (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: "-80px" }}
                transition={{ duration: 0.35, delay: i * 0.15 }}
                className="group relative rounded-xl border border-white/[0.06] bg-white/[0.02] p-7 transition-all duration-300 hover:border-[#00C853]/20 hover:bg-[#00C853]/[0.03] hover:shadow-[0_0_25px_rgba(0,200,83,0.08)] hover:-translate-y-1 overflow-hidden"
              >
                {/* Green top accent line — visible on hover */}
                <div className="absolute top-0 left-0 right-0 h-[2px] bg-gradient-to-r from-transparent via-[#00C853]/50 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300" />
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
