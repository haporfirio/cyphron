import { motion } from "framer-motion";

export function Hero() {
  return (
    <section className="min-h-[100svh] flex flex-col items-center justify-center text-center px-6 pt-24 pb-20 relative">
      {/* Blue cyber glow — top center */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse 60% 45% at 50% 15%, rgba(0,102,255,0.08) 0%, rgba(0,102,255,0.02) 50%, transparent 80%)",
        }}
        aria-hidden="true"
      />
      {/* Badge */}
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35 }}
        className="relative z-10 inline-flex items-center gap-2 text-[10px] font-semibold text-[#00C853] bg-[#00C853]/[0.06] border border-[#00C853]/20 rounded-full px-4 py-1.5 mb-8 tracking-[0.2em] uppercase"
      >
        <span className="relative flex h-1.5 w-1.5">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#00FFB2] opacity-75" />
          <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-[#00C853]" />
        </span>
        Monitoramento Contínuo de Segurança
      </motion.div>

      {/* Headline */}
      <motion.h1
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, delay: 0.05 }}
        className="relative z-10 text-[clamp(2rem,5.5vw,3.5rem)] font-extrabold text-[#F8FAFC] max-w-3xl leading-[1.08] tracking-tight"
      >
        Segurança digital para sua empresa,{" "}
        <span className="text-[#CBD5E1] font-semibold">
          sem complexidade técnica.
        </span>
      </motion.h1>

      {/* Subtitle */}
      <motion.p
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, delay: 0.1 }}
        className="relative z-10 text-[15px] text-[#64748B] max-w-md leading-relaxed mt-6"
      >
        Monitoramento 24/7 com inteligência artificial. Relatórios que qualquer
        pessoa entende. Conformidade com a LGPD automatizada.
      </motion.p>

      {/* CTA */}
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, delay: 0.15 }}
        className="relative z-10 mt-9"
      >
        <button
          onClick={() =>
            document
              .querySelector("#contato")
              ?.scrollIntoView({ behavior: "smooth" })
          }
          className="inline-flex items-center gap-2 bg-[#00C853] hover:bg-[#00B548] text-[#001A00] font-bold px-7 py-3 text-sm rounded-lg transition-all duration-300 shadow-[0_0_24px_rgba(0,200,83,0.15)] hover:shadow-[0_0_32px_rgba(0,200,83,0.25)] hover:-translate-y-px"
        >
          Solicitar Demonstração
        </button>
      </motion.div>

    </section>
  );
}
