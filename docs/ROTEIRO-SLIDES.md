# Roteiro de slides — Minha Rotina (banca do PI, dez/2026)

Roteiro para montar a apresentação da banca. Cada slide traz: **o que vai no
slide**, **de onde vem o conteúdo** (arquivo do projeto — nada inventado),
**dica visual** e uma **fala sugerida**.

> ⚠️ **Pendência 1 — logo da faculdade:** não existe no projeto (verificado:
> só existe a logo do app, `src/components/Logo.tsx`). Me manda o PNG/JPG da
> logo da faculdade que eu encaixo na capa.
>
> ⚠️ **Pendência 2 — tempo de apresentação:** confirmar com o professor. O
> roteiro está montado para ~10 min + arguição.

---

## 1. Mapa: o que o professor pediu → slides

| Critério do professor | Slide |
|---|---|
| Capa (logo da faculdade + nomes) | 1 |
| Introdução | 2 |
| Objetivo Geral | 3 |
| Objetivo Específico | 4 |
| Interdisciplina | 5 (+ 6, 7, 8 — um por disciplina, com código) |
| Cronograma (o mesmo do trabalho) | 9 |
| Tecnologias | 10 |
| Apresentação do app e seu desenvolvimento | 11 e 12 |

Extras que ajudam na arguição: slide de **resultados honestos** (com a
limitação do Android) e slide de **fechamento**.

---

## 2. Identidade visual (use a mesma paleta do app)

Do `src/lib/theme.ts` (tema "Papel & Aurora"):

| Uso | Cor |
|---|---|
| Fundo dos slides | papel claro `#F4F2EC` |
| Disciplina **Mobile** | azul `#1D4ED8` |
| Disciplina **POO** | verde `#15803D` |
| Disciplina **Avaliação de Software** | âmbar `#B45309` |
| Texto | marrom café `#44403C` |

Regra prática: **cor = disciplina**. O cronograma, os pilares e os slides de
disciplina usam a mesma cor da mesma disciplina — a banca "lê" a cor sem você
explicar.

---

## 3. Slide a slide

### Slide 1 — Capa
- Logo da faculdade (⚠️ pendente), título **Minha Rotina**, subtítulo
  "aplicativo de organização de rotina 100% local".
- Nomes: **Helian Felipe Rodrigues dos Santos** e **Mateus dos Santos Ribeiro**.
- Curso: Análise e Desenvolvimento de Sistemas · Orientação: Prof. Sosthenes
  Carlos Ferreira do Nascimento · Dezembro/2026.
- **Visual:** faixa verde no topo (igual à faixa do app), logo do app no canto.

### Slide 2 — Introdução (o problema)
- A rotina antes do app: *"conferir os itens no quarto e lembrar do que faltou
  já na escada"*; listas de 20+ tarefas que **paralisam** em vez de ajudar;
  prazos perdidos no meio de anotações espalhadas; apps que exigem conta, nuvem
  ou inglês.
- **Origem:** Introdução do relatório (`docs/…PI v7.1.docx`, seção 1).
- **Visual:** 3 ícones (cabeça esquecida / lista gigante / relógio).
- **Fala:** "O problema não é falta de organização — é falta de um lugar único
  que caiba no bolso e funcione sem internet."

### Slide 3 — Objetivo Geral
- Um aplicativo mobile, **100% local, em português, offline**, que tira a rotina
  da cabeça: capturar, escolher no máximo 3 prioridades do dia, sair sem
  esquecer, focar e revisar a semana.
- **Origem:** TAP / relatório (objetivo geral).

### Slide 4 — Objetivo Específico (8 itens, do relatório)
1. Inbox com captura rápida (RF01) · 2. Hoje com no máximo 3 prioridades (RF02)
3. Checklist de saída (RF03) · 4. Timer Pomodoro configurável (RF04)
5. Promover ideia a prioridade (RF05) · 6. Barra de progresso (RF06)
7. Aviso ao fim do bloco (RF07) · 8. Revisão semanal (RF08)
- **Dica:** 2 colunas de 4, com o código RF/RNF em badge colorido.

### Slide 5 — Interdisciplina (3 pilares) 🏛️
- **Imagem dos 3 pilares: PENDENTE.** Tentei gerar a arte automaticamente e o
  serviço de imagens recusou (cota esgotada do plano gratuito ─ volta em ~8h).
  Três caminhos, do mais rápido ao mais bonito:
  1. **Formas nativas do PowerPoint:** 3 retângulos com capitel (retângulo
     estreito em cima, grosso embaixo) nas cores azul/verde/âmbar + uma base
     cinza. Fica limpo e é vetor (não perde qualidade).
  2. **Imagem de banco:** busque "three greek columns illustration" em site de
     imagem livre e pinte por cima, se precisar.
  3. **Eu gero de novo** quando a cota liberar (me avisa).
