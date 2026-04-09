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
      "O Cyphron monitora uptime, certificados SSL, registros DNS, presença em blacklists e a postura de segurança geral dos seus domínios e endpoints — tudo de forma contínua, 24 horas por dia.",
  },
  {
    question: "Preciso de conhecimento técnico para usar?",
    answer:
      "Não. A plataforma foi desenhada para ser usada por qualquer pessoa. Os relatórios são gerados em linguagem simples pela IA, e o painel mostra um score visual de 0 a 100 que resume a situação da sua empresa.",
  },
  {
    question: "Como funciona o relatório em PDF?",
    answer:
      "Todo mês, o Cyphron gera automaticamente um relatório completo em PDF com a análise de segurança do período. O texto é escrito pela IA em linguagem acessível — sem jargão técnico.",
  },
  {
    question: "Meus dados estão seguros? E a LGPD?",
    answer:
      "Sim. Utilizamos criptografia, isolamento de dados por tenant e seguimos as melhores práticas de segurança. O Cyphron foi projetado desde o início com conformidade à LGPD.",
  },
  {
    question: "Como funciona a contratação?",
    answer:
      "Você entra em contato com nosso consultor, que configura todo o ambiente de monitoramento para sua empresa. Quando estiver pronto, você recebe um convite por e-mail para acessar seu painel personalizado.",
  },
];

export function FAQAccordion() {
  return (
    <section className="py-32 px-6">
      <div className="max-w-3xl mx-auto">
        <h2 className="text-2xl font-bold text-[#F8FAFC] text-center mb-16">
          Perguntas Frequentes
        </h2>
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ delay: 0.1 }}
        >
          <Accordion type="single" collapsible>
            {faqs.map((faq, index) => (
              <AccordionItem
                key={index}
                value={`faq-${index}`}
                className="bg-[#0D1117] border border-white/10 rounded-xl mb-3 px-6 not-last:border-b-0"
              >
                <AccordionTrigger className="text-base font-bold text-[#F8FAFC] hover:no-underline py-4">
                  {faq.question}
                </AccordionTrigger>
                <AccordionContent className="text-base text-[#94A3B8] leading-relaxed pb-4">
                  {faq.answer}
                </AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </motion.div>
      </div>
    </section>
  );
}
