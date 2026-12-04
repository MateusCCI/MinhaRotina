# Ensaio de Perguntas — Avaliação de Projeto (Minha Rotina)

Complementa `PREPARACAO-AVALIACAO.md`. Aqui está a banca completa: o que ele pode perguntar, onde no código está a resposta, e como responder em 1–3 frases.

**Como usar:** bloco por bloco, em voz alta. Se travar numa, abre o arquivo citado e leia a resposta — depois fecha e responde de novo sem olhar. 2 voltas no arquivo > 10 voltas no celular.

**Regra de ouro da banca:** professor de projeto não quer resposta bonita — quer saber se **você entende o que você construiu**. Sempre termine a resposta apontando o arquivo: "…está em `src/lib/database.ts`".

---

## Bloco 1 — "Onde está…?" (o professor testa se você conhece seu próprio mapa)

| Pergunta | Resposta-modelo |
|---|---|
| Onde fica o login? | `app/auth.tsx`, função `handleLogin` (linha ~56). Valida e-mail, busca usuário, verifica senha, grava sessão. |
| Onde fica a navegação? | `App.tsx`: `Stack.Navigator` (Auth × Main) e `Tab.Navigator` (5 abas). Parâmetros das rotas em `app/(tabs)/`. |
| Onde ficam os estilos? | `StyleSheet.create` no fim de cada arquivo (23 ocorrências). Cores e espaçamentos centralizados em `src/lib/theme.ts`. |
| Onde ficam os componentes reutilizáveis? | `src/components/` — 14 componentes (ex.: `HojeItem.tsx`, `ScreenShell.tsx`, `StatCard.tsx`). |
| Onde ficam as regras de negócio? | `src/lib/limites.ts` (LIMITE_FOCO_DIA = 3, LIMITE_LIMPEZA_INBOX = 5) e o banco aplica em `database.ts` (`insertHojeItem` recusa além de 3). |
| Onde fica o banco? | `src/lib/database.ts`, classe `DatabaseSingleton` — abre uma conexão só, cria tabelas com `CREATE TABLE IF NOT EXISTS` e migrations incrementando colunas. |
| Onde fica a sessão? | `src/lib/session.ts` — variável de módulo + lista de ouvintes (pub/sub). `subscribeSession` devolve a função de "desinscrever". |
| Onde ficam os hooks customizados? | `hooks/`: `useHoje.ts`, `useSaida.ts`, `useTimer.ts`, `useInbox.ts`. |
| Onde fica a hash da senha? | `src/lib/password.ts` — SHA-256 com salt aleatório de 16 bytes via `expo-crypto`. |
| Onde fica o tema? | `src/lib/theme.ts` — `theme` (cores, spacing, radius, type) + `accents` (uma cor de família por aba). |

---

## Bloco 2 — React e TypeScript (a banca técnica básica)

**1. O que é JSX?**
É HTML dentro do JavaScript — na verdade vira chamada de função (`React.createElement`). Permite escrever `<Text>Oi</Text>` no lugar de chamadas aninhadas.

**2. O que é um componente?**
Uma função que recebe **props** e devolve a interface. Ex.: `<HojeItem item={…} onToggle={…} onDelete={…} />` — o componente não busca dado, recebe pronto e avisa quem chamou pelos callbacks.

**3. Diferença entre props e state?**
**State** é estado interno do componente (`useState`), muda com o tempo e redesenha a tela (ex.: `[email, setEmail]`). **Props** é o que o pai passa para o filho, só leitura (ex.: `item`, `onToggle`).

**4. Por que `useState` com nomes de verdade?**
O edital exige — `x` não diz nada. Em `auth.tsx`: `email`, `password`, `confirmPassword`, `busy`, `error`. Cada um diz o que é.

**5. O que faz o array em `useEffect(fn, [])`?**
É a lista de dependências: o efeito **só** re-executa quando algo nela muda. `[]` = uma vez, na montagem. `[userId]` = toda vez que a sessão troca (é assim no `App.tsx`). Sem array = toda renderização = loop.

**6. O que esse `return` dentro do useEffect faz?**
(Mostrar `App.tsx`: `useEffect(() => subscribeSession(setUserId), [])`) — devolve a função de limpeza. Quando a tela desmonta (ou o app fecha), React **desinscreve** o ouvinte. Sem isso, ouvintes mortos acumulam e disparam setState em componente que não existe mais.

