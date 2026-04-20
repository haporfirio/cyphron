import type { ReactNode } from "react";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import {
  LayoutDashboard,
  Bell,
  ShieldAlert,
  BrainCircuit,
  ShieldCheck,
  FileText,
  Settings,
  Activity,
  Lock,
  Globe,
  Ban,
  Gauge,
  BookOpen,
  LifeBuoy,
} from "lucide-react";

type AccentColor = "#84FF00" | "#0066FF" | "#F59E0B" | "#EF4444" | "#94A3B8";

interface HelpItem {
  value: string;
  title: string;
  icon: React.ElementType;
  accent: AccentColor;
  body: ReactNode;
}

const navigationItems: HelpItem[] = [
  {
    value: "overview",
    title: "Visão Geral",
    icon: LayoutDashboard,
    accent: "#84FF00",
    body: (
      <>
        <p>
          Ponto de partida do painel. Mostra o <strong>score de segurança</strong>{" "}
          consolidado do seu ambiente, a tendência das últimas semanas e os
          principais indicadores (alertas abertos, ativos monitorados,
          vulnerabilidades em aberto).
        </p>
        <p>
          <strong>O que checar primeiro:</strong> se o score está verde (acima
          de 70), o ambiente está saudável. Se estiver amarelo ou vermelho, vá
          direto na aba <em>Alertas</em> para entender o motivo.
        </p>
      </>
    ),
  },
  {
    value: "alerts",
    title: "Alertas",
    icon: Bell,
    accent: "#EF4444",
    body: (
      <>
        <p>
          Lista de eventos de segurança detectados: SSL expirando, site fora
          do ar, IP listado em blacklist, tentativa de brute force, pico de
          tráfego anômalo, etc.
        </p>
        <p>
          <strong>Severidades:</strong>
        </p>
        <ul className="list-disc pl-5 text-sm text-gray-300 space-y-1">
          <li>
            <span className="text-[#EF4444] font-semibold">Crítico</span> — ação
            imediata (ex.: site fora do ar, brute force ativo).
          </li>
          <li>
            <span className="text-[#F59E0B] font-semibold">Alto</span> — resolver
            nas próximas horas (ex.: SSL vencendo em 7 dias).
          </li>
          <li>
            <span className="text-[#0066FF] font-semibold">Médio</span> — acompanhar
            e planejar correção (ex.: CVE de severidade média).
          </li>
          <li>
            <span className="text-gray-400 font-semibold">Baixo</span> — informativo.
          </li>
        </ul>
        <p>
          <strong>O que fazer:</strong> abra o alerta, leia a descrição e
          aplique a ação recomendada. Se for infraestrutura que não depende de
          você, encaminhe pro seu operador Cyphron junto com o ID do alerta.
        </p>
      </>
    ),
  },
  {
    value: "vulns",
    title: "Vulnerabilidades",
    icon: ShieldAlert,
    accent: "#F59E0B",
    body: (
      <>
        <p>
          Lista de <strong>CVEs</strong> (Common Vulnerabilities and Exposures)
          encontradas nos serviços que você expõe na internet. Cada CVE é uma
          falha conhecida catalogada publicamente com pontuação de
          severidade (CVSS de 0 a 10).
        </p>
        <p>
          <strong>Como agir:</strong> priorize CVEs com CVSS ≥ 7.0 que tenham
          patch disponível. Se for uma versão antiga de um software (ex.:
          Nginx 1.18), a correção geralmente é atualizar para a versão
          recomendada.
        </p>
      </>
    ),
  },
  {
    value: "ai-summaries",
    title: "Resumos AI",
    icon: BrainCircuit,
    accent: "#0066FF",
    body: (
      <>
        <p>
          Textos gerados por IA que traduzem os eventos técnicos em linguagem
          de negócio. Dois tipos:
        </p>
        <ul className="list-disc pl-5 text-sm text-gray-300 space-y-1">
          <li>
            <strong>Resumo diário:</strong> gerado todo dia às 06:00, consolida
            o que aconteceu nas últimas 24h.
          </li>
          <li>
            <strong>Advisor mensal:</strong> gerado no dia 1 de cada mês, traz
            as 5 prioridades de segurança do próximo mês baseadas na tendência
            do score e nos incidentes recentes.
          </li>
        </ul>
        <p>
          <strong>Como usar:</strong> leia o resumo diário pela manhã (5 min) e
          o advisor mensal para planejamento. O objetivo é que você não precise
          decifrar logs técnicos para entender sua postura de segurança.
        </p>
      </>
    ),
  },
  {
    value: "lgpd",
    title: "LGPD",
    icon: ShieldCheck,
    accent: "#84FF00",
    body: (
      <>
        <p>
          Mapeamento de cada artigo da LGPD relevante aos seus controles
          técnicos. Mostra se sua operação está <em>conforme</em>,{" "}
          <em>parcial</em> ou <em>não conforme</em> em cada requisito.
        </p>
        <p>
          <strong>Quando abrir:</strong> antes de auditoria, renovação de
          contrato com cliente grande, ou quando a ANPD fizer uma varredura no
          seu setor. Os status refletem monitoramento em tempo real — um
          item vira "não conforme" automaticamente se um controle falha.
        </p>
      </>
    ),
  },
  {
    value: "reports",
    title: "Relatórios",
    icon: FileText,
    accent: "#0066FF",
    body: (
      <>
        <p>
          Relatórios mensais em PDF consolidando todos os eventos, score,
          alertas resolvidos e recomendações. Bons para apresentar em reunião
          de diretoria, enviar a clientes que exigem evidência de segurança,
          ou arquivar para compliance.
        </p>
        <p>
          <strong>Quando gerado:</strong> automaticamente no dia 1 de cada mês
          (relatório do mês anterior). Fica disponível aqui para download.
        </p>
      </>
    ),
  },
  {
    value: "settings",
    title: "Configurações",
    icon: Settings,
    accent: "#94A3B8",
    body: (
      <>
        <p>
          Seu perfil, canais de notificação e preferências. Ative ou desative
          alertas por e-mail, ajuste o horário de envio do resumo diário, altere
          sua senha.
        </p>
        <p>
          <strong>Recomendação:</strong> mantenha os alertas por e-mail ligados
          para severidade "Alto" e "Crítico" no mínimo — são os que exigem
          ação rápida fora do painel.
        </p>
      </>
    ),
  },
];

