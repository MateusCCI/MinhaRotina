# Preparação para a Avaliação — Desenvolvimento de Sistemas (React Native)

**Disciplina:** ADS4 — Programação Mobile · **Valor:** 25 pontos
**Projeto:** Minha Rotina (React Native + TypeScript + expo-sqlite + React Navigation)
**Status do código em 16/11/2026:** `console.log` de depuração removidos de `src/lib/database.ts` (26 linhas), typecheck e lint limpos.

---

## 📊 Análise de lacunas — nota estimada por critério

| # | Critério (pts) | Situação no projeto (✔️ verificado) | Nota provável |
|---|---|---|---|
| 1 | Funciona (5,0) | App completo: 5 abas (Hoje, Saída, Timer, Revisão, Perfil), auth + recuperação de senha, SQLite local, funciona no Android/web. **Só cai se travar na hora** | **5,0** |
| 2 | Apresentação (7,5) | Depende de você no dia. É o maior peso — por isso o roteiro abaixo | 5,0–7,5 |
| 3 | Organização (2,5) | TypeScript em tudo ✔️, pastas `app/` + `src/components` + `src/lib` + `hooks/` ✔️. ⚠️ Estilos no mesmo arquivo (não em `styles.ts`), telas com nomes minúsculos (`auth.tsx`) em vez de `AuthScreen/` | 1,5–2,0 |
| 4 | Componentização (2,5) | 14 componentes reutilizáveis com props (`ScreenShell`, `HojeItem`, `CaptureInput`, `StatCard`, `ProgressBar`...) | **2,5** |
| 5 | Hooks corretos (2,5) | `useState` com nomes significativos (`email`, `senha`, `items`) ✔️, `useEffect` com array de dependências correto (`App.tsx`: init do DB uma vez; `useHoje`: busca no `mount`) ✔️, `useCallback` + hooks customizados (`useHoje`, `useSaida`, `useTimer`, `useInbox`) ✔️✔️ | **2,5** |
| 6 | Navegação (2,5) | Stack (auth) + Tabs (5 áreas) organizados ✔️, nomes com significado ✔️. ⚠️ O edital **recomenda Expo Router** (`app/_layout.tsx`, rotas-pasta); o projeto usa **React Navigation** — outra navegação oficial do RN, mas não a pedida literalmente | 1,5–2,0 |
| 7 | Interface (2,5) | Tema próprio (`src/lib/theme.ts`), cores por família (`accents`), Flexbox, sem medidas fixas tipo `marginTop: 100`, `StyleSheet.create` em 23 arquivos | **2,0–2,5** |

**Total provável:** ~18,5–22 / 25. A faixa depende quase toda da **Apresentação** e de como o professor encarar a navegação React Navigation vs Expo Router.

### Pontos fortes para destacar
- **Offline-first:** tudo roda local com `expo-sqlite`, 9 tabelas — zero backend, zero custo.
- **Senha nunca é salva pura:** SHA-256 + salt de 16 bytes (`src/lib/password.ts`).
- **Regra de negócio num lugar só:** o limite de 3 prioridades por dia mora em `src/lib/limites.ts` e o banco lê de lá — não há número mágico espalhado.
- **Estado do banco é a fonte da verdade:** o toggle regrava e relê o banco em vez de inverter estado local (`hooks/useHoje.ts`) — evita lista divergente do que foi salvo.
- **Validação de formulário** (input de email/senha com mensagem de erro), **recuperação de senha** com pergunta/código — está nos **Diferenciais** do edital.

### Armadilhas a evitar na demo
- Se apresentar na web, **fechou as outras abas?** O SQLite (OPFS) só abre em 1 aba — o próprio app mostra tela de erro explicando isso.
- O app trancado no assistente de "Configurar recuperação" **é comportamento esperado** para conta sem pergunta/código, não bug — saiba explicar.

---

## 🎤 Roteiro de apresentação (5–7 minutos)

> Antes de começar: 3 respirações. Fala devagar. Você conhece esse código melhor que ninguém na sala.

**1. Abertura (30 s)**

> "Meu projeto é o **Minha Rotina**, um app de organização pessoal para quem precisa tirar o dia do papel: capturar ideias, transformar em no máximo 3 prioridades do dia, timer de foco e revisão do dia. Feito com React Native, TypeScript e SQLite local — funciona offline, não depende de servidor."

**2. Demonstração (2–3 min) — siga este fluxo, nessa ordem:**

1. **Tela de login** → mostra os dois campos com validação → entra. *(Enquanto digita, fale: "o login usa senha com hash SHA-256 e salt — nunca guardo senha pura".)*
2. **Aba Hoje** → captura uma coisa no input "o que está na sua cabeça?" → promove para prioridade → marca como concluída. *(Fale: "o limite de 3 prioridades é regra de negócio em `limites.ts`, aplicada no banco".)*
3. **Aba Timer** → inicia e pausa um bloco de foco.
4. **Aba Revisão** → mostra os números do dia.
5. **Aba Saída** → registra o que você soltou conscientemente (isso é a proposta do app).
6. **Aba Perfil** → nome, foto, troca de senha, esqueci a senha.

**3. Como o código está organizado (1–2 min)** — abra o editor e mostre na ordem:

