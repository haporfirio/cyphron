import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { MessageCircle } from "lucide-react";

const WHATSAPP_URL = "https://wa.me/5511999999999";

export function CTAFinal() {
  return (
    <section className="py-32 px-6">
      <div className="max-w-4xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="bg-gradient-to-br from-[#0B1221] to-[#0A1024] border border-white/10 rounded-2xl p-12 text-center"
        >
          <h2 className="text-2xl font-bold text-[#F8FAFC] mb-4">
            Pronto para proteger sua empresa?
          </h2>
          <p className="text-base text-[#94A3B8] max-w-2xl mx-auto mb-8">
            Fale com nosso consultor e descubra como o Cyphron pode simplificar
            a seguranca da sua empresa.
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Button
              asChild
              className="bg-[#0066FF] hover:bg-[#0066FF]/90 text-white font-semibold px-8 py-4 text-base rounded-lg h-auto"
            >
              <a
                href={WHATSAPP_URL}
                target="_blank"
                rel="noopener noreferrer"
              >
                Solicitar Demonstracao
              </a>
            </Button>
            <Button
              asChild
              variant="ghost"
              className="text-[#94A3B8] hover:text-[#F8FAFC] h-auto px-6 py-4 text-base"
            >
              <a
                href={WHATSAPP_URL}
                target="_blank"
                rel="noopener noreferrer"
              >
                <MessageCircle className="w-4 h-4 mr-2" />
                Falar pelo WhatsApp
              </a>
            </Button>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