const conceptItems: HelpItem[] = [
  {
    value: "uptime",
    title: "Uptime",
    icon: Activity,
    accent: "#84FF00",
    body: (
      <>
        <p>
          Uptime é o percentual de tempo em que seu site/API está respondendo
          a requisições. Um site em "100% de uptime" nunca caiu no período
          medido.
        </p>
        <p>
          <strong>Como monitoramos:</strong> a cada 3 minutos, enviamos uma
          requisição HTTP para cada endpoint cadastrado. Se falhar 2x
          seguidas, abrimos um alerta crítico.
        </p>
        <p>
          <strong>Por que importa:</strong> site fora do ar = vendas perdidas,
          clientes insatisfeitos, queda de SEO no Google.
        </p>
      </>
    ),
  },
  {
    value: "ssl",
    title: "SSL / TLS",
    icon: Lock,
    accent: "#0066FF",
    body: (
      <>
        <p>
          SSL/TLS é o certificado que garante que a conexão entre o navegador e
          seu servidor é criptografada (cadeado verde no navegador). Todo
          certificado tem uma data de expiração.
        </p>
        <p>
          <strong>Como monitoramos:</strong> uma vez por dia verificamos a
          validade dos certificados de todos os seus domínios. Avisamos 30, 14
          e 7 dias antes do vencimento.
        </p>
        <p>
          <strong>Por que importa:</strong> certificado expirado quebra o site
          inteiro no navegador do cliente (tela vermelha de "site não seguro").
          Renovação é automática se usar Let's Encrypt ou Cloudflare — mas
          certificados pagos precisam ser renovados manualmente.
        </p>
      </>
    ),
  },
  {
    value: "domain",
    title: "Domínio & DNS",
    icon: Globe,
    accent: "#F59E0B",
    body: (
      <>
        <p>
          Seu domínio (ex.: `minhaempresa.com.br`) é alugado junto a um
          registrador. Se o pagamento atrasar, o domínio é liberado e qualquer
          um pode comprar — aí você perde o site e o e-mail corporativo
          juntos.
        </p>
        <p>
          <strong>Como monitoramos:</strong> uma vez por dia consultamos o
          WHOIS do seu domínio para ver a data de expiração e detectamos
          mudanças suspeitas nos servidores de DNS (sequestro).
        </p>
        <p>
          <strong>Por que importa:</strong> perder o domínio é o pior
          incidente possível para uma empresa pequena — recuperar pode levar
          semanas ou ser impossível.
        </p>
      </>
    ),
  },
  {
    value: "dnsbl",
    title: "DNSBL (Blacklist)",
    icon: Ban,
    accent: "#EF4444",
    body: (
      <>
        <p>
          DNSBL (DNS-based Blackhole List) é uma lista pública de IPs
          conhecidos por enviar spam ou fazer ataques. Provedores de e-mail
          como Gmail e Outlook consultam essas listas antes de aceitar uma
          mensagem.
        </p>
        <p>
          <strong>Como monitoramos:</strong> uma vez por hora verificamos se
          os IPs do seu servidor estão em listas como Spamhaus, Barracuda,
          SORBS. Se aparecer, avisamos imediatamente.
        </p>
        <p>
          <strong>Por que importa:</strong> se seu IP cai numa blacklist,
          e-mails saindo do seu servidor começam a cair direto no spam (ou
          serem rejeitados). Impacto imediato em e-mail transacional,
          cobranças, newsletters.
        </p>
      </>
    ),
  },
  {
    value: "score",
    title: "Score de Segurança",
    icon: Gauge,
    accent: "#84FF00",
    body: (
      <>
        <p>
          Nota de 0 a 100 que resume sua postura de segurança em um número só.
          Cada área (uptime, SSL, DNS, CVEs, alertas ativos) contribui com um
          peso — o score cai quando algo quebra e sobe quando você corrige.
        </p>
        <p>
          <strong>Faixas:</strong>
        </p>
        <ul className="list-disc pl-5 text-sm text-gray-300 space-y-1">
          <li>
            <span className="text-[#84FF00] font-semibold">70–100</span> —
            saudável, operação normal.
          </li>
          <li>
            <span className="text-[#F59E0B] font-semibold">40–69</span> —
            atenção, há problemas abertos pra resolver.
          </li>
          <li>
            <span className="text-[#EF4444] font-semibold">0–39</span> —
            crítico, abra a aba Alertas agora.
          </li>
        </ul>
        <p>
          <strong>Como melhorar:</strong> resolva os alertas abertos. Cada
          alerta crítico resolvido costuma devolver 5–15 pontos dependendo
          do tipo.
        </p>
      </>
    ),
  },
];