```
App.tsx          → pilha de autenticação (Stack) + abas (Tabs) + tema da navegação
app/             → as telas (auth, configurar-recuperacao, recuperar-senha, (tabs)/…)
src/components/  → 14 componentes reutilizáveis (ScreenShell, HojeItem, StatCard…)
src/lib/         → banco (database.ts), tema, sessão, senha, sessão, notificações
hooks/           → hooks customizados: useHoje, useSaida, useTimer, useInbox
```

> "Cada tela tem a sua pasta e seu `index.tsx`; os componentes recebem props e não duplicam código; a regra do limite mora num arquivo só."

**4. Fechamento (30 s)**

> "Escolhi fazer offline-first com SQLite porque a rotina não pode depender de internet. Se fosse refazer com mais tempo, migraria a navegação para Expo Router, que é a estrutura recomendada pelo edital — hoje o app usa React Navigation, que é a outra navegação oficial do React Native."

*(Admitir o gap antes que perguntem vale mais que tentar esconder.)*

**Apoio visual:** `docs/Projeto_Minha_Rotina.pptx` (13 slides, v. 11/11) ou `docs/Minha_Rotina.pptx` (mais recente, 12/11) — use se quiser abrir com capa/problema/solução.

---

## ❓ Perguntas prováveis e respostas-modelo (treine em voz alta)

**"O que é useState? Onde você usa?"**
> "É o hook que guarda estado dentro da tela. Exemplo: em `app/auth.tsx` eu tenho `const [email, setEmail] = useState('')` e `const [senha, setSenha] = useState('')` — cada tecla chama o `setEmail`, o React redesenha o campo com o valor novo."

**"Por que useEffect com array vazio no final?"**
> "O array de dependências diz *quando* o efeito roda. Com `[]` ele roda uma vez só, quando a tela abre — é o caso do carregamento inicial do banco, em `App.tsx`. Sem o array, ele rodaria em toda renderização e chamaria o banco infinitamente."

**"O que é um hook customizado? Mostra um."**
> "É uma função que junta hooks para a tela não precisar saber dos detalhes. O `useHoje` devolve `items`, `loading`, `toggleItem`, `deleteItem`; por dentro ele faz `useState` + `useEffect` + chamadas ao banco. A tela só mostra a lista."

**"Como funciona o login?"**
> "`handleLogin` em `app/auth.tsx` pega email e senha, normaliza o email (trim + minúsculas), chama `verifyPassword` — refaz o hash com o salt salvo e compara. Se bater, grava a sessão em `src/lib/session.ts` e o `App.tsx` re-renderiza mostrando as abas em vez do login."

**"Onde ficam os dados? O que é SQLite?"**
> "Num banco SQLite dentro do app, via `expo-sqlite`. São 9 tabelas: `users`, `inbox_items`, `hoje_items`, `saida_items`, `saida_log`, `events`, `ajustes_semanais`, `timer_state`, `meta`. O acesso passa por um singleton, `DatabaseSingleton`, para não abrir duas conexões no mesmo banco."

**"O que é componentização? Mostra um exemplo."**
> "Peças de interface reutilizáveis com props. O `<HojeItem item={…} onToggle={…} />` é usado na lista de hoje; sem ele, o bloco inteiro seria copiado a cada linha. Componente não sabe de onde veio o dado — recebe por props e avisa por callback."

**"Por que a pasta se chama `(tabs)`?"**
> "Parênteses indicam um grupo organizador: agrupa as telas das abas sem virar caminho na navegação. É a mesma convenção que o Expo Router usa para grupos de rotas."

**"Por que não useEffect sem dependências?"**
> "Porque roda depois de *toda* renderização — efeito em loop. O correto é declarar o que ele observa: `[]` para uma vez, `[userId]` quando depende da sessão."

**"O que é validação de formulário no seu app?"**
> "O email passa por uma expressão regular (`isValidEmail`) e a senha tem mínimo de 4 caracteres (`MIN_PASSWORD`) e nunca é salva pura — vai como hash SHA-256 com salt aleatório."

**"O que é o limite de 3? De onde vem?"**
> "Três prioridades por dia — mais que isso vira lista de afazeres comum e a pessoa não executa. Está declarado uma vez em `src/lib/limites.ts` e o banco aplica. Se mudar a regra, muda um arquivo só."

**"Se eu pedisse para você colocar mais uma aba amanhã, como seria?"**
> "Crio a pasta em `app/(tabs)/nova/` com `index.tsx`, o componente da tela, e registro no `Tab.Navigator` em `App.tsx` com nome, ícone e cor. Nada mais muda."

**"Por que React Navigation e não Expo Router?"** *(resposta honesta)*
> "O projeto começou antes de eu fixar essa decisão e o React Navigation é estável e bem documentado. Sei que o edital recomenda Expo Router, e a migração é o próximo passo natural."

---

## ✅ Checklist 30 minutos antes

- [ ] Celular/emulador com o app aberto e logado (conta demo pronta)
- [ ] Se for web: **fechou as outras abas** do endereço do app
- [ ] `expo start` rodando, QR code à mão
- [ ] Editor aberto nos 3 arquivos que vai mostrar: `App.tsx`, `app/auth.tsx`, `hooks/useHoje.ts`
- [ ] Leu este roteiro em voz alta **uma vez**
- [ ] Botão "Expo Go / Mostrar" testado: a tela não trava ao navegar entre as 5 abas
- [ ] Sabe o trio de frases: o que o app resolve · como o login funciona · por que offline

**Boa apresentação. Você construiu algo real — fale como dono.**
