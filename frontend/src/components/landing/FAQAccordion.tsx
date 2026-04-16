import { motion } from "framer-motion";
import {
  Accordion,
  AccordionItem,
  AccordionTrigger,
  AccordionContent,
} from "@/components/ui/accordion";

const faqs = [
  {
    question: "O que exatamente o Cyphron monitora?",
    answer:
      "O Cyphron monitora uptime, certificados SSL, registros DNS, presença em blacklists, vulnerabilidades conhecidas (CVEs), logs de acesso e eventos de segurança do Cloudflare — tudo de forma contínua, 24 horas por dia, com 11+ tipos de monitoramento.",
  },
  {
    question: "Preciso de uma equipe técnica para usar?",
    answer:
      "Não. A plataforma foi desenhada para ser usada por qualquer pessoa. Os relatórios são gerados em linguagem simples pela IA, em português. O painel mostra um score visual de 0 a 100 que resume a situação da sua empresa. Nós configuramos tudo para você.",
  },
  {
    question: "Qual é o tempo para começar a ver resultados?",
    answer:
      "Em 24 horas o monitoramento já está ativo e os primeiros alertas começam a chegar. Em 48 horas você recebe o primeiro relatório com análise da IA. Em uma semana já tem dados suficientes para uma visão completa da sua postura de segurança.",
  },
  {
    question: "O Cyphron substitui um pentest?",
    answer:
      "Não, e não pretende. Pentest é um snapshot — testa o que pode ser explorado em um momento específico. Cyphron é monitoramento contínuo — vigia o que existe 24/7. São complementares. Cyphron te mostra o dia a dia; pentest te mostra as portas abertas.",
  },
  {
    question: "Meus dados ficam seguros na plataforma?",
    answer:
      "Sim. Utilizamos isolamento de dados por tenant, criptografia e controle de acesso rigoroso. Operadores da plataforma nunca têm acesso aos dados de segurança dos clientes — isso é uma garantia arquitetural, não só uma política. O Cyphron foi projetado desde o início com conformidade à LGPD.",
  },
  {
    question: "Como funciona a contratação?",
    answer:
      "Você entra em contato com nosso consultor, que entende sua necessidade e configura todo o ambiente de monitoramento. Quando estiver pronto, você recebe um convite por e-mail para acessar seu painel personalizado. Sem burocracia, sem instalação.",
  },
  {
    question: "O que acontece se o Cyphron detectar uma ameaça?",
    answer:
      "Você recebe alertas automáticos classificados por severidade (crítico, alto, médio, baixo). O relatório da IA explica o que foi encontrado em linguagem simples e recomenda ações. Nós alertamos — você ou um especialista toma a ação de remediação.",
  },
];

export function FAQAccordion() {
  return (
    <section id="faq" className="py-24 md:py-32 px-6 relative">
      {/* Thin green separator at top */}
      <div
        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
        style={{ background: "linear-gradient(90deg, transparent 10%, rgba(0,200,83,0.2) 50%, transparent 90%)" }}
        aria-hidden="true"
      />
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-80px" }}
        transition={{ duration: 0.3 }}
        className="max-w-3xl mx-auto relative z-10"
      >
        {/* Section header */}
        <div className="text-center mb-14">
          <p className="text-[11px] font-semibold text-[#00C853] uppercase tracking-[0.2em] mb-4">
            FAQ
          </p>
          <h2 className="text-[clamp(1.5rem,3.5vw,2.25rem)] font-extrabold text-[#F8FAFC] leading-tight tracking-tight">
            Perguntas Frequentes
          </h2>
        </div>

        <Accordion type="single" collapsible className="space-y-2.5">
          {faqs.map((faq, index) => (
            <AccordionItem
              key={index}
              value={`faq-${index}`}
              className="rounded-xl border border-white/[0.06] bg-white/[0.02] px-6 transition-all duration-300 data-[state=open]:border-[#00C853]/15 data-[state=open]:bg-white/[0.03] data-[state=open]:border-l-[2px] data-[state=open]:border-l-[#00C853]/50"
            >
              <AccordionTrigger className="text-[15px] font-semibold text-[#F8FAFC] hover:no-underline py-5 text-left">
                {faq.question}
              </AccordionTrigger>
              <AccordionContent className="text-[14px] text-[#94A3B8] leading-relaxed pb-5">
                {faq.answer}
              </AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </motion.div>
    </section>
  );
}
