import { motion } from "framer-motion";
import { ShieldCheck, AlertTriangle, Clock, Wifi, Lock } from "lucide-react";

export function ProductPreview() {
  return (
    <section className="px-6 max-w-7xl mx-auto py-24 md:py-32 relative">
      {/* Blue glow behind dashboard */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse 60% 50% at 50% 55%, rgba(0,102,255,0.06) 0%, transparent 65%)",
        }}
        aria-hidden="true"
      />
      <motion.h2
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        viewport={{ once: true }}
        className="text-3xl md:text-4xl font-extrabold text-[#F8FAFC] text-center mb-14"
      >
        Veja o Cyphron em ação
      </motion.h2>

      <motion.div
        initial={{ opacity: 0, y: 40 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.7 }}
        viewport={{ once: true }}
        className="max-w-5xl mx-auto bg-[#0D1117]/60 backdrop-blur-xl border border-[rgba(140,160,220,0.1)] rounded-2xl overflow-hidden shadow-[0_20px_50px_rgba(0,102,255,0.15)]"
      >
        {/* Browser chrome */}
        <div className="flex items-center gap-2 px-5 py-3 border-b border-[rgba(140,160,220,0.1)]">
          <div className="flex gap-1.5">
            <div className="w-3 h-3 rounded-full bg-red-500" />
            <div className="w-3 h-3 rounded-full bg-yellow-500" />
            <div className="w-3 h-3 rounded-full bg-green-500" />
          </div>
          <div className="flex-1 mx-4">
            <div className="bg-[#080C14] rounded-md px-4 py-1.5 text-[#94A3B8] text-xs font-mono text-center max-w-md mx-auto">
              cyphron.com.br/dashboard
            </div>
          </div>
        </div>

        {/* Dashboard mock */}
        <div className="bg-[#030712] p-6 md:p-8">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {/* Main score panel */}
            <div className="md:col-span-2 bg-[#0D1117] border border-[rgba(140,160,220,0.1)] rounded-xl p-6">
              <div className="flex items-center justify-between mb-6">
                <h3 className="text-[#F8FAFC] font-bold text-lg">Visão Geral</h3>
                <div className="flex items-center gap-2 text-green-400 text-sm font-medium bg-green-400/10 px-3 py-1 rounded-full border border-green-400/20">
                  <ShieldCheck size={14} />
                  Seguro
                </div>
              </div>

              <div className="flex items-center gap-8 mb-6">
                <div>
                  <p className="text-[#94A3B8] text-xs uppercase tracking-wider mb-1">Health Score</p>
                  <div className="flex items-baseline gap-1">
                    <span className="text-5xl font-extrabold text-[#F8FAFC]">98</span>
                    <span className="text-lg text-[#94A3B8] font-normal">/100</span>
                  </div>
                </div>
                <div className="h-16 w-px bg-[rgba(140,160,220,0.1)]" />
                <div className="grid grid-cols-2 gap-x-8 gap-y-3">
                  <div>
                    <p className="text-[#94A3B8] text-xs">Uptime</p>
                    <p className="text-[#F8FAFC] font-semibold">99.98%</p>
                  </div>
                  <div>
                    <p className="text-[#94A3B8] text-xs">SSL</p>
                    <p className="text-green-400 font-semibold">Válido</p>
                  </div>
                  <div>
                    <p className="text-[#94A3B8] text-xs">Blacklists</p>
                    <p className="text-green-400 font-semibold">Limpo</p>
                  </div>
                  <div>
                    <p className="text-[#94A3B8] text-xs">DNS</p>
                    <p className="text-green-400 font-semibold">OK</p>
                  </div>
                </div>
              </div>

              {/* Mini chart placeholder */}
              <div className="h-20 bg-[#080C14] rounded-lg flex items-end gap-1 px-4 pb-3">
                {[40, 55, 45, 65, 50, 70, 60, 80, 75, 85, 90, 95, 92, 98].map((h, i) => (
                  <div
                    key={i}
                    className="flex-1 bg-[#00C853]/40 rounded-t-sm"
                    style={{ height: `${h}%` }}
                  />
                ))}
              </div>
            </div>

            {/* Alerts sidebar */}
            <div className="bg-[#0D1117] border border-[rgba(140,160,220,0.1)] rounded-xl p-5">
              <h3 className="text-[#F8FAFC] font-bold text-sm mb-4">Alertas Recentes</h3>
              <div className="space-y-3">
                <div className="flex items-start gap-3 p-3 rounded-lg bg-red-500/10 border border-red-500/20">
                  <AlertTriangle size={16} className="text-red-400 mt-0.5 shrink-0" />
                  <div>
                    <p className="text-[#F8FAFC] text-sm font-medium">SSL expira em 3 dias</p>
                    <span className="inline-block mt-1 text-xs px-2 py-0.5 rounded-full bg-red-500/20 text-red-400 font-medium">Crítico</span>
                  </div>
                </div>
                <div className="flex items-start gap-3 p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                  <Clock size={16} className="text-yellow-400 mt-0.5 shrink-0" />
                  <div>
                    <p className="text-[#F8FAFC] text-sm font-medium">Latência elevada</p>
                    <span className="inline-block mt-1 text-xs px-2 py-0.5 rounded-full bg-yellow-500/20 text-yellow-400 font-medium">Médio</span>
                  </div>
                </div>
                <div className="flex items-start gap-3 p-3 rounded-lg bg-[#00C853]/10 border border-[#00C853]/20">
                  <Wifi size={16} className="text-[#00C853] mt-0.5 shrink-0" />
                  <div>
                    <p className="text-[#F8FAFC] text-sm font-medium">DNS atualizado</p>
                    <span className="inline-block mt-1 text-xs px-2 py-0.5 rounded-full bg-[#00C853]/20 text-[#00C853] font-medium">Info</span>
                  </div>
                </div>
                <div className="flex items-start gap-3 p-3 rounded-lg bg-green-500/10 border border-green-500/20">
                  <Lock size={16} className="text-green-400 mt-0.5 shrink-0" />
                  <div>
                    <p className="text-[#F8FAFC] text-sm font-medium">Blacklist limpa</p>
                    <span className="inline-block mt-1 text-xs px-2 py-0.5 rounded-full bg-green-500/20 text-green-400 font-medium">OK</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </motion.div>
    </section>
  );
}
