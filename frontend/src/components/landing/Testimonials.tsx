import { motion } from "framer-motion";
import { Quote } from "lucide-react";

const metrics = [
  { value: "11+", label: "Monitores Ativos" },
  { value: "24/7", label: "Monitoramento" },
  { value: "PT-BR", label: "IA em Português" },
  { value: "<48h", label: "Primeiro Relatório" },
];

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: "-60px" },
};

export function Testimonials() {
  return (
    <section className="py-24 md:py-32 px-6">
      <div className="max-w-6xl mx-auto">
        {/* Testimonial */}
        <motion.div
          {...fadeUp}
          transition={{ duration: 0.5 }}
          className="max-w-3xl mx-auto relative rounded-xl border border-white/[0.06] bg-white/[0.02] p-8 md:p-12 mb-12"
        >
          <Quote className="absolute top-6 left-6 md:top-8 md:left-8 w-8 h-8 text-[#00C853]/15" />

          <blockquote className="relative z-10 text-[#F8FAFC] text-base md:text-lg leading-relaxed mb-7 pl-0 md:pl-2 pt-4">
            A usabilidade e o foco em relatórios compreensíveis resolvidos pela
            IA mudam o jogo para as pequenas empresas que não têm TI interno.
          </blockquote>

          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-full bg-[#00C853]/[0.08] border border-[#00C853]/20 flex items-center justify-center">
              <span className="text-[#00C853] font-bold text-sm">RS</span>
            </div>
            <div>
              <p className="text-[#F8FAFC] font-semibold text-sm">
                Prof. Rafael Santos
              </p>
              <p className="text-[#64748B] text-[13px]">FIAP</p>
            </div>
          </div>
        </motion.div>

        {/* Credibility metrics */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {metrics.map((metric, index) => (
            <motion.div
              key={metric.label}
              {...fadeUp}
              transition={{ duration: 0.4, delay: index * 0.06 }}
              className="text-center py-5 rounded-xl border border-white/[0.04] bg-white/[0.015]"
            >
              <span className="block font-heading text-2xl font-extrabold text-[#F8FAFC] tracking-tight">
                {metric.value}
              </span>
              <span className="text-[12px] text-[#64748B] font-medium mt-1 block">
                {metric.label}
              </span>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
