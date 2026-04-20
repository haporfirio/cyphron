# CONTRATO DE PRESTAÇÃO DE SERVIÇOS DE MONITORAMENTO DIGITAL E CIBERSEGURANÇA

> **DRAFT — NÃO ASSINAR SEM REVISÃO JURÍDICA.**
> Este documento é um rascunho estruturado preparado para envio a advogado especializado em direito digital / empresarial para revisão, ajuste e validação antes do uso comercial.
> Placeholders marcados como `[PREENCHER: ...]` devem ser completados após emissão definitiva do CNPJ e antes da assinatura.

---

## QUALIFICAÇÃO DAS PARTES

**CONTRATADA:**
`[PREENCHER: RAZÃO SOCIAL OFICIAL CONFORME CONTRATO SOCIAL]`, sociedade empresária limitada, inscrita no CNPJ sob nº `[PREENCHER: XX.XXX.XXX/0001-XX]`, com sede à `[PREENCHER: ENDEREÇO FISCAL — Escritório Virtual Contabilizei, Rua ..., Pinheiros, São Paulo/SP, CEP ...]`, representada neste ato por seu sócio-administrador **HENRIQUE ALMEIDA PORFIRIO**, brasileiro, `[PREENCHER: ESTADO CIVIL]`, portador do RG nº `[PREENCHER]` e do CPF nº `[PREENCHER]`, doravante denominada **CONTRATADA** ou **CYPHRON**.

**CONTRATANTE:**
`[PREENCHER: RAZÃO SOCIAL DO CLIENTE]`, inscrita no CNPJ sob nº `[PREENCHER]`, com sede à `[PREENCHER: ENDEREÇO COMPLETO]`, representada neste ato por `[PREENCHER: NOME DO REPRESENTANTE]`, `[PREENCHER: NACIONALIDADE]`, `[PREENCHER: ESTADO CIVIL]`, portador do RG nº `[PREENCHER]` e do CPF nº `[PREENCHER]`, doravante denominada **CONTRATANTE** ou **CLIENTE**.

As partes acima qualificadas, doravante denominadas em conjunto **PARTES**, têm entre si justo e acordado o presente **CONTRATO DE PRESTAÇÃO DE SERVIÇOS DE MONITORAMENTO DIGITAL E CIBERSEGURANÇA**, regido pelas cláusulas e condições a seguir.

---

## CLÁUSULA 1 — DO OBJETO

**1.1.** O presente Contrato tem por objeto a prestação, pela CONTRATADA à CONTRATANTE, dos serviços de:

(a) **Monitoramento contínuo e automatizado** de ativos digitais da CONTRATANTE (endereços eletrônicos, endpoints, certificados digitais, registros de domínio, endereços IP e demais recursos indicados pela CONTRATANTE), por meio da plataforma SaaS denominada **CYPHRON**, acessível pelo endereço `https://cyphronsec.com`;

(b) **Emissão de alertas** sobre eventos de segurança detectados pela plataforma, conforme parâmetros e severidades definidos neste Contrato;

(c) **Geração de relatórios gerenciais mensais** em formato PDF, contendo consolidação dos eventos do período, tendências de risco e recomendações;

(d) **Configuração inicial de Cloudflare** (WAF, regras de bloqueio, rate limiting e bot protection) no domínio principal da CONTRATANTE, limitada a uma única configuração no momento da implantação;

(e) **Acesso ininterrupto à plataforma CYPHRON** durante a vigência contratual, mediante credenciais individuais fornecidas pela CONTRATADA.

**1.2.** Os serviços prestados pela CONTRATADA são exclusivamente de **detecção e notificação**, não abrangendo medidas de **prevenção ativa**, **resposta a incidentes**, **remediação** ou **custódia** da infraestrutura da CONTRATANTE.

---

## CLÁUSULA 2 — DO ESCOPO DOS SERVIÇOS

**2.1.** Estão incluídos no objeto deste Contrato:

