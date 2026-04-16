import { useState } from "react";
import { motion } from "framer-motion";

const TABS = [
  { id: "overview", label: "Overview", image: "/screenshots/dashboard-overview.webp" },
  { id: "alerts", label: "Alertas", image: "/screenshots/dashboard-alerts.webp" },
  { id: "ai", label: "IA", image: "/screenshots/dashboard-ai.webp" },
  { id: "cve", label: "CVE", image: "/screenshots/dashboard-cve.webp" },
] as const;

export function ProductPreview() {
  const [activeIndex, setActiveIndex] = useState(0);
  const activeTab = TABS[activeIndex];

  return (
    <section className="px-4 sm:px-6 max-w-7xl mx-auto py-24 md:py-32 relative">
      {/* Thin green separator at top */}
      <div
        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
        style={{ background: "linear-gradient(90deg, transparent 10%, rgba(0,200,83,0.2) 50%, transparent 90%)" }}
        aria-hidden="true"
      />

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        viewport={{ once: true, margin: "-80px" }}
      >
        <h2 className="text-3xl md:text-4xl font-extrabold text-[#F8FAFC] text-center mb-10">
          Veja o Cyphron em ação
        </h2>

        {/* Tab bar */}
        <div className="flex justify-center gap-1 mb-6">
          {TABS.map((tab, i) => (
            <button
              key={tab.id}
              onClick={() => setActiveIndex(i)}
              className={`px-3 py-2 md:px-5 md:py-2.5 text-xs sm:text-sm font-semibold border-b-2 transition-colors duration-150 ${
                i === activeIndex
                  ? "text-[#F8FAFC] border-[#00C853]"
                  : "text-[#94A3B8] bg-transparent border-transparent hover:text-[#F8FAFC]"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Browser frame — with green glow behind */}
        <div className="max-w-5xl mx-auto relative">
          {/* Glow behind mockup — screen emitting light */}
          <div
            className="absolute -inset-4 pointer-events-none"
            style={{
              background: "radial-gradient(ellipse 70% 60% at 50% 50%, rgba(0,200,83,0.08) 0%, transparent 60%)",
              filter: "blur(20px)",
            }}
            aria-hidden="true"
          />
          <div className="relative bg-[#0D1117]/60 backdrop-blur-xl border border-[rgba(140,160,220,0.1)] rounded-2xl overflow-hidden shadow-[0_0_80px_rgba(74,222,128,0.1)]">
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

            {/* Screenshot area */}
            <div className="min-h-[180px] sm:min-h-[250px] md:min-h-[400px] bg-[#030712]">
              <img
                key={activeTab.id}
                src={activeTab.image}
                alt={`Dashboard - ${activeTab.label}`}
                className="w-full h-auto rounded-b-xl object-contain transition-opacity duration-200"
                loading="lazy"
                sizes="(max-width: 640px) 100vw, 1024px"
              />
            </div>
          </div>
        </div>
      </motion.div>
    </section>
  );
}