- Ordem das cores: **azul = Mobile**, **verde = POO**, **âmbar = Avaliação de
  Software**. Escreva os nomes das disciplinas **no slide** (texto de verdade),
  não na imagem — fonte melhor e você controla o tamanho.
- Embaixo de cada coluna, 2–3 linhas do que a disciplina deu ao produto:
  - **Mobile:** a forma — Expo, React Native, telas por rota, 5 abas.
  - **POO:** a arquitetura — Singleton no banco, Observer no contador do Inbox.
  - **Avaliação de Software:** a régua — 7 critérios de aceite mensuráveis,
    29 cenários de teste, verificação estática.
- **Fala:** "As três disciplinas não fizeram 'partes' do app — cada uma sustentou
  uma coluna: sem Mobile não há app, sem POO o banco vira bagunça, sem
  Avaliação não sabemos se está pronto."
- **Origem:** seção INTERDISCIPLINARIDADE do relatório.

### Slide 6 — Disciplina: Mobile (estrutura + código)
- **Estrutura usada** (árvore real do projeto):

```
App.tsx                 # Stack (login) + Tabs (5 abas) + tema
app/                    # uma pasta por tela (rotas por pasta)
├─ auth.tsx             # login e cadastro com validação
├─ (tabs)/hoje.tsx      # prioridades + captura + inbox
├─ (tabs)/saida/index.tsx
├─ (tabs)/timer/index.tsx
├─ (tabs)/revisao/index.tsx
└─ (tabs)/perfil/index.tsx
src/components/         # 14 componentes com props (HojeItem, StatCard…)
src/lib/                # banco, tema, senha, sessão, limites
hooks/                  # useHoje, useSaida, useTimer, useInbox
```

- **Trecho de código** (`hooks/useHoje.ts:6-24`) — hook customizado que isola a
  tela dos detalhes do banco:

```ts
export function useHoje() {
  const [items, setItems] = useState<HojeItem[]>([]);
  const [loading, setLoading] = useState(true);
  const fetchItems = useCallback(async () => {
    const db = await DatabaseSingleton.getInstance();
    setItems(await db.getHojeItems());
  }, []);
  useEffect(() => { fetchItems(); }, [fetchItems]);
  // …toggleItem, deleteItem, getProgress
}
```

- **Fala:** "Cada tela tem sua pasta; os dados passam por hooks — a tela só
  mostra. Se amanhã nascer uma aba nova, é uma pasta a mais e uma linha no
  navegador de abas."

### Slide 7 — Disciplina: POO (o código que prova)
- Dois padrões, com o trecho real:
  - **Singleton** (`src/lib/database.ts:6-19`) — uma única conexão com o banco:

```ts
class DatabaseSingleton {
  private static instance: DatabaseSingleton | null = null;
  private constructor() {}
  static async getInstance(): Promise<DatabaseSingleton> {
    if (!DatabaseSingleton.instance) {
      DatabaseSingleton.instance = new DatabaseSingleton();
    }
    return DatabaseSingleton.instance;
  }
}
```

  - **Observer** (`src/lib/inboxCount.ts:1-13`) — a badge do Inbox se inscreve e
    é avisada quando o contador muda:

```ts
const listeners = new Set<Listener>();
export function subscribeInboxCount(listener: Listener): () => void {
  listeners.add(listener);
  listener(count);
  return () => { listeners.delete(listener); };
}
```

- **Fala:** "POO aqui não é quadro na parede: é o que impede duas telas de
  abrirem o mesmo banco e o que faz a badge do Inbox atualizar sozinha."

### Slide 8 — Disciplina: Avaliação de Software (código + régua)
- **Critério de aceite virou código** (`src/lib/limites.ts:20`) — CA-PI02:

```ts
export const LIMITE_FOCO_DIA = 3;
```

  *"Antes o 3 vivia em dois lugares e um mudou sem o outro — nenhum teste
  pegou. Fonte única resolve por construção."* (comentário do próprio arquivo)
- **Verificação** (`src/lib/password.ts:22-31`): o login refaz o hash com o salt
  e compara — senha nunca é guardada pura.
- **Números da validação:** 7 critérios de aceite (CA-PI01–07) · 29 cenários de
  teste manual · `tsc --noEmit`: **0 erros** · ESLint: **0 erros** · 0 chamadas
  de rede no código-fonte (sustenta o RNF03) · 6 de 7 critérios cumpridos.
- **Fala:** "Avaliação de Software é o que separa 'funciona na minha mão' de
  'está provado'. Cada requisito tem cenário, e o critério de aceite mais
  frágil está registrado como pendente — não escondido."

### Slide 9 — Cronograma (colorido, melhor explicado)
O mesmo cronograma do trabalho (`Tabela 2` / seção 12 do TAP), com **cor por
disciplina** e **marcos**:

| Etapa | Set | Out | Nov | Dez | Cor |
|---|---|---|---|---|---|
| Gerenciamento do PI | ● | ● | ● | ● | cinza |
| Requisitos e modelagem (RF, RNF) | ● | | | | âmbar |
| Protótipo de telas | ● | | | | azul |
| Programação — Setup Expo e banco local | ● | | | | azul |
| Programação — Inbox e Hoje (**Sprint 1**) | ● | | | | azul |
| Programação — Saída e Timer (**Sprint 2**) | ● | ● | | | azul |
| Programação — Revisão e integração local | ● | ● | | | azul |
| Qualidade — TypeScript, ESLint, usabilidade | ● | ● | | | âmbar |
| Testes manuais (29 cenários) e regressão | | ● | ● | | âmbar |
| Documentação — TAP, EAP e DER | ● | | | | verde |
| Documentação — Relatório ABNT e figuras | | ● | ● | ● | cinza |
| Validação no aparelho Android (CA-PI07) | | | ● | ● | âmbar |
| Congelamento do código e ensaio da demo | | | | ● | cinza |
| **Banca / defesa do PI** | | | | ● | preto |

**Marcos para destacar na fala:** fim da **Sprint 1** (Inbox + Hoje
funcionando), fim da **Sprint 2** (5 abas de ponta a ponta), **banca em dezembro**.
- **Melhoria em relação ao trabalho:** no trabalho as barras são 16 colunas de
  semana (S1–S16); no slide agrupe por **mês** (mesmos dados, legível de longe) e
  pinte por disciplina. Se quiser fiel à folha, mantenha as 16 semanas — a cor
  por disciplina já resolve a leitura.
- **Fala:** "Entregamos em três blocos de construção, com qualidade e teste
  entrando desde a terceira semana — e a única faixa que ainda não fechou é a
  validação no aparelho Android."

### Slide 10 — Tecnologias
- **React Native + Expo** (a forma), **TypeScript** (tudo tipado),
  **expo-sqlite** (banco local, 9 tabelas), **React Navigation** (Stack + Tabs),
  tema próprio em `src/lib/theme.ts`.
- **Destaque honesto:** o edital recomenda **Expo Router**; o app usa **React
  Navigation** (a outra navegação oficial do RN) — a migração é o próximo passo.
- **Fala:** "Escolhi SQLite local porque rotina não pode depender de internet."

### Slide 11 — Apresentação do app (a demo, nessa ordem)
1. Login/cadastro com validação + assistente de recuperação
2. **Hoje:** captura no "o que está na sua cabeça?" → promove a prioridade →
   conclui (barra enche)
3. **Timer:** inicia/pausa bloco Pomodoro configurável
4. **Revisão:** números da semana + ajuste escrito
5. **Saída:** checklist no ponto de ação + lembrete 15 min antes
6. **Perfil:** nome, foto, trocar senha, excluir conta
- **Armadilhas:** no navegador, **só uma aba** usa o banco (SQLite/OPFS); o app
  trancado no assistente de recuperação **é esperado** para conta sem
  pergunta/código.
- **Origem:** `docs/PREPARACAO-AVALIACAO.md` (roteiro de demo) e
  `docs/TESTES-MANUAIS.md`.

### Slide 12 — Desenvolvimento (como foi construído)
- 3 sprints de duas semanas · versionamento Git com commit por entrega ·
  verificação estática contínua (TypeScript + ESLint) · 29 cenários manuais ·
  14 componentes reutilizáveis · 5 hooks customizados · 9 tabelas SQLite.
- **Fala:** "Cada commit é um ponto de retorno; cada tela tem seu hook; cada
  regra de negócio mora em um arquivo só."

### Slide 13 — Resultados e limitações (o slide que ganha confiança)
- **Cumprido:** 6 dos 7 critérios de aceite verificados em navegador; 0 erros
  de tipo/lint; app funcional offline.
- **Pendente (de verdade):** CA-PI07 — validação em aparelho Android por QR; a
  rede do ambiente impediu a conexão. *"Nenhum resultado aqui é validação em
  Android — a limitação está registrada no relatório, subseção 8.3."*
- Próximo passo: migrar para Expo Router.

### Slide 14 — Fechamento
- "Um app que cabe no bolso, funciona sem internet e respeita quem tem
  dificuldade de lembrar das coisas."
- Obrigado / perguntas. (Deixe o celular com o app aberto para a arguição.)

---

## 4. Ordem final sugerida (14 slides)

`1 Capa → 2 Introdução → 3 Objetivo Geral → 4 Objetivo Específico → 5 Interdisciplina (pilares) → 6 Mobile → 7 POO → 8 Avaliação → 9 Cronograma → 10 Tecnologias → 11 Demo do app → 12 Desenvolvimento → 13 Resultados e limitações → 14 Fechamento`

Se o tempo for curto (5 min): funda 12+13 e vá direto para a demo — a demo é
o que o professor mais pesa.