(a) Verificações automatizadas de disponibilidade (uptime) dos endpoints cadastrados, com periodicidade mínima de 3 (três) minutos;
(b) Verificação diária de validade e expiração de certificados SSL/TLS dos domínios cadastrados;
(c) Verificação diária de dados de registro (WHOIS) e servidores DNS dos domínios cadastrados;
(d) Verificação horária de inclusão de endereços IP em listas de bloqueio públicas (DNSBL);
(e) Varredura semanal de vulnerabilidades conhecidas (CVE) em tecnologias identificadas nos serviços da CONTRATANTE;
(f) Análise de logs de acesso e detecção de comportamentos anômalos (quando a CONTRATANTE fornecer os logs via integração adequada);
(g) Monitoramento de tráfego via integração Cloudflare, quando configurada;
(h) Painel web de acesso exclusivo à CONTRATANTE com dashboards, alertas e resumos gerados por inteligência artificial;
(i) Envio automático de alertas por e-mail para endereços autorizados pela CONTRATANTE;
(j) Relatórios PDF mensais consolidados, gerados e disponibilizados no painel.

**2.2.** **NÃO ESTÃO INCLUÍDOS** no escopo deste Contrato — salvo mediante aditivo contratual específico e remuneração adicional:

(a) Reconfiguração contínua ou mudanças operacionais em infraestrutura Cloudflare após a implantação inicial;
(b) Resposta a incidentes (incident response), mitigação ativa de ataques ou contenção de ameaças;
(c) Análise forense ou investigação aprofundada de incidentes;
(d) Desenvolvimento, correção ou auditoria de código-fonte da CONTRATANTE;
(e) Consultoria em conformidade regulatória (LGPD, ISO 27001, PCI DSS, etc.);
(f) Pentests, análises de intrusão ofensiva ou testes de penetração;
(g) Migração de infraestrutura, alteração de provedores ou trabalhos de engenharia de sistemas;
(h) Suporte a terceiros contratados pela CONTRATANTE (provedores de hospedagem, agências, desenvolvedores externos).

**2.3.** A CONTRATADA reserva-se o direito de, a seu critério técnico, limitar ou ampliar o conjunto de verificações automatizadas descrito na Cláusula 2.1, desde que tal alteração não diminua materialmente o escopo contratado nem resulte em prejuízo injustificado à CONTRATANTE.

---

## CLÁUSULA 3 — DAS OBRIGAÇÕES DA CONTRATADA

**3.1.** São obrigações da CONTRATADA:

(a) Prestar os serviços contratados com diligência técnica, segundo as melhores práticas de mercado em serviços de monitoramento digital;
(b) Manter a plataforma CYPHRON disponível, ressalvadas as janelas de manutenção programada, as quais serão comunicadas com antecedência mínima de 48 (quarenta e oito) horas;
(c) Preservar a integridade e o sigilo dos dados e credenciais fornecidos pela CONTRATANTE, conforme Cláusula 8 (Confidencialidade) e Cláusula 7 (LGPD);
(d) Emitir alertas tempestivos sobre eventos detectados pela plataforma, observando os prazos de Service Level Agreement (SLA) da Cláusula 6;
(e) Disponibilizar nota fiscal eletrônica de serviço (NFS-e) após cada cobrança;
(f) Comunicar à CONTRATANTE qualquer alteração material nos serviços, escopo ou termos deste Contrato, com antecedência mínima de 30 (trinta) dias.

---

## CLÁUSULA 4 — DAS OBRIGAÇÕES DA CONTRATANTE

**4.1.** São obrigações da CONTRATANTE:

(a) Fornecer, de forma tempestiva e completa, todas as informações, acessos e credenciais necessárias à prestação dos serviços (listas de domínios, endpoints, tokens de API Cloudflare escopados, IPs autorizados, etc.);
(b) Manter atualizados os endereços de e-mail cadastrados para recebimento de alertas e comunicações;
(c) Utilizar a plataforma CYPHRON exclusivamente para fins lícitos, relacionados ao monitoramento dos próprios ativos;
(d) Não compartilhar suas credenciais de acesso com terceiros não autorizados;
(e) Comunicar imediatamente à CONTRATADA qualquer suspeita de comprometimento de credencial, acesso indevido ou falha no serviço;
(f) Efetuar os pagamentos nas datas e formas pactuadas neste Contrato;
(g) **Avaliar os alertas recebidos e adotar as providências cabíveis** em sua infraestrutura, reconhecendo que a CONTRATADA atua como detectora e notificadora, não sendo responsável pela implementação de correções;
(h) Manter a infraestrutura monitorada em condições mínimas de operação (servidores ativos, DNS funcional, portas acessíveis pelas verificações automatizadas), sob pena de a CONTRATADA não poder prestar o serviço de forma completa.

