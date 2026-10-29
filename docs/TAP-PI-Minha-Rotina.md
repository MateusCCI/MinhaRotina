TAP - Minha Rotina

Curso de Analise e Desenvolvimento de Sistemas - Brasilia-DF, setembro de 2026.

Termo de Abertura do Projeto Integrador Minha Rotina. Vale o que esta escrito aqui.

1. IDENTIFICACAO

Nome do projeto: Minha Rotina - app de organizacao de rotina
Grupo responsavel: Dupla Minha Rotina
Professor responsavel: Sosthenes Carlos Ferreira do Nascimento
Equipe do projeto: Mateus (Saida + Timer + SQLite + arquitetura) + Helian (Inbox + Hoje + Revisao + testes)

2. DISCIPLINAS VINCULADAS

Programacao para Dispositivos Moveis I; Programacao Orientada a Objetos; Topicos Avancados em ADS; Avaliacao de Software.

3. O QUE O PROJETO JUNTA

O projeto junta o que vimos nas materias: Mobile I (app com Expo + TypeScript e banco no proprio aparelho), Orientacao a Objetos (padroes Singleton no banco, Observer nos avisos e Strategy nos filtros), Topicos Avancados (requisitos e modelagem do banco) e Avaliacao de Software (criterios de aceite e testes manuais no celular).

4. PARA QUEM E

Gente de 18 a 45 anos com rotina picada (estudante, CLT, autonomo) que esquece o que ia levar ao sair, acumula anotacao no celular e largou outros apps por serem complicados. Foco em quem quer rotina simples, em portugues e sem criar conta.

5. JUSTIFICATIVA

Problema (antes): confere as coisas no quarto e lembra na escada, lista de 20 itens que trava, prazo curto perdido no meio de anotacao espalhada, app pedindo conta e servidor ou em ingles.

Mudanca (depois): anotar no Inbox em segundos, Hoje com ate 3 escolhidas na mao e barra de progresso com cor e percentual, botao HOJE que leva em 1 toque, checklist de saida com os itens que o trajeto pedir, timer de duracao ajustavel (25 min por padrao) que so avisa no fim do bloco. Tudo com os dados guardados no celular.

Base: GTD (ALLEN, 2015), de tirar tudo da cabeca e jogar num lugar so; intencao de implementacao (GOLLWITZER e SHEERAN, 2006); lembretes simples (JONES e outros, 2021). Viabilidade: Expo + expo-sqlite, custo zero, 2 pessoas, 6 semanas.

6. OBJETIVOS

OE1 (semanas 1-2): entregar Inbox + Hoje (anotar, listar, apagar e levar ate 3 para o Hoje) abrindo pelo QR em 1 Android. Prova: demo funcionando.

OE2 (semanas 3-4): entregar Saida (checklist livre + hora + 1 alarme) + timer de duracao ajustavel com iniciar e pausar. Prova: fluxo da manha testado.

OE3 (semanas 5-6): entregar aviso de fim de bloco + barra de progresso + Revisao (conta dias com inbox zerado) + slide + 23 casos de teste automatizados passando. Congelar o codigo 3 dias antes da banca.

7. ESCOPO DO PRODUTO — TERÁ

Escopo fechado do aplicativo:

- Conta local com e-mail e senha (hash SHA-256 com salt de 16 bytes), sem internet e sem servidor.
- Captura em inbox único em menos de 10 s, com prazo e categoria opcionais.
- Até 3 prioridades por dia, escolhidas manualmente. Ao atingir o limite, o app explica o motivo e oferece trocar uma das abertas ou deixar a nova para amanhã.
- Barra de progresso com cor dinâmica por faixa.
- Checklist de saída editável, sem teto de itens, na ordem do trajeto.
- Registro do horário de saída e lembrete agendado 15 min antes.
- Pomodoro com duração configurável (5, 15, 25 ou 45 min), pausa sem perder o estado e aviso de fim de bloco.
- Revisão semanal: dias com inbox zerado, saídas registradas, horário médio e ajuste escrito.
- Persistência local em SQLite, 9 tabelas, sem consultar rede em nenhuma etapa.
- Quatro abas (Hoje, Saída, Timer, Revisão), em português, tema claro e alvos de toque de 44 pt ou mais.

