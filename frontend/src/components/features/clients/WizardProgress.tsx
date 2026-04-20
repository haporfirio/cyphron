import { Check } from "lucide-react";

interface WizardProgressProps {
  currentStep: 1 | 2 | 3;
}

const STEPS = [
  { number: 1, label: "Informações" },
  { number: 2, label: "Monitoramento" },
  { number: 3, label: "Configuração" },
];

export function WizardProgress({ currentStep }: WizardProgressProps) {
  return (
    <div className="flex items-center justify-center gap-0 mb-8">
      {STEPS.map((step, index) => {
        const isCompleted = step.number < currentStep;
        const isCurrent = step.number === currentStep;
        return (
          <div key={step.number} className="flex items-center">
            {/* Step circle */}
            <div className="flex flex-col items-center">
              <div
                className={`flex items-center justify-center w-9 h-9 rounded-full text-sm font-medium transition-colors ${
                  isCompleted
                    ? "bg-[#84FF00] text-white"
                    : isCurrent
                      ? "border-2 border-[#84FF00] text-[#84FF00] bg-transparent"
                      : "border-2 border-[#2a3a52] text-[#6a8099] bg-transparent"
                }`}
              >
                {isCompleted ? <Check className="w-4 h-4" /> : step.number}
              </div>
              <span
                className={`mt-2 text-xs ${
                  isCurrent ? "text-[#84FF00] font-medium" : "text-[#6a8099]"
                }`}
              >
                {step.label}
              </span>
            </div>
            {/* Connector line */}
            {index < STEPS.length - 1 && (
              <div
                className={`w-16 h-0.5 mx-2 mb-5 ${
                  step.number < currentStep ? "bg-[#84FF00]" : "bg-[#2a3a52]"
                }`}
              />
            )}
          </div>
        );
      })}
    </div>
  );
}