---

## CLÁUSULA 5 — DO PREÇO E CONDIÇÕES DE PAGAMENTO

**5.1.** Pelos serviços contratados, a CONTRATANTE pagará à CONTRATADA:

(a) **Taxa de Setup (pagamento único):** **R$ 4.500,00 (quatro mil e quinhentos reais)**, devida integralmente no ato da contratação, correspondendo à implantação inicial, configuração do Cloudflare no domínio principal, onboarding e provisionamento do acesso;

(b) **Mensalidade recorrente:** **R$ 600,00 (seiscentos reais) por mês**, com primeiro vencimento 30 (trinta) dias após o pagamento da taxa de setup e sucessivos vencimentos a cada intervalo mensal;

(c) A CONTRATADA concederá **período de carência de 30 (trinta) dias** antes da primeira cobrança da mensalidade, durante o qual o serviço estará integralmente ativo.

**5.2.** Os pagamentos poderão ser realizados, a critério da CONTRATANTE e mediante acordo prévio com a CONTRATADA, por meio de:

(a) **Pix** — nas chaves indicadas pela CONTRATADA;
(b) **Cartão de crédito recorrente** — via plataforma Stripe;
(c) **Boleto bancário** — nos casos em que a CONTRATADA disponibilizar essa modalidade.

**5.3.** Em caso de **atraso no pagamento**, incidirá:

(a) **Multa moratória** de 2% (dois por cento) sobre o valor em atraso;
(b) **Juros de mora** de 1% (um por cento) ao mês, calculados pro rata die;
(c) **Correção monetária** pelo IGP-M/FGV ou índice que o substituir.

**5.4.** A CONTRATADA poderá **suspender o acesso** da CONTRATANTE à plataforma após 10 (dez) dias corridos de atraso no pagamento, mediante aviso prévio de 5 (cinco) dias. Persistindo a inadimplência por 30 (trinta) dias, o Contrato poderá ser rescindido nos termos da Cláusula 11.

**5.5.** Os valores poderão ser **reajustados anualmente** a contar da assinatura, pela variação positiva do **IPCA/IBGE** acumulado no período, ou, em sua ausência, por índice oficial que venha a substituí-lo.

---

## CLÁUSULA 6 — DO SERVICE LEVEL AGREEMENT (SLA)

**6.1.** A CONTRATADA compromete-se a observar os seguintes prazos de resposta humana — contados a partir da emissão do alerta automatizado pela plataforma — em dias e horários úteis (**segunda a sexta-feira, das 09h00 às 18h00**, excluídos feriados nacionais e estaduais de São Paulo):

| Severidade do alerta | Prazo máximo de resposta humana |
|----------------------|----------------------------------|
| **Crítico**          | Até 4 (quatro) horas úteis       |
| **Alto**             | Até 1 (um) dia útil              |
| **Médio**            | Até 3 (três) dias úteis          |
| **Baixo / Informativo** | Sem SLA formal (atendimento por esforço razoável) |

**6.2.** O **envio automatizado do alerta por e-mail** ocorre de forma imediata à detecção pela plataforma, independentemente do horário, e não se confunde com o prazo de resposta humana previsto na Cláusula 6.1.

**6.3.** A "resposta humana" prevista nesta cláusula consiste em: (i) confirmação do recebimento do alerta; (ii) análise técnica preliminar; (iii) orientação à CONTRATANTE sobre a natureza do evento e ação recomendada. **Não abrange** a execução efetiva de medidas corretivas na infraestrutura da CONTRATANTE, observada a Cláusula 1.2.

**6.4.** A classificação de severidade é atribuída de forma automatizada pela plataforma CYPHRON, com base em critérios técnicos internos. A CONTRATADA reserva-se o direito de revisar a classificação de um alerta específico mediante justificativa técnica.

