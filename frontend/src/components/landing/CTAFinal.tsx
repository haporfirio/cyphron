import { useState } from "react";
import { motion } from "framer-motion";
import { MessageCircle, Send, Loader2 } from "lucide-react";

const WHATSAPP_URL = "https://wa.me/5511999999999";

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: "-60px" },
};

export function CTAFinal() {
  const [formData, setFormData] = useState({
    name: "",
    company: "",
    email: "",
    phone: "",
    message: "",
  });
  const [submitted, setSubmitted] = useState(false);
  const [sending, setSending] = useState(false);

  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>
  ) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSending(true);

    // Build WhatsApp message with form data as fallback
    const text = encodeURIComponent(
      `Olá! Meu nome é ${formData.name}${formData.company ? ` da empresa ${formData.company}` : ""}. Gostaria de saber mais sobre o Cyphron.${formData.message ? `\n\n${formData.message}` : ""}`
    );
    const whatsappLink = `${WHATSAPP_URL}?text=${text}`;

    // Simulate brief delay for UX
    await new Promise((r) => setTimeout(r, 400));
    setSending(false);
    setSubmitted(true);

    // Open WhatsApp with pre-filled message
    window.open(whatsappLink, "_blank", "noopener,noreferrer");
  };

  const inputClass =
    "w-full bg-white/[0.03] border border-white/[0.08] rounded-lg px-4 py-3 text-[14px] text-[#F8FAFC] placeholder:text-[#475569] focus:outline-none focus:border-[#00C853]/40 focus:bg-white/[0.04] transition-colors duration-200";

  return (
    <section id="contato" className="py-24 md:py-32 px-6">
      <div className="max-w-6xl mx-auto">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 lg:gap-16 items-start">
          {/* Left — copy + WhatsApp */}
          <motion.div {...fadeUp} transition={{ duration: 0.5 }}>
            <p className="text-[11px] font-semibold text-[#00C853] uppercase tracking-[0.2em] mb-4">
              Vamos Conversar
            </p>
            <h2 className="text-[clamp(1.5rem,3.5vw,2.25rem)] font-extrabold text-[#F8FAFC] leading-tight tracking-tight mb-4">
              Pronto para proteger sua empresa?
            </h2>
            <p className="text-[15px] text-[#94A3B8] leading-relaxed mb-8 max-w-md">
              Fale com nosso consultor e descubra como o Cyphron pode
              simplificar a segurança da sua empresa. Sem compromisso, sem
              jargão técnico.
            </p>

            <a
              href={WHATSAPP_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2.5 bg-[#00C853] hover:bg-[#00B548] text-[#001A00] font-bold px-6 py-3.5 text-sm rounded-lg transition-all duration-300 shadow-[0_0_24px_rgba(0,200,83,0.15)] hover:shadow-[0_0_32px_rgba(0,200,83,0.25)] hover:-translate-y-px"
            >
              <MessageCircle className="w-4 h-4" />
              Falar pelo WhatsApp
            </a>

            <p className="mt-4 text-[12px] text-[#475569]">
              Resposta em até 2 horas em horário comercial
            </p>
          </motion.div>

          {/* Right — form */}
          <motion.div
            {...fadeUp}
            transition={{ duration: 0.5, delay: 0.1 }}
          >
            {submitted ? (
              <div className="rounded-xl border border-[#00C853]/20 bg-[#00C853]/[0.04] p-8 text-center">
                <div className="w-12 h-12 rounded-full bg-[#00C853]/10 flex items-center justify-center mx-auto mb-4">
                  <MessageCircle className="w-5 h-5 text-[#00C853]" />
                </div>
                <h3 className="font-heading text-lg font-bold text-[#F8FAFC] mb-2">
                  Mensagem enviada!
                </h3>
                <p className="text-[14px] text-[#94A3B8]">
                  Entraremos em contato em breve. Se preferir, continue a
                  conversa pelo WhatsApp que acabou de abrir.
                </p>
              </div>
            ) : (
              <form
                onSubmit={handleSubmit}
                className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-7 space-y-4"
              >
                <p className="text-[13px] font-medium text-[#64748B] mb-2">
                  Ou deixe seus dados que entraremos em contato
                </p>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <input
                    type="text"
                    name="name"
                    placeholder="Seu nome"
                    required
                    value={formData.name}
                    onChange={handleChange}
                    className={inputClass}
                  />
                  <input
                    type="text"
                    name="company"
                    placeholder="Empresa"
                    value={formData.company}
                    onChange={handleChange}
                    className={inputClass}
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <input
                    type="email"
                    name="email"
                    placeholder="E-mail"
                    required
                    value={formData.email}
                    onChange={handleChange}
                    className={inputClass}
                  />
                  <input
                    type="tel"
                    name="phone"
                    placeholder="Telefone (opcional)"
                    value={formData.phone}
                    onChange={handleChange}
                    className={inputClass}
                  />
                </div>

                <textarea
                  name="message"
                  placeholder="Conte brevemente sua necessidade (opcional)"
                  rows={3}
                  value={formData.message}
                  onChange={handleChange}
                  className={`${inputClass} resize-none`}
                />

                <button
                  type="submit"
                  disabled={sending}
                  className="w-full flex items-center justify-center gap-2 bg-white/[0.06] hover:bg-white/[0.1] border border-white/[0.08] hover:border-white/[0.15] text-[#F8FAFC] font-semibold py-3 text-sm rounded-lg transition-all duration-200 disabled:opacity-50"
                >
                  {sending ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Send className="w-3.5 h-3.5" />
                  )}
                  {sending ? "Enviando..." : "Enviar Mensagem"}
                </button>
              </form>
            )}
          </motion.div>
        </div>
      </div>
    </section>
  );
}
