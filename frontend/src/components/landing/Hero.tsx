import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { ShieldCheck, Activity, Globe } from "lucide-react";

export function Hero() {
  return (
    <section className="min-h-screen flex flex-col items-center justify-center text-center px-6 pt-20 pb-16 relative">

      {/* Badge */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="relative z-10 inline-flex items-center gap-2 text-[10px] font-semibold text-[#00C853] bg-[#00C853]/6 border border-[#00C853]/20 rounded-full px-4 py-1.5 mb-8 tracking-[0.2em] uppercase"
      >
        <span className="relative flex h-1.5 w-1.5">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#00FFB2] opacity-75" />
          <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-[#00C853]" />
        </span>
        Monitoramento Contínuo de Segurança
      </motion.div>

      {/* Headline */}
      <motion.h1
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.1 }}
        className="relative z-10 text-4xl md:text-[3.5rem] font-bold text-[#F8FAFC] max-w-3xl leading-[1.1] tracking-tight"
      >
        Segurança digital para sua empresa,{" "}
        <span className="text-[#CBD5E1] font-semibold">sem complexidade técnica.</span>
      </motion.h1>

      {/* Subtitle */}
      <motion.p
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.2 }}
        className="relative z-10 text-sm text-[#475569] max-w-md leading-relaxed mt-5"
      >
        Monitoramento 24/7 com inteligência artificial. Relatórios que qualquer
        pessoa entende. Conformidade com a LGPD automatizada.
      </motion.p>

      {/* CTA Button */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.3 }}
        className="relative z-10 mt-8"
      >
        <Button
          asChild
          className="bg-[#00C853] hover:bg-[#00A843] text-[#001A00] font-bold px-7 py-3 text-sm rounded-lg h-auto shadow-[0_0_20px_rgba(0,200,83,0.15)] hover:shadow-[0_0_30px_rgba(0,200,83,0.25)] transition-all duration-300"
        >
          <a
            href="https://wa.me/5511999999999"
            target="_blank"
            rel="noopener noreferrer"
          >
            Solicitar Demonstração
          </a>
        </Button>
      </motion.div>

      {/* Dashboard mockup */}
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.4 }}
        className="relative z-10 mt-12 max-w-3xl w-full"
      >
        {/* Linha de topo decorativa */}
        <div className="absolute -top-px left-1/4 right-1/4 h-px bg-gradient-to-r from-transparent via-[#00C853]/40 to-transparent" />

        <div className="rounded-2xl border border-white/6 bg-[#080C14]/60 backdrop-blur-xl p-5">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">

            {/* Card Score */}
            <div className="group relative bg-white/[0.02] hover:bg-[#00C853]/5 border border-white/5 hover:border-[#00C853]/25 rounded-xl p-4 flex items-center gap-4 transition-all duration-300 hover:-translate-y-0.5 overflow-hidden cursor-default">
              <div className="absolute inset-0 bg-gradient-to-br from-[#00C853]/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none rounded-xl" />
              <div className="relative z-10 w-9 h-9 rounded-lg bg-[#00C853]/8 flex items-center justify-center border border-[#00C853]/15 group-hover:border-[#00C853]/30 group-hover:bg-[#00C853]/12 transition-all duration-300">
                <ShieldCheck className="w-4 h-4 text-[#00C853]" />
              </div>
              <div className="relative z-10 text-left">
                <p className="text-[10px] text-[#334155] uppercase tracking-wider mb-0.5">Score</p>
                <p className="text-xl font-bold text-[#F8FAFC]">87</p>
              </div>
            </div>

            {/* Card Alertas */}
            <div className="group relative bg-white/[0.02] hover:bg-amber-500/5 border border-white/5 hover:border-amber-500/25 rounded-xl p-4 flex items-center gap-4 transition-all duration-300 hover:-translate-y-0.5 overflow-hidden cursor-default">
              <div className="absolute inset-0 bg-gradient-to-br from-amber-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none rounded-xl" />
              <div className="relative z-10 w-9 h-9 rounded-lg bg-amber-500/8 flex items-center justify-center border border-amber-500/15 group-hover:border-amber-500/30 group-hover:bg-amber-500/12 transition-all duration-300">
                <Activity className="w-4 h-4 text-amber-400" />
              </div>
              <div className="relative z-10 text-left">
                <p className="text-[10px] text-[#334155] uppercase tracking-wider mb-0.5">Alertas</p>
                <p className="text-xl font-bold text-[#F8FAFC]">3</p>
              </div>
            </div>

            {/* Card Dominios */}
            <div className="group relative bg-white/[0.02] hover:bg-emerald-500/5 border border-white/5 hover:border-emerald-500/25 rounded-xl p-4 flex items-center gap-4 transition-all duration-300 hover:-translate-y-0.5 overflow-hidden cursor-default">
              <div className="absolute inset-0 bg-gradient-to-br from-emerald-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none rounded-xl" />
              <div className="relative z-10 w-9 h-9 rounded-lg bg-emerald-500/8 flex items-center justify-center border border-emerald-500/15 group-hover:border-emerald-500/30 group-hover:bg-emerald-500/12 transition-all duration-300">
                <Globe className="w-4 h-4 text-emerald-400" />
              </div>
              <div className="relative z-10 text-left">
                <p className="text-[10px] text-[#334155] uppercase tracking-wider mb-0.5">Domínios</p>
                <p className="text-xl font-bold text-[#F8FAFC]">2</p>
              </div>
            </div>

          </div>
        </div>
      </motion.div>

    </section>
  );
}