**7. Você usou `useRef`? Por quê?**
Sim, várias vezes. No `auth.tsx`, `emailRef`/`passwordRef` apontam para os `TextInput` para o botão "next" do teclado pular para o próximo campo. No `useTimer`, refs guardam o tempo-base, o instante de início e o `requestAnimationFrame` — valores que mudam 60× por segundo **sem** rede/redesenhar a tela a cada quadro.

**8. O que é `useCallback`?**
Memoriza a função para ela não ser recriada a cada render. Uso: `handleToggle` em `hoje.tsx` — o componente filho (`HojeItem`) depende dela; recriar a função a cada tecla faria o filho redesenhar à toa.

**9. O que é TypeScript e por que você usou?**
JavaScript com tipos. Ex.: `HojeItem` em `src/lib/types.ts` — o editor avisa na hora se eu passar string onde espera número, antes de rodar o app. É o que o edital pede: código tipado, sem `any` solto.

**10. O que é uma interface? Onde tem uma?**
Contrato de forma de objeto. Em `types.ts`: `HojeItem`, `SaidaItem` (id, content, checked…). Em `HojeItem.tsx`: `HojeItemProps` — as props do componente, tipadas.

**11. O que é o `?.` e o `??`?**
`emailRef.current?.focus()` — se `current` for nulo, não explode, simplesmente não chama. `TAB_ACCENT[route.name] ?? 'inbox'` — se a rota não achar cor, cai no valor padrão.

**12. O que é `async/await`?**
Sintaxe para esperar operações que demoram (banco, senha) sem travar a tela. `await db.getHojeItems()` — a tela não congela enquanto o SQLite responde.

---

## Bloco 3 — O banco (o diferencial do projeto)

**13. Por que SQLite e não `AsyncStorage` ou API?**
O projeto é offline-first: a rotina não pode depender de internet ou servidor. SQLite é um banco completo dentro do aparelho, com tabelas e consultas SQL — o `expo-sqlite` expõe direto.

**14. Quais as 9 tabelas?**
`users`, `inbox_items`, `hoje_items`, `saida_items`, `saida_log`, `events`, `ajustes_semanais`, `timer_state`, `meta`.

**15. O que é um Singleton? Por que no banco?**
Uma classe com uma instância só para o app inteiro (`DatabaseSingleton.getInstance()`). Abrir duas conexões no mesmo arquivo SQLite causa lock/corrupção — por isso tudo passa por ele.

**16. E se o banco falhar na abertura?**
(Mostrar `App.tsx`) — o app não trava numa tela branca: cai na tela de erro "Fechar as outras abas" com botão "Recarregar". Na web, o OPFS (arquivo do SQLite no navegador) só deixa **uma aba** aberta por vez.

**17. Como você garante que o app tem a estrutura certa quando atualiza?**
O `init()` roda `CREATE TABLE IF NOT EXISTS` para as 9 tabelas e depois **migrations incrementais** (`ALTER TABLE ... ADD COLUMN`) com try/catch por coluna — banco antigo ganha as colunas novas sem perder dado.

**18. Por que o toggle RELÊ o banco em vez de inverter a tela?**
(Mostrar `hooks/useHoje.ts`) Inverter `checked` localmente criava duas verdades (tela e banco) divergindo. Hoje: grava, relê a lista do banco, redesenha. Um pouco mais de leitura, zero bug de sincronia.

**19. E o problema do duplo toque no checkbox?**
Dois toques rápidos enfileiravam dois toggles que se cancelavam — o "toque sumia". Resolvido com `emVoo = useRef(new Set())`: enquanto a escrita está em andamento, o segundo toque é ignorado.

**20. De onde vem o "3 por dia"?**
`LIMITE_FOCO_DIA = 3` em `limites.ts`. Antes o número existia em dois lugares e divergia sem quebrar nada. Fonte única → divergência impossível.

---

## Bloco 4 — Navegação

**21. Como funciona a navegação no seu app?**
Duas camadas. Por fora, um **Stack** (pilha): ou está na área de Auth ou na Main. Por dentro da Main, **Tabs**: Hoje, Saída, Timer, Revisão, Perfil. O `App.tsx` decide qual pilha mostrar pelo `userId`.

**22. Por que `(tabs)` com parênteses?**
Grupo organizador: junta as telas das abas numa pasta sem virar segmento de endereço — mesma convenção que o Expo Router usa para grupos de rotas.

