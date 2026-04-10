import { motion } from "framer-motion";
import { EyeOff, Clock, Target, Scale } from "lucide-react";

const problems = [
  {
    icon: EyeOff,
    stat: "0%",
    label: "de visibilidade",
    title: "Cegueira de Segurança",
    body: "Sua empresa tem domínios, SSL, APIs e infraestrutura em cloud. Nenhum é monitorado continuamente. Quando há um breach, a primeira notícia vem de um cliente: \"vocês foram hackeados\".",
  },
  {
    icon: Clock,
    stat: "207",
    label: "dias para detectar",
    title: "Detecção Tardia",
    body: "O tempo médio para uma PME descobrir que foi comprometida é de 207 dias. Mais de 6 meses operando com atacantes dentro da infraestrutura, sem saber.",
    source: "SANS / Verizon DBIR",
  },
  {
    icon: Target,
    stat: "43%",
    label: "dos ataques visam PMEs",
    title: "Alvo Preferido",
    body: "Não é aleatório. Threat actors atacam PMEs porque sabem que não há defesa em profundidade. Empresas menores são mais fáceis de comprometer e mais lentas para reagir.",
    source: "Verizon DBIR 2024",
  },
  {
    icon: Scale,
    stat: "LGPD",
    label: "multas reais desde 2024",
    title: "Compliance Não é Opcional",
    body: "A LGPD já está sendo enforced. Empresas que processam dados de clientes precisam provar postura de segurança. Sem evidência de monitoramento, o risco de multa é real.",
  },
];

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: "-60px" },
};

export function ProblemStats() {
  return (
    <section id="problema" className="py-24 md:py-32 px-6 relative">
      {/* Subtle warm/red ambient for danger feel */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse 70% 40% at 30% 20%, rgba(239,68,68,0.04) 0%, transparent 60%), radial-gradient(ellipse 50% 50% at 80% 70%, rgba(0,102,255,0.04) 0%, transparent 60%)",
        }}
        aria-hidden="true"
      />
      <div className="max-w-6xl mx-auto relative z-10">
        {/* Section header */}
        <motion.div
          {...fadeUp}
          transition={{ duration: 0.5 }}
          className="max-w-3xl mb-16"
        >
          <p className="text-[11px] font-semibold text-[#00C853] uppercase tracking-[0.2em] mb-4">
            O Problema
          </p>
          <h2 className="text-[clamp(1.5rem,3.5vw,2.25rem)] font-extrabold text-[#F8FAFC] leading-tight tracking-tight [text-wrap:balance]">
            Sua empresa está vulnerável.{" "}
            <span className="text-[#64748B]">Você só não sabe ainda.</span>
          </h2>
        </motion.div>

        {/* Problem grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {problems.map((problem, index) => {
            const Icon = problem.icon;
            return (
              <motion.div
                key={problem.title}
                {...fadeUp}
                transition={{ duration: 0.5, delay: index * 0.08 }}
                className="group relative rounded-xl border border-white/[0.06] bg-white/[0.02] p-7 transition-all duration-300 hover:border-white/[0.1] hover:bg-white/[0.03]"
              >
                {/* Stat + icon */}
                <div className="flex items-start justify-between mb-5">
                  <div>
                    <span className="block font-heading text-3xl font-extrabold text-[#F8FAFC] tracking-tight leading-none">
                      {problem.stat}
                    </span>
                    <span className="text-[12px] text-[#64748B] font-medium mt-1 block">
                      {problem.label}
                    </span>
                  </div>
                  <div className="w-10 h-10 rounded-lg bg-red-500/[0.08] flex items-center justify-center border border-red-500/15">
                    <Icon className="w-[18px] h-[18px] text-red-400" />
                  </div>
                </div>

                {/* Content */}
                <h3 className="font-heading text-base font-bold text-[#F8FAFC] mb-2">
                  {problem.title}
                </h3>
                <p className="text-[14px] text-[#94A3B8] leading-relaxed">
                  {problem.body}
                </p>

                {/* Source */}
                {problem.source && (
                  <p className="mt-3 text-[11px] text-[#475569] font-medium">
                    Fonte: {problem.source}
                  </p>
                )}
              </motion.div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
