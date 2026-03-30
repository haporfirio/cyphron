import React from "react";

interface CyphronLogoProps extends React.SVGProps<SVGSVGElement> {
  variant?: "icon" | "full" | "vertical";
  width?: number;
}

export default function CyphronLogo({ variant = "icon", width = 40, className = "", ...props }: CyphronLogoProps) {

  // O Novo Símbolo: "C" Geométrico Fatiado (Estilo Datarostr)
  const Icon = (
    <svg
      width={width}
      viewBox="0 0 48 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={`shrink-0 ${className}`}
      {...props}
    >
      <defs>
        {/* Gradiente Neon Vibrante (Electric Blue para Neon Cyan) */}
        <linearGradient id="neon-slice-grad" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse">
          <stop stopColor="#0066FF" /> {/* Electric Blue */}
          <stop offset="1" stopColor="#00E5FF" /> {/* Neon Cyan */}
        </linearGradient>

        {/* Máscara para criar o corte (slice) perfeito na forma */}
        <mask id="slice-mask">
          <rect width="48" height="48" fill="white" />
          {/* O corte diagonal. strokeWidth=3.5 controla a espessura do vão */}
          <line x1="0" y1="40" x2="40" y2="0" stroke="black" strokeWidth="3.5" />
        </mask>
      </defs>

      {/*
        A Forma Base:
        Um "C" maciço com bordas esquerdas arredondadas e um recorte
        interno em formato de seta (chevron) de exatos 45 graus.
      */}
      <path
        d="M 39 8
           L 19 8
           A 10 10 0 0 0 9 18
           L 9 30
           A 10 10 0 0 0 19 40
           L 39 40
           L 23 24
           Z"
        fill="url(#neon-slice-grad)"
        mask="url(#slice-mask)"
      />
    </svg>
  );

  if (variant === "icon") return Icon;

  if (variant === "full") {
    return (
      <div className="flex items-center gap-3">
        {Icon}
        <div className="flex flex-col">
          <span className="font-heading text-xl font-bold tracking-[0.2em] text-text-primary leading-none">
            CYPHRON
          </span>
          <span className="text-[9px] font-semibold uppercase tracking-[0.3em] text-[#00E5FF] mt-1">
            AIOps Cybersecurity
          </span>
        </div>
      </div>
    );
  }

  // Versão para a Tela de Login (Vertical)
  if (variant === "vertical") {
    return (
      <div className="flex flex-col items-center justify-center gap-6">
        <div className="relative">
          {/* Brilho neon de fundo harmonizando com o novo gradiente */}
          <div className="absolute inset-0 bg-[#0066FF]/30 blur-[40px] rounded-full scale-[1.8]"></div>
          <div className="relative z-10 scale-[2] transform transition-transform hover:scale-[2.1] duration-500">
            {Icon}
          </div>
        </div>
        <div className="flex flex-col items-center text-center mt-8">
          <span className="font-heading text-4xl font-black tracking-[0.3em] text-text-primary leading-none ml-4">
            CYPHRON
          </span>
          <span className="text-[11px] font-mono font-bold uppercase tracking-[0.4em] text-[#00E5FF] mt-3 ml-3 opacity-90">
            AIOps Cybersecurity
          </span>
        </div>
      </div>
    );
  }

  return null;
}