Entregáveis do projeto: app instalado por QR ou APK, EAP, 23 casos de teste manual, slide de 10 min e demo de 10 min sem travar.

8. ESCOPO DO PRODUTO — NÃO TERÁ

Fica registrado para o escopo não crescer durante o projeto:

- Servidor, backend ou sincronização entre aparelhos.
- Dependência de internet em qualquer etapa: o app não consulta rede.
- Sugestão automática de tarefa; a escolha é sempre da pessoa.
- Gamificação, pontos, medalhas ou recompensas.
- Geofencing ou aviso por localização.
- Notificação de sistema no navegador: no web o aviso vale apenas com o app aberto.
- Exportação de dados, compartilhamento entre usuários e integração com nuvem.
- Recuperação de senha por e-mail: a conta é local e não há back-end para enviar nada.
- Versão para iOS validada e integração com wearable.
- Outros idiomas além do português.

Ideia nova vai para a lista do TCC 2.

9. RESTRICOES

Prazo de 6 semanas ate a banca; equipe de 2 (sem designer e sem QA); orcamento zero; stack presa em Expo + TypeScript + SQLite; apresentacao pelo QR (precisa de 1 Android e Wi-Fi na hora para o Expo Go); codigo congela 3 dias antes.

10. RISCOS

Risco 1: Wi-Fi falhar na banca e o QR nao abrir. Chance media, efeito alto. O que fazer: levar app ja instalado + video de 60s de reserva.

Risco 2: SQLite travar em celular antigo. Chance baixa, efeito medio. O que fazer: trocar por AsyncStorage mantendo as mesmas funcoes.

Risco 3: Quererem enfiar mais funcao no fim. Chance alta, efeito alto. O que fazer: negar e anotar para o TCC 2.

Risco 4: Faltar arquivo na vespera. Chance baixa, efeito alto. O que fazer: checklist na vespera com os 4 docs e o prototipo.

11. QUEM FAZ O QUE

Mateus: Saida + Timer + SQLite + arquitetura.
Helian: Inbox + Hoje + Revisao + testes + EAP.
Prof. Sosthenes: orientacao + aceite.
Banca (3 materias): avalia demo + testes.

12. CRONOGRAMA (6 semanas ate a banca)

Setup + Inbox + Hoje: 2 semanas (S1-S2).
Saida + Timer: 2 semanas (S3-S4).
Revisao + slide + testes: 2 semanas (S5-S6).
Congelamento + demo: 3 dias (banca).

13. CRITERIOS DE ACEITE

CA-PI01: anotou, apareceu na hora; apagar nao trava com 50 itens.
CA-PI02: Hoje so deixa 3 (a 4a mostra aviso explicando a regra e oferece trocar uma das abertas ou adiar a nova).
CA-PI03: checklist termina em menos de 60s, 1 toque por item; hora salva.
CA-PI04: timer de 25 min com iniciar e pausar sem zerar ao trocar de aba.
CA-PI05: revisao conta os dias com inbox zerado, mostra as saidas registradas e o horario medio de saida.
CA-PI06: lembrete de saida agendado 15 min antes do horario escolhido; so toca se ha pendencia e abre o item.
CA-PI07: abre pelo QR no Android depois de instalado; sem travar em 10 min de demo.

14. APROVACOES

Brasilia-DF, ____ de ______________ de 2026.


_________________________________________
Prof. Sosthenes Carlos Ferreira do Nascimento
Gerente do Projeto / Orientador

_________________________________________
Mateus dos Santos Ribeiro
Helian Felipe Rodrigues dos Santos
Responsaveis pela equipe


_________________________________________
Prof. [PROFESSOR MOVEIS I]
Programacao para Dispositivos Moveis I

_________________________________________
Prof. [PROFESSOR POO]
Programacao Orientada a Objetos

_________________________________________
Prof. [PROFESSOR TOPICOS]
Topicos Avancados em ADS

_________________________________________
Prof. [PROFESSOR AVALIACAO]
Avaliacao de Software
