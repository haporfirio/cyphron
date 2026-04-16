import { useState } from "react";
import { motion } from "framer-motion";
import { Send, Loader2, CheckCircle } from "lucide-react";

const fadeUp = {
  initial: { opacity: 0, y: 16 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: "-80px" },
};

export function CTAFinal() {
  const [formData, setFormData] = useState({
    name: "",
    email: "",
    phone: "",
    website: "",
    employees: "",
    message: "",
  });
  const [submitted, setSubmitted] = useState(false);
  const [sending, setSending] = useState(false);

  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>
  ) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSending(true);

    // Simulate brief delay for UX (form is a visual placeholder per D-03)
    await new Promise((r) => setTimeout(r, 400));
    setSending(false);
    setSubmitted(true);
  };

  const inputClass =
    "w-full bg-white/[0.03] border border-white/[0.08] rounded-lg px-4 py-3 text-[14px] text-[#F8FAFC] placeholder:text-[#475569] focus:outline-none focus:border-[#00C853]/50 focus:bg-white/[0.04] focus:shadow-[0_0_12px_rgba(0,200,83,0.08)] transition-all duration-200";

  return (
    <section id="contato" className="py-24 md:py-32 px-6 relative">
      {/* Thin green separator at top */}
      <div
        className="absolute top-0 left-0 right-0 h-px pointer-events-none"
        style={{ background: "linear-gradient(90deg, transparent 10%, rgba(0,200,83,0.2) 50%, transparent 90%)" }}
        aria-hidden="true"
      />
      {/* Subtle ambient glow — top-left */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background: "radial-gradient(ellipse 40% 40% at 20% 20%, rgba(0,200,83,0.05) 0%, transparent 60%)",
        }}
        aria-hidden="true"
      />
      <div className="max-w-6xl mx-auto relative z-10">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 lg:gap-16 items-start">
          {/* Left — copy */}
          <div>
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
            <p className="text-[13px] text-[#64748B]">
              Preencha o formulário ao lado e entraremos em contato em breve.
            </p>
          </div>

          {/* Right — form */}
          <motion.div
            {...fadeUp}
            transition={{ duration: 0.3 }}
          >
            {submitted ? (
              <div className="rounded-xl border border-[#00C853]/20 bg-[#00C853]/[0.04] p-8 text-center">
                <div className="w-12 h-12 rounded-full bg-[#00C853]/10 flex items-center justify-center mx-auto mb-4">
                  <CheckCircle className="w-5 h-5 text-[#00C853]" />
                </div>
                <h3 className="font-heading text-lg font-bold text-[#F8FAFC] mb-2">
                  Mensagem enviada!
                </h3>
                <p className="text-[14px] text-[#94A3B8]">
                  Entraremos em contato em breve pelo email informado.
                </p>
              </div>
            ) : (
              <form
                onSubmit={handleSubmit}
                className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-7 space-y-4"
              >
                <p className="text-[13px] font-medium text-[#64748B] mb-2">
                  Deixe seus dados que entraremos em contato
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
                    type="email"
                    name="email"
                    placeholder="E-mail"
                    required
                    value={formData.email}
                    onChange={handleChange}
                    className={inputClass}
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <input
                    type="tel"
                    name="phone"
                    placeholder="Telefone"
                    required
                    value={formData.phone}
                    onChange={handleChange}
                    className={inputClass}
                  />
                  <input
                    type="url"
                    name="website"
                    placeholder="Site da empresa"
                    value={formData.website}
                    onChange={handleChange}
                    className={inputClass}
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <select
                    name="employees"
                    required
                    value={formData.employees}
                    onChange={handleChange}
                    className={`${inputClass} ${!formData.employees ? "!text-[#475569]" : ""}`}
                  >
                    <option value="" disabled style={{ background: "#0f172a", color: "#475569" }}>Nº de colaboradores</option>
                    <option value="1-10" style={{ background: "#0f172a", color: "#F8FAFC" }}>1 – 10</option>
                    <option value="11-50" style={{ background: "#0f172a", color: "#F8FAFC" }}>11 – 50</option>
                    <option value="51-200" style={{ background: "#0f172a", color: "#F8FAFC" }}>51 – 200</option>
                    <option value="200+" style={{ background: "#0f172a", color: "#F8FAFC" }}>200+</option>
                  </select>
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
                  className="w-full flex items-center justify-center gap-2 bg-[#00C853] hover:bg-[#00B548] text-[#001A00] font-bold py-3 text-sm rounded-lg transition-all duration-300 shadow-[0_0_16px_rgba(0,200,83,0.15)] hover:shadow-[0_0_30px_rgba(0,200,83,0.3)] hover:scale-[1.01] disabled:opacity-50"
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
