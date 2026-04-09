import { Joyride, type Step, type CallBackProps, STATUS } from "react-joyride";

const TOUR_STEPS: Step[] = [
  {
    target: "[data-tour='score']",
    content: "Aqui esta seu Score de Seguranca. Quanto mais alto, mais protegida esta sua empresa.",
    disableBeacon: true,
  },
  {
    target: "[data-tour='alerts']",
    content: "Alertas aparecem aqui quando detectamos algo no seu dominio. Voce sera notificado por email tambem.",
  },
  {
    target: "[data-tour='ai-summary']",
    content: "Resumos da IA explicam o que aconteceu em linguagem simples, sem jargao tecnico.",
  },
  {
    target: "[data-tour='settings']",
    content: "Configure suas preferencias de notificacao e dados do perfil aqui.",
  },
];

interface GuidedTourProps {
  run: boolean;
  onFinish: () => void;
}

export function GuidedTour({ run, onFinish }: GuidedTourProps) {
  function handleCallback(data: CallBackProps) {
    if (data.status === STATUS.FINISHED || data.status === STATUS.SKIPPED) {
      onFinish();
    }
  }

  return (
    <Joyride
      steps={TOUR_STEPS}
      run={run}
      continuous
      showProgress
      showSkipButton
      scrollToFirstStep
      disableOverlayClose
      locale={{
        back: "Voltar",
        close: "Fechar",
        last: "Concluir",
        next: "Proximo passo",
        skip: "Pular tour",
      }}
      styles={{
        options: {
          primaryColor: "#00C853",
          zIndex: 10000,
        },
        tooltip: {
          borderRadius: 16,
        },
        overlay: {
          backgroundColor: "rgba(0,0,0,0.7)",
        },
        beacon: {
          display: "inline-block",
        },
        beaconInner: {
          backgroundColor: "#00C853",
        },
        beaconOuter: {
          borderColor: "#00C853",
          backgroundColor: "rgba(0,200,83,0.15)",
        },
      }}
      callback={handleCallback}
    />
  );
}
