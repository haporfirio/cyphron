import { motion } from "framer-motion";

export function Hero() {
  return (
    <section className="min-h-[100svh] flex flex-col items-center justify-center text-center px-6 pt-24 pb-20 relative overflow-hidden">
      {/* === AKOR-style diagonal light beams === */}
      <div className="absolute inset-0 pointer-events-none" aria-hidden="true">
        {/* Primary beam — bright, from top-right to center */}
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(145deg, transparent 30%, rgba(0,200,83,0.07) 48%, rgba(0,200,83,0.25) 49.5%, rgba(0,255,140,0.4) 50%, rgba(0,200,83,0.25) 50.5%, rgba(0,200,83,0.07) 52%, transparent 70%)",
          }}
        />
        {/* Secondary beam — thinner, offset */}
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(135deg, transparent 20%, rgba(0,200,83,0.03) 39%, rgba(0,200,83,0.12) 39.8%, rgba(0,255,140,0.18) 40%, rgba(0,200,83,0.12) 40.2%, rgba(0,200,83,0.03) 41%, transparent 60%)",
          }}
        />
        {/* Glow at beam intersection point */}
        <div
          className="absolute"
          style={{
            width: "400px",
            height: "400px",
            top: "35%",
            right: "15%",
            background: "radial-gradient(circle, rgba(0,200,83,0.12) 0%, transparent 60%)",
            filter: "blur(40px)",
          }}
        />
      </div>

      {/* Top-left geometric accent — chevron shape (Request-inspired) */}
      <div className="absolute top-0 left-0 w-[200px] h-[300px] pointer-events-none hidden md:block" aria-hidden="true">
        <div
          className="absolute inset-0"
          style={{
            clipPath: "polygon(0 0, 100% 0, 40% 100%, 0 60%)",
            background: "linear-gradient(180deg, rgba(0,200,83,0.08) 0%, rgba(0,200,83,0.02) 100%)",
          }}
        />
      </div>

      {/* Bottom-right geometric accent */}
      <div className="absolute bottom-0 right-0 w-[180px] h-[250px] pointer-events-none hidden md:block" aria-hidden="true">
        <div
          className="absolute inset-0"
          style={{
            clipPath: "polygon(60% 0, 100% 40%, 100% 100%, 0 100%)",
            background: "linear-gradient(0deg, rgba(0,200,83,0.06) 0%, transparent 100%)",
          }}
        />
      </div>

      {/* Horizontal thin green accent line */}
      <div
        className="absolute left-0 right-0 bottom-0 h-px pointer-events-none"
        style={{
          background: "linear-gradient(90deg, transparent 10%, rgba(0,200,83,0.3) 50%, transparent 90%)",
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