**6.5.** O descumprimento do SLA estabelecido nesta cláusula, observadas as exclusões da Cláusula 10, poderá ensejar concessão de crédito correspondente a 10% (dez por cento) da mensalidade do período afetado, a ser abatido da fatura subsequente, **limitado a um único crédito por mês**.

---

## CLÁUSULA 7 — DA LEI GERAL DE PROTEÇÃO DE DADOS (LGPD)

**7.1.** As PARTES declaram conhecer e se comprometem a cumprir a **Lei nº 13.709/2018 (LGPD)** e as normas complementares emitidas pela Autoridade Nacional de Proteção de Dados (ANPD).

**7.2.** Para os fins deste Contrato, as PARTES assumem os seguintes papéis:

(a) A CONTRATANTE atua como **CONTROLADORA** dos dados pessoais que venham a ser tratados por meio dos serviços — notadamente dados de seus próprios clientes, usuários finais, colaboradores e terceiros cujos dados transitem pelos seus sistemas monitorados;

(b) A CONTRATADA atua como **OPERADORA**, realizando o tratamento de dados pessoais estritamente em nome e por conta da CONTRATANTE, de acordo com as instruções desta e para os fins específicos deste Contrato.

**7.3.** A CONTRATADA compromete-se, na qualidade de OPERADORA:

(a) A tratar os dados pessoais **exclusivamente para as finalidades** descritas neste Contrato;
(b) A adotar **medidas de segurança técnicas e administrativas** aptas a proteger os dados pessoais de acessos não autorizados, destruição, perda, alteração, comunicação ou difusão indevida (criptografia em trânsito e em repouso, controle de acesso, auditoria, segregação lógica);
(c) A **comunicar à CONTRATANTE**, em até 48 (quarenta e oito) horas úteis da ciência, a ocorrência de qualquer incidente de segurança que possa acarretar risco ou dano relevante aos titulares de dados;
(d) A **não transferir** dados pessoais a terceiros sem autorização prévia e por escrito da CONTRATANTE, ressalvados os subprocessadores listados na Cláusula 7.4;
(e) A **eliminar** os dados pessoais após o término deste Contrato, conforme Cláusula 11.6;
(f) A cooperar com a CONTRATANTE no atendimento a requisições de titulares de dados e a autoridades competentes.

**7.4.** A CONTRATANTE autoriza a CONTRATADA a utilizar os seguintes **subprocessadores** para a execução dos serviços, considerando que a CONTRATADA permanece responsável perante a CONTRATANTE pelos atos destes subprocessadores:

- **Supabase** (banco de dados, autenticação);
- **Fly.io** (hospedagem do backend e workers);
- **Cloudflare** (CDN, proteção DDoS, WAF);
- **Stripe** (processamento de pagamentos);
- **Upstash** (Redis, fila de tarefas assíncronas);
- **Google (Gemini API)** (processamento de IA para geração de resumos);
- **Provedores de e-mail transacional** utilizados pela CONTRATADA.

**7.5.** A CONTRATADA indicará um **Encarregado pelo Tratamento de Dados Pessoais (DPO)**, cujos dados de contato serão informados à CONTRATANTE e publicados na plataforma.

---

## CLÁUSULA 8 — DA CONFIDENCIALIDADE

**8.1.** As PARTES obrigam-se, por si e por seus sócios, prepostos e empregados, a manter em **absoluto sigilo** todas as informações, dados, documentos, segredos comerciais, estratégias, metodologias, código-fonte, configurações técnicas e quaisquer outros elementos de natureza confidencial a que tenham acesso em razão deste Contrato.

**8.2.** A obrigação de sigilo prevista nesta cláusula **permanece vigente** pelo prazo de 5 (cinco) anos contados do término do Contrato.

**8.3.** Não se consideram informações confidenciais aquelas que: (i) já eram de domínio público; (ii) sejam licitamente obtidas de terceiro sem obrigação de sigilo; (iii) sejam desenvolvidas independentemente por uma das PARTES; (iv) devam ser divulgadas por ordem judicial ou autoridade competente, mediante prévia comunicação à outra PARTE quando legalmente admissível.

---

## CLÁUSULA 9 — DA PROPRIEDADE INTELECTUAL

