# EAP — Minha Rotina (Estrutura Analítica do Projeto)

Decomposição orientada a entregas. Base: `TAP-PI-Minha-Rotina.md` §6 (objetivos), §11 (dupla), §12 (cronograma) e §13 (aceite).

## Visão hierárquica

```
1. Gerenciamento do PI
2. Requisitos e modelagem
3. Aplicativo mobile
4. Testes e qualidade
5. Entrega e banca
```

## Dicionário da EAP

### 1. Gerenciamento do PI
| Pacote | Entrega | Sprint |
|---|---|---|
| 1.1 TAP | Termo de abertura aprovado | S1 |
| 1.2 EAP | Este documento | S1 |
| 1.3 Slide | Apresentação de 10 min | S3 |
| 1.4 Banca | Demo viva via QR + arguição | Banca |

### 2. Requisitos e modelagem
| Pacote | Entrega | Sprint |
|---|---|---|
| 2.1 Requisitos | Lista de RFs + histórias de usuário (backlog com épicos e rastreabilidade até os casos de teste) + regras por tela | S1 |
| 2.3 Protótipo de telas | `telas-minha-rotina.md` (M1, superado pela implementação) | S1 |

### 3. Aplicativo mobile (Expo + TypeScript + SQLite, 100% offline)
| Pacote | Entrega | Sprint | Aceite |
|---|---|---|---|
| 3.1 Setup | Projeto Expo, navegação por abas, banco local (Singleton) | S1 | CA-PI07 |
| 3.2 Inbox | Add/list/del <10s offline, 50 itens sem travar | S1 | CA-PI01 |
| 3.3 Hoje | Aba própria com Inbox + captura + até 3 prioridades + barra de progresso | S1 | CA-PI02 |
| 3.4 Saída | Checklist editável livre + hora salva + 1 alarme local | S2 | CA-PI03, CA-PI06 |
| 3.5 Timer | Pomodoro de duração configurável (padrão 25:00) start/pause + notificação ao encerrar bloco | S2 | CA-PI04 |
| 3.6 Revisão | Resumo da semana (dias com inbox zerado, saídas, horário médio) + ajuste escrito + perfil | S3 | CA-PI05 |

### 4. Testes e qualidade
| Pacote | Entrega | Sprint |
|---|---|---|
| 4.1 Casos de teste | 29 cenários de teste manual | S3 |
| 4.2 Validação de aceite | Checklist CA-PI01 a CA-PI07 executado na demo | Banca |

### 5. Entrega e banca
| Pacote | Entrega | Quando |
|---|---|---|
| 5.1 Instalável | APK instalado + QR testado em 1 Android | S3 |
| 5.2 Backup | Vídeo de 60s da demo (contingência sem rede) | S3 |
| 5.3 Congelamento | Código congelado 3 dias antes da banca | -3 dias |

## Marcos

| Marco | Critério de saída |
|---|---|
| M1 (fim S1-S2) | Inbox + Hoje rodando via QR em 1 Android (demo viva) |
| M2 (fim S3-S4) | Saída + Pomodoro com fluxo da manhã testado |
| M3 (fim S5-S6) | Revisão + Perfil + slide + 29 cenários de teste manual |
| Banca | Demo de 10 min sem crash + arguição |
