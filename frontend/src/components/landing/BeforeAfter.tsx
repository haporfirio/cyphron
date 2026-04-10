import { motion } from "framer-motion";
import { X, Check } from "lucide-react";

const beforeItems = [
  "Zero visibilidade de segurança",
  "Descoberta de ameaças é acidental",
  "Sem compliance evidence para clientes",
  "Prêmios de seguro mais caros",
  "Risco de multa LGPD não quantificado",
  "Nenhum relatório para investidores",
];

const afterItems = [
  "Visibilidade completa 24/7",
  "Alertas automáticos para ameaças",
  "Relatórios executivos LGPD-compliant",
  "Prêmios de seguro mais baratos",
  "Evidence de compliance reduz risco de multa",
  "Relatórios profissionais para diligência",
];

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: "-60px" },
};

export function BeforeAfter() {
  return (
    <section className="py-24 md:py-32 px-6">
      <div className="max-w-6xl mx-auto">
        {/* Section header */}
        <motion.div
          {...fadeUp}
          transition={{ duration: 0.5 }}
          className="text-center mb-16"
        >
          <h2 className="text-[clamp(1.5rem,3.5vw,2.25rem)] font-extrabold text-[#F8FAFC] leading-tight tracking-tight">
            O antes e o depois de quem monitora
          </h2>
        </motion.div>

        {/* Comparison grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {/* BEFORE */}
          <motion.div
            {...fadeUp}
            transition={{ duration: 0.5, delay: 0.05 }}
            className="rounded-xl border border-red-500/15 bg-red-500/[0.03] p-7"
          >
            <div className="flex items-center gap-2 mb-6">
              <div className="w-7 h-7 rounded-md bg-red-500/10 flex items-center justify-center">
                <X className="w-3.5 h-3.5 text-red-400" />
              </div>
              <span className="text-[11px] font-bold text-red-400 uppercase tracking-[0.15em]">
                Sem Cyphron
              </span>
            </div>
            <ul className="space-y-3.5">
              {beforeItems.map((item) => (
                <li key={item} className="flex items-start gap-3">
                  <div className="mt-1 w-4 h-4 rounded-full bg-red-500/10 flex items-center justify-center shrink-0">
                    <X className="w-2.5 h-2.5 text-red-400" />
                  </div>
                  <span className="text-[14px] text-[#94A3B8] leading-snug">
                    {item}
                  </span>
                </li>
              ))}
            </ul>
          </motion.div>

          {/* AFTER */}
          <motion.div
            {...fadeUp}
            transition={{ duration: 0.5, delay: 0.12 }}
            className="rounded-xl border border-[#00C853]/15 bg-[#00C853]/[0.03] p-7"
          >
            <div className="flex items-center gap-2 mb-6">
              <div className="w-7 h-7 rounded-md bg-[#00C853]/10 flex items-center justify-center">
                <Check className="w-3.5 h-3.5 text-[#00C853]" />
              </div>
              <span className="text-[11px] font-bold text-[#00C853] uppercase tracking-[0.15em]">
                Com Cyphron
              </span>
            </div>
            <ul className="space-y-3.5">
              {afterItems.map((item) => (
                <li key={item} className="flex items-start gap-3">
                  <div className="mt-1 w-4 h-4 rounded-full bg-[#00C853]/10 flex items-center justify-center shrink-0">
                    <Check className="w-2.5 h-2.5 text-[#00C853]" />
                  </div>
                  <span className="text-[14px] text-[#CBD5E1] leading-snug">
                    {item}
                  </span>
                </li>
              ))}
            </ul>
          </motion.div>
        </div>

        {/* Bottom stat */}
        <motion.div
          {...fadeUp}
          transition={{ duration: 0.5, delay: 0.2 }}
          className="mt-8 text-center"
        >
          <p className="text-[13px] text-[#64748B]">
            <span className="text-[#F8FAFC] font-semibold">
              Uma detecção precoce que evita uma brecha
            </span>{" "}
            = 40x o valor investido no Cyphron
          </p>
        </motion.div>
      </div>
    </section>
  );
}