**9.1.** A plataforma **CYPHRON**, incluindo seu código-fonte, bases de dados, design, dashboards, relatórios, algoritmos, metodologias, marca, domínio e demais elementos constitutivos, é de **propriedade exclusiva da CONTRATADA**, sendo licenciada à CONTRATANTE em caráter **não-exclusivo, intransferível e revogável** durante a vigência deste Contrato.

**9.2.** Os **dados de propriedade da CONTRATANTE** (configurações de monitoramento, listas de domínios e endpoints, histórico de alertas e relatórios específicos de sua operação) permanecem de titularidade da CONTRATANTE, sendo-lhe facultado, a qualquer tempo, solicitar **exportação dos dados** em formato estruturado (JSON ou CSV), a ser fornecida pela CONTRATADA em até 15 (quinze) dias corridos da solicitação.

**9.3.** É **vedado à CONTRATANTE**:

(a) Efetuar engenharia reversa, descompilar ou decompor a plataforma;
(b) Copiar, reproduzir, redistribuir ou sublicenciar a plataforma a terceiros;
(c) Utilizar a plataforma para desenvolver produto ou serviço concorrente;
(d) Remover, alterar ou ocultar avisos de propriedade intelectual.

---

## CLÁUSULA 10 — DA LIMITAÇÃO DE RESPONSABILIDADE

**10.1.** **A CONTRATADA não se responsabiliza**, sob qualquer hipótese, por:

(a) **Ataques cibernéticos efetivos** sofridos pela CONTRATANTE, ainda que previamente detectados e alertados pela plataforma;
(b) **Indisponibilidade** dos serviços da CONTRATANTE, independentemente de sua causa;
(c) **Perdas financeiras, lucros cessantes, danos indiretos ou consequenciais** decorrentes de eventos de segurança, ataques ou indisponibilidade;
(d) **Falhas de terceiros subprocessadores** (Cloudflare, Supabase, Fly.io, Stripe, Upstash, Google e outros), ressalvada a obrigação da CONTRATADA de diligenciar a restauração do serviço;
(e) **Falhas de integração** decorrentes de alterações unilaterais pela CONTRATANTE em sua infraestrutura, sem prévia comunicação à CONTRATADA;
(f) **Consequências de ações ou omissões da CONTRATANTE** na adoção das medidas recomendadas pelos alertas emitidos;
(g) **Ataques ou falhas** em ativos não cadastrados na plataforma ou não monitoráveis pelos mecanismos contratados;
(h) **Eventos de força maior ou caso fortuito**, conforme art. 393 do Código Civil.

**10.2.** A **responsabilidade total da CONTRATADA**, em qualquer situação, reunindo todas as causas possíveis e acumulando todos os eventos do mesmo período, fica **limitada ao valor efetivamente pago pela CONTRATANTE nos 3 (três) meses imediatamente anteriores** ao evento gerador da responsabilidade.

**10.3.** A CONTRATANTE reconhece que o serviço prestado é de **monitoramento e alerta**, e que a adoção de medidas preventivas, corretivas ou de resposta a incidentes permanece **sob sua exclusiva responsabilidade técnica e operacional**.

**10.4.** A CONTRATADA **não garante a completude** da detecção de todas as ameaças possíveis, sendo o serviço prestado com base nas melhores práticas disponíveis e nas tecnologias atualmente implementadas na plataforma, cujo escopo pode evoluir ao longo do tempo.

---

## CLÁUSULA 11 — DA VIGÊNCIA, RENOVAÇÃO E RESCISÃO

**11.1.** O presente Contrato tem **vigência mínima de 6 (seis) meses**, contados da data de sua assinatura, período em que as PARTES estão mutuamente vinculadas.

**11.2.** Ao término do prazo inicial, o Contrato será **automaticamente prorrogado por prazo indeterminado**, salvo manifestação contrária de qualquer das PARTES com antecedência mínima de **30 (trinta) dias** do término.

**11.3.** A CONTRATANTE poderá rescindir o Contrato **durante o período de fidelidade** (6 meses iniciais), devendo, neste caso, pagar **multa rescisória equivalente a 50% (cinquenta por cento) do valor total das mensalidades remanescentes** até o término do prazo mínimo.

