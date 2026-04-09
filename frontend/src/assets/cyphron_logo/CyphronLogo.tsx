import React from "react";

interface CyphronLogoProps extends React.SVGProps<SVGSVGElement> {
  variant?: "icon" | "full" | "vertical";
  width?: number;
}

export default function CyphronLogo({ variant = "icon", width = 40, className = "", ...props }: CyphronLogoProps) {

  const Icon = (
    <svg
      width={width}
      viewBox="0 0 250 250"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={`shrink-0 ${className}`}
      {...props}
    >
      <defs>
        <linearGradient id="cyphron-icon-grad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#00FFB2" />
          <stop offset="50%" stopColor="#00C853" />
          <stop offset="100%" stopColor="#001A00" />
        </linearGradient>
      </defs>
      <g transform="translate(40, 40)">
        <rect x="0" y="0" width="80" height="80" rx="14" fill="url(#cyphron-icon-grad)" opacity="1" />
        <rect x="90" y="0" width="80" height="80" rx="14" fill="url(#cyphron-icon-grad)" opacity="0.65" />
        <rect x="0" y="90" width="80" height="80" rx="14" fill="url(#cyphron-icon-grad)" opacity="0.4" />
        <rect x="90" y="90" width="80" height="80" rx="14" fill="url(#cyphron-icon-grad)" opacity="0.2" />
      </g>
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
          <span className="text-[9px] font-semibold uppercase tracking-[0.3em] text-[#00FFB2] mt-1">
            AIOps Cybersecurity
          </span>
        </div>
      </div>
    );
  }

  if (variant === "vertical") {
    return (
      <div className="flex flex-col items-center justify-center gap-6">
        <div className="relative">
          <div className="absolute inset-0 bg-[#00FFB2]/30 blur-[40px] rounded-full scale-[1.8]"></div>
          <div className="relative z-10 scale-[2] transform transition-transform hover:scale-[2.1] duration-500">
            {Icon}
          </div>
        </div>
        <div className="flex flex-col items-center text-center mt-8">
          <span className="font-heading text-4xl font-black tracking-[0.3em] text-text-primary leading-none ml-4">
            CYPHRON
          </span>
          <span className="text-[11px] font-mono font-bold uppercase tracking-[0.4em] text-[#00FFB2] mt-3 ml-3 opacity-90">
            AIOps Cybersecurity
          </span>
        </div>
      </div>
    );
  }

  return null;
}
