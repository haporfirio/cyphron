import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { ShieldCheck, Activity, Globe } from "lucide-react";

export function Hero() {
  return (
    <section className="min-h-screen flex flex-col items-center justify-center text-center px-6 pt-20 pb-16 relative overflow-hidden">
      {/* Background glow */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-[#0066FF] rounded-full blur-[150px] opacity-20 pointer-events-none" />

      {/* Badge */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="relative z-10 inline-flex items-center text-sm text-[#0066FF] border border-[#0066FF]/30 rounded-full px-4 py-1.5 mb-8"
      >
        Monitoramento Continuo de Seguranca
      </motion.div>

      {/* Headline */}
      <motion.h1
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.1 }}
        className="relative z-10 text-5xl md:text-7xl font-bold text-[#F8FAFC] max-w-4xl leading-[1.1]"
      >
        Seguranca digital para sua empresa, sem complexidade tecnica.
      </motion.h1>

      {/* Subtitle */}
      <motion.p
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.2 }}
        className="relative z-10 text-base text-[#94A3B8] max-w-3xl leading-relaxed mt-6"
      >
        Monitoramento 24/7 com inteligencia artificial. Relatorios que qualquer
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
          className="bg-[#0066FF] hover:bg-[#0066FF]/90 text-white font-semibold px-8 py-4 text-base rounded-lg h-auto"
        >
          <a
            href="https://wa.me/5511999999999"
            target="_blank"
            rel="noopener noreferrer"
          >
            Solicitar Demonstracao
          </a>
        </Button>
      </motion.div>

      {/* Dashboard mockup */}
      <motion.div
        initial={{ opacity: 0, y: 50 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.4 }}
        className="relative z-10 bg-[#0B1221] border border-white/10 rounded-2xl p-6 mt-12 max-w-4xl w-full"
      >
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-white/5 border border-white/5 rounded-xl p-4 flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-[#0066FF]/10 flex items-center justify-center">
              <ShieldCheck className="w-5 h-5 text-[#0066FF]" />
            </div>
            <div>
              <p className="text-sm text-[#94A3B8]">Score</p>
              <p className="text-2xl font-bold text-[#F8FAFC]">87</p>
            </div>
          </div>
          <div className="bg-white/5 border border-white/5 rounded-xl p-4 flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-amber-500/10 flex items-center justify-center">
              <Activity className="w-5 h-5 text-amber-400" />
            </div>
            <div>
              <p className="text-sm text-[#94A3B8]">Alertas</p>
              <p className="text-2xl font-bold text-[#F8FAFC]">3</p>
            </div>
          </div>
          <div className="bg-white/5 border border-white/5 rounded-xl p-4 flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-emerald-500/10 flex items-center justify-center">
              <Globe className="w-5 h-5 text-emerald-400" />
            </div>
            <div>
              <p className="text-sm text-[#94A3B8]">Dominios</p>
              <p className="text-2xl font-bold text-[#F8FAFC]">2</p>
            </div>
          </div>
        </div>
      </motion.div>
    </section>
  );
}