**23. Por que não Expo Router (o edital pede)?**
Resposta honesta: decisão anterior ao edital, e React Navigation é a navegação mais consolidada do RN — o app nasceu nela. A migração é o próximo passo natural; a estrutura de pastas já espelha a recomendada (uma pasta por tela, `index.tsx`).

**24. O que acontece ao sair (logout)?**
`setSessionUser(null)` → o ouvinte no `App.tsx` reage → `userId` vira `null` → o Stack troca Main por Auth. Tudo isso porque a sessão é um pub/sub, não uma variável solta.

**25. O que é o `useSimpleNavigation`?**
Hook de `src/lib/navigation.ts` que dá um nome para a navegação que eu uso (`navigate`/`goBack`) em vez de casts soltos pelo código — os navegadores não declaram tipos de parâmetro ainda.

**26. Como o app sabe que não é o primeiro acesso?**
`getActiveUserId()` no `init()` do banco devolve o id salvo na tabela `meta` — restabelece a sessão sem "logar de novo" a cada abertura.

---

## Bloco 5 — Interface e acessibilidade (pontos de qualidade visual)

**27. O que é o `theme.ts` e por que cores por aba?**
`theme` = paleta única (bg, surface, text, primary, danger…) + `spacing/radius/type`. `accents` = cada aba tem sua família de cor (Hoje=âmbar, Saída=…, Timer=…). A faixa no topo de cada tela e o ícone da aba acesa dizem "onde você está" sem ler o rótulo.

**28. Por que `StyleSheet.create` e não style solto?**
O React valida e otimiza os estilos criados com `StyleSheet.create` — e o edital cobra isso como boa prática. Inline JSX (`style={{…}}`) só fica para valores dinâmicos, com parcimônia.

**29. E responsividade?**
Uso Flexbox (`flex: 1`, `justifyContent`, `alignItems`) e `minHeight`/`gap` em vez de medidas mágicas fixas como `marginTop: 100`. A lista rola com `ScrollView`; inputs têm `minHeight: 52` para alvo de toque confortável.

**30. Seu app é acessível? Como você sabe?**
Tem `accessibilityLabel` nos botões-ícone (ex.: "Mostrar senhas"), `accessibilityRole="checkbox"` e `accessibilityState` no item de hoje, e `accessibilityLiveRegion="polite"` na caixa de erro do login — leitor de tela anuncia o erro sem roubar o foco.

**31. O que é o `SafeAreaView`?**
Respeita notch e barra de status no iOS/Android — sem ele o conteúdo cola na câmera.

**32. O que é haptics?**
Vibração tátil (`expo-haptics`): o checkbox de hoje dá um "toque" físico ao marcar — feedback que reforça a ação.

---

## Bloco 6 — "Conta um bug que você corrigiu" (histórias que provam domínio)

Essas são as respostas que fazem o professor levantar a sobrancelha — conte no formato **"problema → por quê → como resolveu"**:

**H1. O relógio do timer acelerava.**
A versão anterior somava o intervalo dentro do acumulador — cada quadro somava de novo o tempo desde o início. 25 min acabavam em segundos. Correção: o estado mora em `baseRef` (segmentos congelados) + `startRef` (início do segmento atual), e o cálculo é `base + (agora − início)`, fora do acumulador. (`useTimer.ts`, comentário no topo)

**H2. O toque no checkbox sumia.**
Toque duplo → dois toggles que se anulavam. Correção: `useRef(new Set())` como trava — operação igual em andamento é ignorada. (`useHoje.ts`)

**H3. Tela e banco divergiam.**
Inverter o booleano localmente criava duas verdades. Correção: fonte única — grava no banco e relê. (`useHoje.ts`, `toggleItem`)

**H4. O número 3 morava em dois lugares.**
O banco recusava enquanto a tela dizia que havia espaço (ou o inverso) — e nenhum teste pegou, porque cada lado parecia certo sozinho. Correção: `limites.ts` como fonte única. (`src/lib/limites.ts`)

**H5. O app derrubava na abertura no Expo Go.**
`expo-notifications` é módulo nativo — `require` cru no escopo do módulo derrubava o app **antes** da primeira tela. Correção: carga protegida (`semNotificacaoDeSistema()` / `moduloNotificacoes()`) com fallback silencioso. (`App.tsx`)

