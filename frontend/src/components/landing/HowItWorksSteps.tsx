import { motion } from "framer-motion";

const steps = [
  {
    label: "Passo 01",
    title: "Contrate",
    body: "Fale com nosso consultor, escolha o plano ideal e deixe a configuracao por nossa conta.",
  },
  {
    label: "Passo 02",
    title: "Monitore",
    body: "Nossa IA comeca a monitorar seus dominios e endpoints 24/7. Voce acompanha tudo pelo painel.",
  },
  {
    label: "Passo 03",
    title: "Proteja",
    body: "Receba alertas inteligentes e relatorios mensais em PDF que qualquer pessoa da sua equipe entende.",
  },
];

export function HowItWorksSteps() {
  return (
    <section className="py-32 px-6">
      <div className="max-w-7xl mx-auto">
        <h2 className="text-2xl font-bold text-[#F8FAFC] text-center mb-16">
          Comece a proteger sua empresa em 3 passos
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {steps.map((step, index) => (
            <motion.div
              key={step.label}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: index * 0.12 }}
              className="bg-[#0B1221] border border-white/10 rounded-xl p-8"
            >
              <p className="text-sm font-bold uppercase tracking-wide text-[#0066FF] mb-4">
                {step.label}
              </p>
              <h3 className="text-lg font-bold text-[#F8FAFC] mb-2">
                {step.title}
              </h3>
              <p className="text-base text-[#94A3B8] leading-relaxed">
                {step.body}
              </p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
