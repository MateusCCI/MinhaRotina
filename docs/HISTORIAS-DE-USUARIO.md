# Especificação de Histórias de Usuário — Minha Rotina

| Identificação | |
|---|---|
| Projeto | Minha Rotina — aplicativo de organização de rotina (PI, 4º semestre ADS) |
| Artefato | Especificação de backlog: épicos, histórias de usuário e critérios de aceitação |
| Fontes | TAP §4, §7, §8, §13; relatório final (`.docx`); rol RF01–RF08/RNF01–RNF03 (`lixeira/trabalho-pi.md`); `docs/TESTES-MANUAIS.md` (29 cenários); `docs/DESIGN.md` |
| Data | Outubro/2026 |

## 1. Ator e contexto de uso

**Ator único: Titular do aparelho.** Pessoa com dificuldade de lembrar das
coisas (comprometimento de memória prospectiva) e rotina variável — estudante,
CLT, autônomo ou dona de casa — que acumula tarefas não processadas e perde
prazos curtos dispersos em múltiplos suportes de anotação. Não há recorte por
faixa etária: qualquer idade com esse perfil é público do app.

**Premissa de segurança:** o aparelho é de uso pessoal e **não compartilhado**.
A autenticação local existe como camada de segurança para (i) controle de
sessão — o Titular encerra e restabelece a sessão quando desejar — e (ii)
condicionamento do acesso à base de dados local, única instância dos dados
persistidos. **Não é requisito de multiperfil nem de compartilhamento.**

## 2. Requisitos funcionais de origem (rol oficial do PI)

| RF | Enunciado | Origem verificada |
|---|---|---|
| RF01 | Anotar item no Inbox em texto livre (até 500 caracteres) | `lixeira/trabalho-pi.md` |
| RF02 | Mostrar no máximo 3 tarefas no Hoje, escolhidas pelo usuário | idem; TAP §7 |
| RF03 | Checklist de saída editável | idem; TAP §7 (sem teto de itens) |
| RF04 | Timer de 25 minutos com iniciar e pausar | idem; TAP §7 (duração configurável) |
| RF05 | Promover uma ideia capturada às prioridades do dia, com poucos toques | idem; Gollwitzer & Sheeran (2006) |
| RF06 | Barra de progresso do dia com percentual e cor dinâmica (vermelho/amarelo/verde) | idem |
| RF07 | Aviso apenas ao término do bloco, oferecendo o próximo item, sem interromper o foco | idem; Jones et al. (2021) |
| RF08 | Revisão da semana com contagem de dias com inbox zerado | idem |

A autenticação local não integra o rol RF01–RF08; está prevista no TAP §7 e
descrita no relatório (§6). As histórias US-01 a US-03 a especificam e a
rastreiam a esses artefatos.

## 3. Épicos

| Épico | Nome | Objetivo de negócio |
|---|---|---|
| EP01 | Autenticação local e sessão | condicionar o acesso ao aplicativo e à base local à credencial do Titular |
| EP02 | Hoje — captura e prioridades | externalizar compromissos (GTD) e limitar o foco diário a 3 prioridades |
| EP03 | Saída — ritual de porta | eliminar esquecimentos no deslocamento e registrar o horário real de saída |
| EP04 | Timer — foco em blocos | sustentar blocos Pomodoro configuráveis, resistentes à troca de contexto |
| EP05 | Revisão — indicadores da semana | retroalimentar a rotina com indicadores reais e ajuste deliberado |

---

## 4. EP01 — Autenticação local e sessão

### US-01 — Registrar credencial local

Como Titular do aparelho, quero registrar credenciais (nome, e-mail e senha)
armazenadas no próprio dispositivo, para que o acesso ao aplicativo e à sua
base local fique condicionado à autenticação, sem dependência de servidor.

Critérios de Aceitação:
- CA-01.1 — O cadastro exige e-mail válido, senha com mínimo de 4 caracteres e
  confirmação; a divergência de senhas e o e-mail inválido produzem erro
  inline, sem criação de registro (validação: Cen. 1 e 2).
- CA-01.2 — A senha jamais é persistida em texto claro: armazenamento como
  hash SHA-256 com salt de 16 bytes (`expo-crypto`; tabelas `users`/`meta`;
  `src/lib/password.ts`).
- CA-01.3 — O e-mail é normalizado em minúsculas com unicidade garantida em
  código (`EMAIL_TAKEN`).
- CA-01.4 — Concluído o cadastro, o sistema estabelece a sessão e conduz à
  aba Hoje (validação: Cen. 1).