**11.4.** Após o período de fidelidade, qualquer das PARTES poderá rescindir o Contrato sem ônus, mediante notificação prévia por escrito com antecedência mínima de **30 (trinta) dias**.

**11.5.** O Contrato poderá ser **rescindido de pleno direito**, independentemente de notificação ou indenização, nas seguintes hipóteses:

(a) Decretação de falência, recuperação judicial ou dissolução de qualquer das PARTES;
(b) Inadimplemento contumaz das obrigações pecuniárias por mais de 30 (trinta) dias, observado o disposto na Cláusula 5.4;
(c) Uso da plataforma pela CONTRATANTE para fins ilícitos ou em desacordo com este Contrato;
(d) Violação grave das obrigações de confidencialidade (Cláusula 8) ou propriedade intelectual (Cláusula 9);
(e) Descumprimento reiterado de obrigações materiais por qualquer das PARTES, após notificação e prazo razoável para sanação.

**11.6.** Em caso de rescisão por qualquer motivo:

(a) A CONTRATANTE terá **30 (trinta) dias corridos** a partir da rescisão para solicitar a **exportação de seus dados** em formato estruturado;
(b) Após 30 (trinta) dias corridos da rescisão, a CONTRATADA procederá à **eliminação definitiva** dos dados da CONTRATANTE, ressalvados aqueles que precisem ser mantidos por exigência legal ou regulatória;
(c) Os valores eventualmente pagos antecipadamente serão restituídos proporcionalmente ao tempo não usufruído, deduzidas as multas e obrigações previstas neste Contrato.

---

## CLÁUSULA 12 — DAS DISPOSIÇÕES GERAIS

**12.1.** **Cessão.** Este Contrato é pessoal e intransferível, vedada sua cessão total ou parcial por qualquer das PARTES sem o prévio e expresso consentimento da outra, ressalvada a hipótese de cessão decorrente de reorganização societária da CONTRATADA, caso em que será admitida mediante simples notificação.

**12.2.** **Alterações.** Qualquer alteração, aditamento ou modificação deste Contrato somente será válido se formalizado por escrito e assinado por ambas as PARTES.

**12.3.** **Força maior.** Nenhuma das PARTES responderá por descumprimento de obrigações contratuais decorrente de caso fortuito ou força maior, nos termos do art. 393 do Código Civil, comprometendo-se a PARTE afetada a comunicar à outra tão logo tenha ciência do evento.

**12.4.** **Tolerância.** A eventual tolerância de qualquer das PARTES quanto ao descumprimento de cláusula deste Contrato será considerada mera liberalidade, não constituindo novação nem renúncia aos direitos pactuados.

**12.5.** **Autonomia das cláusulas.** Caso qualquer cláusula deste Contrato seja declarada nula ou inexequível por autoridade competente, as demais permanecerão em pleno vigor.

**12.6.** **Independência das PARTES.** Este Contrato não constitui, entre as PARTES, vínculo societário, empregatício, de consórcio, de representação ou de joint venture, sendo as PARTES contratantes independentes, assumindo cada qual seus próprios riscos, custos e obrigações trabalhistas, previdenciárias, fiscais e comerciais.

**12.7.** **Comunicações.** Todas as notificações, comunicações e avisos entre as PARTES serão feitos por escrito, admitindo-se o uso de e-mail como meio válido, dirigidos aos endereços constantes na qualificação das PARTES ou a outros que venham a ser informados por escrito.

**12.8.** **Execução extrajudicial.** Este Contrato constitui **título executivo extrajudicial**, nos termos do art. 784, III, do Código de Processo Civil, permitindo a imediata execução das obrigações nele contidas.

---

## CLÁUSULA 13 — DO FORO

**13.1.** As PARTES elegem o **Foro da Comarca de São Paulo, Estado de São Paulo**, com renúncia expressa a qualquer outro, por mais privilegiado que seja, para dirimir quaisquer controvérsias oriundas deste Contrato.

---

E, por estarem assim justas e contratadas, assinam as PARTES o presente Contrato em 2 (duas) vias de igual teor e forma, na presença das testemunhas abaixo.

São Paulo, `[PREENCHER: DATA DA ASSINATURA]`.

---

**CONTRATADA:**

