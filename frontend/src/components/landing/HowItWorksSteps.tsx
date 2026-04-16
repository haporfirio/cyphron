import { motion } from "framer-motion";

const steps = [
  {
    number: "01",
    title: "Fale Conosco",
    body: "Converse com nosso consultor, entenda o plano ideal e deixe a configuração por nossa conta.",
  },
  {
    number: "02",
    title: "Configuramos Tudo",
    body: "Em 24-48h, seus domínios e endpoints já estão sendo monitorados. Sem instalação, sem complicação.",
  },
  {
    number: "03",
    title: "Você Acompanha",
    body: "Receba alertas inteligentes e relatórios mensais em PDF que qualquer pessoa da sua equipe entende.",
  },
];

const timeline = [
  { time: "24 horas", event: "Monitoramento ativo, primeiros alertas chegando" },
  { time: "48 horas", event: "Primeiro relatório com IA em português" },
  { time: "1 semana", event: "Check-in com especialista Cyphron" },
  { time: "1 mês", event: "Análise de tendências e score de segurança consolidado" },
];

export function HowItWorksSteps() {
  return (
    <section id="como-funciona" className="py-24 md:py-32 px-6 relative">
      {/* Thin green separator at top */}
      <div
        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
        style={{ background: "linear-gradient(90deg, transparent 10%, rgba(0,200,83,0.2) 50%, transparent 90%)" }}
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
            Como Funciona
          </p>
          <h2 className="text-[clamp(1.5rem,3.5vw,2.25rem)] font-extrabold text-[#F8FAFC] leading-tight tracking-tight [text-wrap:balance]">
            Comece a proteger sua empresa em 3 passos
          </h2>
        </motion.div>

        {/* Steps — staggered */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5 mb-20">
          {steps.map((step, index) => (
            <motion.div
              key={step.number}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-80px" }}
              transition={{ duration: 0.35, delay: index * 0.15 }}
              className="relative rounded-xl border border-white/[0.06] bg-white/[0.02] p-7 transition-all duration-300 hover:border-[#00C853]/15 hover:bg-white/[0.04] hover:shadow-[0_0_25px_rgba(0,200,83,0.08)] hover:-translate-y-1"
            >
              <span className="block font-heading text-3xl font-extrabold text-[#00C853]/20 mb-4 leading-none">
                {step.number}
              </span>
              <h3 className="font-heading text-lg font-bold text-[#F8FAFC] mb-2">
                {step.title}
              </h3>
              <p className="text-[14px] text-[#94A3B8] leading-relaxed">
                {step.body}
              </p>

              {/* Connector line for desktop */}
              {index < steps.length - 1 && (
                <div className="hidden md:block absolute top-1/2 -right-[11px] w-[22px] h-px bg-gradient-to-r from-[#00C853]/15 to-transparent" />
              )}
            </motion.div>
          ))}
        </div>

        {/* Timeline */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-80px" }}
          transition={{ duration: 0.3 }}
          className="max-w-2xl mx-auto"
        >
          <h3 className="text-center font-heading text-base font-bold text-[#F8FAFC] mb-8">
            Tempo para valor
          </h3>
          <div className="relative">
            {/* Vertical line */}
            <div className="absolute left-[47px] top-2 bottom-2 w-px bg-gradient-to-b from-[#00C853]/30 via-[#00C853]/15 to-transparent" />

            <div className="space-y-5">
              {timeline.map((item, i) => (
                <motion.div
                  key={item.time}
                  initial={{ opacity: 0, x: -10 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  viewport={{ once: true, margin: "-40px" }}
                  transition={{ duration: 0.3, delay: i * 0.1 }}
                  className="flex items-start gap-5"
                >
                  <div className="w-[94px] shrink-0 text-right">
                    <span className="text-[13px] font-bold text-[#00C853]">
                      {item.time}
                    </span>
                  </div>
                  <div className="relative mt-1.5">
                    {/* Pulsing dot */}
                    <div className="w-2 h-2 rounded-full bg-[#00C853]/40 border border-[#00C853]/60" />
                    <div
                      className="absolute inset-[-3px] rounded-full border border-[#00C853]/30"
                      style={{ animation: "pulse-ring 2.5s ease-out infinite", animationDelay: `${i * 0.4}s` }}
                    />
                  </div>
                  <p className="text-[14px] text-[#94A3B8] leading-snug pt-0.5">
                    {item.event}
                  </p>
                </motion.div>
              ))}
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
