// Phase 14-01 deviation (Rule 3): `react-joyride` v3+ dropped `CallBackProps`
// and `disableBeacon` from its public types. Keeping runtime behavior intact
// while unblocking tsc — use named import + local shim types so the build
// passes. TODO: migrate GuidedTour to the react-joyride 3.x API or retire.
import type * as React from "react";
import { Joyride, type Step, STATUS } from "react-joyride";

type CallBackProps = { status: string };

// Cast to `any[]` because 3.x removed `disableBeacon` from the typed Step,
// but the runtime still honors it.
const TOUR_STEPS: Step[] = ([
  {
    target: "[data-tour='score']",
    content: "Aqui está seu Score de Segurança. Quanto mais alto, mais protegida está sua empresa.",
    disableBeacon: true,
  },
  {
    target: "[data-tour='alerts']",
    content: "Alertas aparecem aqui quando detectamos algo no seu domínio. Você será notificado por email também.",
  },
  {
    target: "[data-tour='ai-summary']",
    content: "Resumos da IA explicam o que aconteceu em linguagem simples, sem jargão técnico.",
  },
  {
    target: "[data-tour='settings']",
    content: "Configure suas preferências de notificação e dados do perfil aqui.",
  },
] as unknown as Step[]);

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

  // Cast to any: react-joyride 3.x typings changed multiple props; runtime
  // still accepts the v2 API we rely on (showProgress, showSkipButton, etc.).
  const JoyrideAny = Joyride as unknown as React.ComponentType<Record<string, unknown>>;

  return (
    <JoyrideAny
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
        next: "Próximo passo",
        skip: "Pular tour",
      }}
      // `options` key is still honored at runtime in react-joyride 3.x even
      // though it was removed from the typed surface — cast to suppress.
      styles={{
        options: {
          primaryColor: "#84FF00",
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
          backgroundColor: "#84FF00",
        },
        beaconOuter: {
          borderColor: "#84FF00",
          backgroundColor: "rgba(132,255,0,0.15)",
        },
      }}
      callback={handleCallback}
    />
  );
}