___________________________________
**`[PREENCHER: RAZÃO SOCIAL DA CYPHRON]`**
Henrique Almeida Porfirio — Sócio-administrador
CPF: `[PREENCHER]`

**CONTRATANTE:**

___________________________________
**`[PREENCHER: RAZÃO SOCIAL DO CLIENTE]`**
`[PREENCHER: NOME DO REPRESENTANTE]` — `[PREENCHER: CARGO]`
CPF: `[PREENCHER]`

**TESTEMUNHAS:**

1. ___________________________________
   Nome: `[PREENCHER]`
   CPF: `[PREENCHER]`

2. ___________________________________
   Nome: `[PREENCHER]`
   CPF: `[PREENCHER]`

---

---

# NOTAS PARA REVISÃO DO ADVOGADO

> Esta seção não faz parte do contrato a ser assinado. É um guia para orientar a revisão jurídica, com destaque para os pontos que merecem atenção específica. **Recomenda-se remover esta seção antes da assinatura final.**

## Pontos de atenção prioritários

1. **Cláusula 10 — Limitação de Responsabilidade.** Este é o ponto mais delicado e mais importante para a CONTRATADA. Validar se a redação é **oponível em juízo** — em especial o teto de indenização (Cláusula 10.2) e as exclusões (Cláusula 10.1). Jurisprudência brasileira tem relativizado cláusulas de limitação total em contratos de consumo, mas em **contratos B2B paritários** tende a respeitá-las. Garantir que o CLIENTE seja inequivocamente pessoa jurídica e não se configure relação de consumo.

2. **Cláusula 7 — LGPD.** Verificar se a divisão de papéis Controlador/Operador está alinhada com a Lei 13.709/2018 e com as orientações da ANPD. A lista de subprocessadores (7.4) deve ser mantida atualizada — considerar se vale incluir um **aditivo sobre proteção de dados (DPA)** como anexo, prática cada vez mais comum.

3. **Cláusula 6 — SLA.** Avaliar se o crédito de 10% por descumprimento (6.5) é suficientemente limitado para proteger a CONTRATADA de exposição excessiva, mas compreensível o bastante para o CONTRATANTE. Em alguns contratos SaaS é comum um teto mensal acumulado.

4. **Cláusula 11.3 — Multa de fidelidade.** A multa de 50% das mensalidades remanescentes durante o período de fidelidade merece confirmação — jurisprudência costuma aceitar como proporcional, mas existe risco de ser questionada como abusiva em disputa específica.

5. **Cláusula 5.5 — Reajuste anual.** Confirmar se IPCA é o índice adequado (alternativas: IGP-M, INPC). IPCA é mais estável nos últimos anos; IGP-M tem picos voláteis que afastaram parte do mercado.

6. **Cláusula 12.8 — Título executivo extrajudicial.** Para ser eficaz, exige assinatura de 2 testemunhas (já previsto). Verificar se é melhor migrar para **assinatura digital com certificado ICP-Brasil** para fortalecer a validade executiva.

7. **Qualificação das partes.** Completar com dados definitivos após emissão do CNPJ da Cyphron (previsto ~2026-04-26, 6 dias corridos após 2026-04-20).

## Pontos a confirmar com a CONTRATADA (Henrique)

- Incluir cláusula de **não-solicitação de colaboradores** (non-solicit) entre as PARTES?
- Estabelecer regras específicas para **reajuste de preço fora do IPCA** em caso de aumento substancial de custos de subprocessadores?
- Incluir **direito de auditoria da CONTRATADA pela CONTRATANTE** (comum em contratos B2B de maior porte, dispensável para PMEs)?
- Definir um **plano de continuidade** caso a CONTRATADA descontinue a operação (rara mas valorizada em vendas corporativas)?

## Observações sobre custos de revisão

- Este draft tem cerca de **3.500 palavras** e **13 cláusulas**.
- Revisão típica por advogado empresarial especializado em SaaS/tecnologia em São Paulo: faixa de **R$ 800 a R$ 1.800** para revisão, ajustes e validação final.
- Evitar escritórios grandes (Pinheiro Neto, Machado Meyer) — caro e fora da escala do bootstrap. Buscar advogados autônomos ou escritórios pequenos com especialização em direito digital.
