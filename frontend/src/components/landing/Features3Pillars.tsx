import { motion } from "framer-motion";
import { Shield, FileText, ShieldCheck } from "lucide-react";

const features = [
  {
    icon: Shield,
    title: "Monitoramento 24/7 com IA",
    body: "Uptime, certificados SSL, blacklists e dominios monitorados em tempo real. A IA detecta anomalias antes que virem problemas.",
  },
  {
    icon: FileText,
    title: "Relatorios que Qualquer Um Entende",
    body: "Relatorios mensais em PDF com linguagem simples. Sem jargao tecnico. Seu time entende na primeira leitura.",
  },
  {
    icon: ShieldCheck,
    title: "Conformidade LGPD Automatizada",
    body: "Dashboard interativo mapeando seus monitoramentos aos artigos da LGPD. Conformidade comprovada sem esforco manual.",
  },
];

export function Features3Pillars() {
  return (
    <section className="py-32 px-6">
      <div className="max-w-7xl mx-auto">
        <h2 className="text-2xl font-bold text-[#F8FAFC] text-center mb-16">
          Tudo que sua empresa precisa para estar segura
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {features.map((feature, index) => {
            const Icon = feature.icon;
            return (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                className="bg-[#0B1221] border border-white/10 rounded-xl p-8 hover:border-white/[0.13] transition-colors"
              >
                <div className="w-12 h-12 rounded-lg bg-[#0066FF]/10 flex items-center justify-center mb-4">
                  <Icon className="w-6 h-6 text-[#0066FF]" />
                </div>
                <h3 className="text-lg font-bold text-[#F8FAFC] mb-2">
                  {feature.title}
                </h3>
                <p className="text-base text-[#94A3B8] leading-relaxed">
                  {feature.body}
                </p>
              </motion.div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