function SectionHeader({
  icon: Icon,
  title,
  description,
}: {
  icon: React.ElementType;
  title: string;
  description: string;
}) {
  return (
    <div className="flex items-start gap-3 mb-5">
      <div className="flex size-10 items-center justify-center rounded-lg bg-[#84FF00]/10 border border-[#84FF00]/20 shrink-0">
        <Icon className="size-5 text-[#84FF00]" />
      </div>
      <div>
        <h2 className="text-lg font-bold text-white font-heading">{title}</h2>
        <p className="text-sm text-gray-400">{description}</p>
      </div>
    </div>
  );
}

function HelpAccordion({ items }: { items: HelpItem[] }) {
  return (
    <div className="rounded-xl border border-white/5 bg-[#0D1117] p-2">
      <Accordion type="single" collapsible className="w-full">
        {items.map((item) => {
          const Icon = item.icon;
          return (
            <AccordionItem
              key={item.value}
              value={item.value}
              className="border-b border-white/5 last:border-b-0 px-3"
            >
              <AccordionTrigger className="py-4 hover:no-underline">
                <div className="flex items-center gap-3">
                  <div
                    className="flex size-8 items-center justify-center rounded-md shrink-0"
                    style={{
                      backgroundColor: `${item.accent}1a`,
                      border: `1px solid ${item.accent}33`,
                    }}
                  >
                    <Icon className="size-4" style={{ color: item.accent }} />
                  </div>
                  <span className="text-base font-semibold text-white">
                    {item.title}
                  </span>
                </div>
              </AccordionTrigger>
              <AccordionContent className="pl-11 pr-2 text-gray-300 leading-relaxed space-y-3">
                {item.body}
              </AccordionContent>
            </AccordionItem>
          );
        })}
      </Accordion>
    </div>
  );
}

export function HelpPage() {
  return (
    <div className="flex flex-col gap-10 max-w-4xl">
      {/* Header */}
      <div>
        <h1 className="text-2xl md:text-3xl font-bold font-heading text-white mb-2">
          Central de Ajuda
        </h1>
        <p className="text-sm md:text-base text-gray-400">
          Tudo que você precisa para usar o painel e entender os conceitos de
          segurança por trás de cada indicador.
        </p>
      </div>

      {/* Navigation guide */}
      <section>
        <SectionHeader
          icon={BookOpen}
          title="Guia de navegação"
          description="O que cada aba do painel faz e quando consultar."
        />
        <HelpAccordion items={navigationItems} />
      </section>

      {/* Concepts */}
      <section>
        <SectionHeader
          icon={ShieldCheck}
          title="Conceitos de segurança"
          description="Explicações curtas dos termos técnicos que aparecem nos alertas e relatórios."
        />
        <HelpAccordion items={conceptItems} />
      </section>

      {/* Support CTA */}
      <section>
        <div className="rounded-xl border border-[#84FF00]/20 bg-[#84FF00]/5 p-6 flex items-start gap-4">
          <div className="flex size-10 items-center justify-center rounded-lg bg-[#84FF00]/15 border border-[#84FF00]/30 shrink-0">
            <LifeBuoy className="size-5 text-[#84FF00]" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white mb-1">
              Continua com dúvida?
            </h3>
            <p className="text-sm text-gray-300">
              Fale com seu operador Cyphron. Inclua o ID do alerta ou da aba em
              que está travado — resposta em até 1 dia útil.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