Rastreabilidade: TAP §7 (conta local); relatório §6 (entrada com conta local).

### US-02 — Autenticar e estabelecer sessão

Como Titular, quero autenticar-me com e-mail e senha para (re)estabelecer a
sessão e acessar a base local.

Critérios de Aceitação:
- CA-02.1 — Credencial inválida produz mensagem específica ("Senha
  incorreta"; "Não achei esse e-mail"); falha de autenticação nunca é
  silenciosa (validação: Cen. 3).
- CA-02.2 — A sessão persiste no dispositivo (chave `active_user_id` em
  `meta`) e é propagada por pub/sub (`src/lib/session.ts`), sem
  reautenticação a cada abertura.
- CA-02.3 — Os avisos de autenticação renderizam também no navegador (shim
  `src/lib/notify.ts`; validação: Cen. 13).

Rastreabilidade: TAP §7; relatório §6.

### US-03 — Encerrar sessão e reautenticar

Como Titular, quero encerrar a sessão e reautenticar-me quando eu decidir,
para que o acesso ao aplicativo e aos dados persistidos (base local — cópia
única, papel de backup) fique bloqueado na minha ausência e restaurado após a
reautenticação, sem perda de dados.

Critérios de Aceitação:
- CA-03.1 — O encerramento de sessão (ação *Trocar*, aba Revisão) conduz à
  tela de autenticação (validação: Cen. 15).
- CA-03.2 — Após o encerramento, os registros das tabelas permanecem
  íntegros no SQLite; a reautenticação restaura o acesso integral aos mesmos
  dados (validação: Cen. 3 e 15).
- CA-03.3 — Sem sessão ativa, o acesso às abas é negado (fluxo de
  autenticação como barreira de entrada; `app/auth.tsx`).

Rastreabilidade: TAP §7; relatório §6.

---

## 5. EP02 — Hoje (captura e prioridades)

### US-04 — Capturar item em Inbox único

Como Titular com memória prospectiva comprometida, quero registrar um item em
texto livre, com prazo e categoria opcionais, em operação inferior a 10
segundos, para que o compromisso seja externalizado antes que se perda.

Critérios de Aceitação:
- CA-04.1 — O item capturado é listado imediatamente no topo do Inbox, em
  faixa de linha única, com pill de categoria (ícone + cor) e prazo
  representado apenas por ícone com rótulo de acessibilidade (validação:
  Cen. 4; CA-PI01).
- CA-04.2 — Texto excedente é truncado com reticências, sem sobreposição de
  elementos (validação: Cen. 4).
- CA-04.3 — Exclusão de itens mantém a responsividade com 50 registros
  (CA-PI01).
- CA-04.4 — A captura opera integralmente offline.

Rastreabilidade: RF01; CA-PI01; Cen. 4.

### US-05 — Promover item às prioridades do dia

Como Titular que decide manualmente o foco do dia, quero promover uma ideia do
Inbox a prioridade de hoje em uma única interação (folha de ações do item),
para que a intenção converta-se em ação com atrito mínimo.

Critérios de Aceitação:
- CA-05.1 — A promoção persiste o conteúdo em `hoje_items` e remove a origem
  de `inbox_items` (cópias entre tabelas distintas, sem JOIN e sem perda de
  registro; validação: Cen. 5 — falha neste critério é bloqueante).
- CA-05.2 — O contador de prioridades e o badge da aba refletem a promoção
  (validação: Cen. 5).
- CA-05.3 — O cálculo do "hoje" utiliza o fuso local (limites do dia
  calculados em TypeScript e parametrizados), impedindo que itens criados à
  noite desapareçam do Hoje por defasagem UTC (validação: Cen. 17).

Rastreabilidade: RF05; CA-PI01; Cen. 5 e 17.

### US-06 — Aplicar o limite de 3 prioridades com justificativa e alternativas

Como Titular sujeito a sobrecarga por excesso de itens abertos, quero que o
sistema recuse a 4ª prioridade explicando a regra e oferecendo saídas, para
que o limite funcione como proteção e não como impasse.

Critérios de Aceitação:
- CA-06.1 — Com 3 prioridades ativas, a promoção de 4ª é recusada e a folha
  `LimiteFoco` é exibida, com a justificativa ("mais de 3 coisas abertas
  costumam virar sobrecarga") e duas alternativas: substituir uma prioridade
  aberta ou adiar a nova (validação: Cen. 6; CA-PI02).
- CA-06.2 — Em nenhuma alternativa o item do Inbox é perdido (validação:
  Cen. 6).
- CA-06.3 — O limite (3) tem fonte única de verdade em `src/lib/limites.ts`,
  importado pela tela e pela camada de persistência.

Rastreabilidade: RF02; CA-PI02; Cen. 6.

### US-07 — Concluir prioridade e acompanhar progresso

Como Titular que se mantém motivado por feedback visual, quero concluir
prioridades e visualizar o progresso do dia, para que o avanço seja percebido
sem leitura de lista.

Critérios de Aceitação:
- CA-07.1 — A conclusão risca o texto, atualiza o contador e a barra de
  progresso com transição de cor por faixa: vermelho (0–33%), âmbar (34–66%),
  verde (67–100%) (validação: Cen. 7; CA-PI04).
- CA-07.2 — Interações rápidas consecutivas no checkbox mantêm a interface e
  o banco consistentes (toggle transacional, sem estado paralelo;
  validação: Cen. 18).

Rastreabilidade: RF06; CA-PI04; Cen. 7 e 18.

### US-08 — Manter registros do Inbox (editar e excluir)

Como Titular que captura com pressa e depura depois, quero editar e excluir
itens por meio de um único ponto de entrada por linha, para que a densidade de
controles não degrade a leitura da lista.

Critérios de Aceitação:
- CA-08.1 — Um único botão por linha (lápis) abre a folha `RowActions` com as
  ações promover, editar e excluir, cada uma com ícone, rótulo e descrição de
  efeito (validação: Cen. 8).
- CA-08.2 — A edição persiste texto, prazo e categoria; a exclusão remove o
  item e, no esvaziamento do Inbox, o estado vazio é renderizado (validação:
  Cen. 8).
- CA-08.3 — Falhas de operação produzem aviso; exclusão e remoção jamais são
  silenciosas (validação: Cen. 19).

Rastreabilidade: RF01; CA-PI01; Cen. 8 e 19.

### US-09 — Discriminar estados de prazo com redundância não cromática

Como Titular em contexto de uso com limitação eventual de discriminação
cromática (deuteranopia, ~8% dos homens), quero estados de prazo
representados por ícone além da cor, para que a urgência nunca dependa de
pista única.

Critérios de Aceitação:
- CA-09.1 — Prazo atrasado: `alert-circle` (vermelho); vence hoje: `time`
  (âmbar); futuro: `calendar-outline` (cinza), com os termos no
  `accessibilityLabel` e nó `accessible` (validação: Cen. 9).

Rastreabilidade: RNF01 (redundância perceptual); DESIGN.md; Cen. 9.

---

## 6. EP03 — Saída (ritual de porta)

### US-10 — Gerenciar checklist de saída

Como Titular que confere itens fora do ponto de ação, quero um checklist
editável na ordem do trajeto, para que a conferência ocorra na porta, com um
toque por item.

Critérios de Aceitação:
- CA-10.1 — Criação, renomeação e exclusão de itens com confirmação;
  renomeação grava na saída de campo; a lista sob a folha aberta não é
  sobrescrita durante a edição (validação: Cen. 10).
- CA-10.2 — As linhas não expõem botões: um único ponto de edição na tela
  (`Editar tudo`, folha `EditarChecklist`); exclusão permanece por item
  (validação: Cen. 10).
- CA-10.3 — A conferência completa executa em menos de 60 s (CA-PI03).

Rastreabilidade: RF03; CA-PI03; Cen. 10.

### US-11 — Registrar saída

Como Titular que precisa de dado real de deslocamento, quero confirmar a
saída com todos os itens verificados, para que o horário efetivo alimente os
indicadores da Revisão.

Critérios de Aceitação:
- CA-11.1 — O comando de confirmação habilita-se apenas com a totalidade dos
  itens marcados; o horário é persistido em `saida_log` e contabilizado na
  Revisão (validação: Cen. 10; CA-PI03).

Rastreabilidade: RF03; CA-PI03; Cen. 10.

### US-12 — Agendar lembrete de saída

Como Titular com tendência a perder a noção do tempo em casa, quero agendar
aviso 15 minutos antes do horário de saída, para que o deslocamento ocorra no
tempo planejado.

Critérios de Aceitação:
- CA-12.1 — O agendamento exibe o horário escolhido e o horário do aviso;
  reagendamento substitui a instância anterior; o cancelamento elimina todas
  as instâncias (validação: Cen. 14 e 16).
- CA-12.2 — Na área de notificações existe uma única instância de lembrete,
  no último horário definido (identificador estável de notificação;
  validação: Cen. 16).
- CA-12.3 — O aviso dispara somente com pendências e direciona ao item
  (CA-PI06, parcial: contagem congelada no instante do agendamento — limite
  de notificação local sem tarefa em segundo plano, declarado na UI).
- CA-12.4 — No Android, o aviso é entregue com o aplicativo encerrado; no
  navegador, somente com o aplicativo aberto (validação: Cen. 14 e 23).

Rastreabilidade: RF03; CA-PI06; Cen. 14, 16 e 23.

---

## 7. EP04 — Timer (foco em blocos)

### US-13 — Executar bloco com estado resistente à troca de contexto

Como Titular que alterna abas durante o foco, quero iniciar, pausar e retomar
o bloco sem perda de estado, para que o método sobreviva ao uso real.

Critérios de Aceitação:
- CA-13.1 — A troca de aba não zera o ciclo (estado persistido em
  `timer_state`); *Continuar* retoma do ponto de pausa; *Zerar* limpa sem
  disparar a folha de conclusão (validação: Cen. 11 e 21; CA-PI04).
- CA-13.2 — O relógio progride em tempo real (decorrido derivado, não
  acumulado por quadro; validação: Cen. 11 — relógio quadrático é regressão
  conhecida).
- CA-13.3 — Sequências de pausa/retoma não produzem laços concorrentes de
  animação nem ciclo de duração nula em `00:00` (validação: Cen. 21).

Rastreabilidade: RF04; CA-PI04; Cen. 11 e 21.

### US-14 — Configurar a duração do bloco

Como Titular cuja disponibilidade diária varia, quero selecionar a duração do
bloco entre presets (5, 15, 25 ou 45 min; padrão 25), para que o bloco se
ajuste ao tempo disponível sem digitação.

Critérios de Aceitação:
- CA-14.1 — Relógio, barra de ciclo, faixa ("termina às HH:MM") e título da
  folha de conclusão refletem a duração selecionada (validação: Cen. 22).
- CA-14.2 — A preferência persiste entre execuções (tabela `meta`;
  validação: Cen. 22).
- CA-14.3 — Alteração de duração com ciclo em curso zera o bloco (progresso
  medido sob régua alterada é descartado; validação: Cen. 22).

Rastreabilidade: RF04 (extensão de configuração, TAP §7); Cen. 22.

### US-15 — Receber aviso exclusivamente no término do bloco

Como Titular em sessão de foco, quero o aviso de término — e apenas ele —
com o progresso do dia e as prioridades abertas, para que a notificação não
interrompa o bloco nem promova reabertura de escopo.

Critérios de Aceitação:
- CA-15.1 — A folha `BlocoConcluido` exibe `x/3 concluídas — NN%` e as
  prioridades abertas; com as três concluídas, propõe pausa (validação:
  Cen. 12).
- CA-15.2 — A folha não oferece criação de 4ª prioridade e não é exibida
  durante o ciclo (validação: Cen. 12).
- CA-15.3 — A pausa cancela o aviso agendado (validação: Cen. 23).
- CA-15.4 — Com o aplicativo encerrado (Android), o término produz uma
  notificação de sistema agendada pelo tempo restante; com o aplicativo
  aberto, a notificação é suprimida e a folha é o meio de informação
  (validação: Cen. 23).

Rastreabilidade: RF07; CA-PI07; Cen. 12 e 23.

---

## 8. EP05 — Revisão (indicadores da semana)

### US-16 — Consultar indicadores reais da semana

Como Titular que ajusta a rotina por evidência, quero os indicadores da
semana (dias com inbox zerado, saídas registradas, horário médio de saída),
para que a retroalimentação não dependa de percepção.

Critérios de Aceitação:
- CA-16.1 — Os indicadores derivam exclusivamente do SQLite (`events`,
  `saida_log`) e convergem com os dados da tela do dia (validação: Cen. 15;
  CA-PI05).
- CA-16.2 — Falhas de leitura nunca renderizam valores default: o painel
  "Não consegui ler seu dia" com ação *Tentar de novo* substitui qualquer
  exibição (validação: Cen. 20).
- CA-16.3 — O retorno à aba recalcula os indicadores (remontagem de tela não
  congela dados de sessão anterior; validação: Cen. 20).

Rastreabilidade: RF08; CA-PI05; Cen. 15 e 20.

### US-17 — Registrar o ajuste deliberado da semana

Como Titular que converte indicador em decisão, quero persistir um ajuste
escrito para a semana seguinte e consultar o histórico, para que a revisão
produza compromisso operacional.

Critérios de Aceitação:
- CA-17.1 — O ajuste é persistido em `ajustes_semanais` e listado em
  "Ajustes anteriores" (validação: Cen. 15).

Rastreabilidade: RF08; Cen. 15.

---

## 9. Requisitos não funcionais transversais

| RNF | Enunciado | Evidência de verificação |
|---|---|---|
| RNF01 | Tipografia mínima de 16px; alvos de toque ≥ 44pt (rascunho: 48dp); redundância não cromática em estados | Cen. 9; DESIGN.md; TAP §7 |
| RNF02 | Transição entre telas em menos de 2 s | Cen. 11 (tempo real do relógio) |
| RNF03 | Arquitetura 100% local: nenhuma consulta de rede em qualquer fluxo; persistência SQLite com 9 tabelas | TAP §7–8; relatório §4; Cen. 1–23 |
| — | Interface integralmente em português | TAP §7 |
| — | Tema claro; contraste ≥ 4,5:1 sobre faixas coloridas | DESIGN.md; correção de 01/10 (contraste 4,41→≥4,5) |
| — | Avisos operantes no navegador (shim de `Alert`, no-op em react-native-web) | `src/lib/notify.ts`; Cen. 13 |

## 10. Matriz de rastreabilidade

| História | RF | CA-PI | Cenários |
|---|---|---|---|
| US-01 / US-02 / US-03 (autenticação) | — (TAP §7) | — | 1, 2, 3, 13, 15 |
| US-04 (captura) | RF01 | CA-PI01 | 4 |
| US-05 (promoção) | RF05 | CA-PI01 | 5, 17 |
| US-06 (limite de 3) | RF02 | CA-PI02 | 6 |
| US-07 (conclusão/progresso) | RF06 | CA-PI04 | 7, 18 |
| US-08 (manutenção de itens) | RF01 | CA-PI01 | 8, 19 |
| US-09 (prazo não cromático) | — (RNF01) | — | 9 |
| US-10 (checklist) | RF03 | CA-PI03 | 10 |
| US-11 (registro de saída) | RF03 | CA-PI03 | 10 |
| US-12 (lembrete de saída) | RF03 | CA-PI06 | 14, 16, 23 |
| US-13 (estado do bloco) | RF04 | CA-PI04 | 11, 21 |
| US-14 (duração configurável) | RF04 | — | 22 |
| US-15 (aviso de término) | RF07 | CA-PI07 | 12, 23 |
| US-16 (indicadores) | RF08 | CA-PI05 | 15, 20 |
| US-17 (ajuste escrito) | RF08 | — | 15 |

Cobertura: RF01–RF08 integralmente mapeados; CA-PI01–CA-PI07 integralmente
mapeados; 29 cenários citados direta ou indiretamente.

## 11. Restrições de escopo (não geram história)

Conforme TAP §8, o backlog não contempla: sincronização entre aparelhos e
backend; dependência de internet; sugestão automática de prioridades;
gamificação; geofencing; notificação de sistema no navegador; exportação de
dados; recuperação de senha por e-mail; iOS validado; idiomas além do
português. Demandas nessas classes seguem para o backlog do TCC 2.

## 12. Notas de especificação (divergências entre artefatos)

Registro de conflitos detectados entre artefatos e o tratamento adotado:

1. **Fonte do rol RF/RNF** — as definições nominais de RF01–RF08 e
   RNF01–RNF03 constam do rascunho `lixeira/trabalho-pi.md` (não
   versionado); o relatório final cita os identificadores sem defini-los
   nominalmente. Prevalecem as definições do rascunho, confirmadas por
   aderência ao código (RF07) e ao TAP.
2. **RF03** — o rascunho fixa "até 5 itens"; o TAP §7 e o Cen. 10 estabelecem
   checklist sem teto. Prevalece o TAP (artefato contratual).
3. **RF04** — o rascunho fixa 25 min; a duração configurável (5/15/25/45) é
   prevista no TAP §7 e validada no Cen. 22. Prevalece o TAP.
4. **RNF03** — o rascunho define "Android SDK mínimo 21"; o relatório (§4)
   vincula RNF03 à arquitetura 100% local. Ambas as restrições são
   verdadeiras e mantidas.
5. **Autenticação** — fora do rol RF01–RF08; especificada aqui (US-01 a
   US-03) com motivação de segurança de sessão e proteção da base local,
   conforme decisão do Product Owner: o aplicativo **não é multiperfil**.