**H6. O app desliga os ouvintes sozinho.**
A sessão e o contador do Inbox são pub/sub: `subscribeSession`/`subscribeInboxCount` devolvem a função de limpeza, e o `useEffect` usa esse `return` — ao desmontar, o ouvinte é removido. Se eles não limpassem, ouvintes mortos continuariam recebendo avisos (e chamando setState em componente morto). É o mesmo padrão em `inboxCount.ts` e `session.ts`. (`App.tsx`, `useEffect(() => subscribeSession(setUserId), [])`)

---

## Bloco 7 — Pegadinhas que parecem fáceis

**33. "Isso é HTML, né?"**
Não — é JSX, vira JavaScript. Por isso `className` não, é `style`; e `for` não, é `htmlFor`/… em RN é mesmo `style` como objeto.

**34. "Por que não usa `var`?"**
`const` por padrão, `let` quando precisa reatribuir. `var` tem escopo de função e vaza — não uso.

**35. "E se a internet cair?"**
Nada muda: não há internet. Banco local, tudo funciona.

**36. "Duas pessoas podem usar no mesmo aparelho?"**
Sim — o banco isola por `user_id` e a sessão é um por vez (`meta.active_user_id`). Trocar de usuário troca a sessão.

**37. "Sua senha está segura se roubarem o celular?"**
Ninguém salva senha em texto — hash SHA-256 com salt aleatório por usuário. Sem o salt, não dá para comparar com tabela pronta. (Honestidade: em produção eu adicionaria um KDF mais forte como bcrypt/argon2 — para o escopo do projeto, SHA-256 com salt está adequado.)

**38. "Onde está o `App.js` do enunciado?"**
Não existe — é TypeScript: `App.tsx`. Tudo tipado.

**39. "console.log?"**
Limpei antes da avaliação — só ficam `console.error` para falhas reais. (Rode `grep -rn "console.log" src/` na frente dele se pedir — voltam 0.)

**40. "Por que seu projeto é bom para um app de rotina?"**
O público é quem tem dificuldade de fechar o dia: a regra de 3 prioridades é o produto inteiro, não um detalhe — e o app nunca deixa a pessoa num beco: ao chegar ao limite, ela troca uma aberta ou adia para amanhã.

---

## Bloco 8 — Se ele pedir para você FAZER algo ao vivo

Cenários prováveis e como reagir sem entrar em pânico:

| Pedido | O que fazer | Cinta de segurança |
|---|---|---|
| "Muda essa cor" | Abrir `theme.ts`, trocar o token, salvar, recarregar | "Uso token de tema — uma mudança, todo o app" |
| "Adiciona um botão aqui" | Componente novo em `src/components/` com props tipadas | "Botão reutilizável, como o resto" |
| "Por que essa tela não anda?" | Checar `useEffect` — dependência faltando | "Vou olhar o array de dependências" — resposta mais comum |
| "Roda o app" | `npm start` (Android/web); se web: fechar outras abas | A tela de erro do próprio app explica o OPFS |
| "O que você faria diferente?" | "Migraria a navegação para Expo Router e separaria `styles.ts` por tela — o edital pede e é para onde o ecossistema vai" | Admitir gap + mostrar que sabe o caminho = nota alta em postura |
| "Por que sem testes automatizados?" | "Validei com roteiro de cenários manuais (`docs/TESTES-MANUAIS.md`, 24 cenários); testes de unidade são o próximo passo" | Indique o documento — mostra processo |

---

## Ensaio oral de 10 minutos (grave e ouça depois)

1. **Minuto 0–1:** fale o pitch completo em voz alta, sem olhar.
2. **Minuto 1–3:** abra o editor e "conduza o tour" como se ele estivesse cego: `App.tsx` → `app/auth.tsx` → `hooks/useHoje.ts`.
3. **Minuto 3–8:** responda, sem consultar, as perguntas 1, 4, 5, 13, 18, 23, 27, 33, 37, 40.
4. **Minuto 8–10:** diga em voz alta sua maior fraqueza (Expo Router) e o plano — honestidade com plano vale mais que perfeição fingida.

**Sinais de que você está pronto:** não precisou dizer "não sei" mais de uma vez; cada resposta apontou um arquivo; você sorriu pelo menos uma vez.

---

## Frases que economizam sua vida na banca

- "Está em `<arquivo>` — quer ver?" *(sempre devolva a bola com o código na mão)*
- "Essa foi a parte mais difícil." *(história H1–H6 — use sem medo)*
- "Ainda não sei isso — mas sei onde aprender: é sobre `<assunto>`."
- "Decisão consciente, não descuido: eu escolhi X porque Y."
