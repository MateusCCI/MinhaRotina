# Testes manuais — Minha Rotina (base do M3)

**Atualizado em 10/11/2026**: 5 abas (Hoje = Inbox + prioridades fundidos, Saída,
Timer, Revisão, **Perfil**), **duração do bloco configurável**, **aviso de fim
de bloco com o app em segundo plano** e **recuperação de senha 100% local**
(pergunta de segurança + código) com aba Perfil. Os cenários 16–21 cobrem os
defeitos corrigidos em 01/10 e 12 os de 29/09/28/09. Os cenários 25–29
(10/11) cobrem o assistente de recuperação, o "esqueci a senha", o Perfil
(nome, e-mail, foto, senha) e a exclusão de conta. Nota para o 01/10: "Trocar"
na Revisão **virou** "Sair" na aba Perfil — os cenários 3 e 15 referem-se a ele.

## Como executar

```bash
./iniciar.sh                    # navegador (uma aba só)
./iniciar.sh fone               # Expo Go (hotspot invertido ou --tunnel)
./iniciar.sh android            # emulador ou aparelho conectado
./iniciar.sh --limpar           # limpa o cache (tela branca no navegador)
./iniciar.sh --fundo            # segundo plano, log em /tmp/minharotina-dev.log
```

Equivale a `npx expo start --web --clear` e `npx expo start`. O script avisa
quando a porta 8081 já está ocupada, que é quase sempre uma instância antiga
deste mesmo servidor.

- **Web:** o SQLite fica em OPFS e **só uma aba por vez** usa o banco. Feche
  as outras abas deste endereço. Se a tela ficar branca depois de uma
  atualização, recarregue forçado **duas vezes** (`Ctrl+Shift+R`).
- Web e celular têm bancos separados. Para começar do zero: *Clear site data*
  no navegador, ou reinstalar o app.
- Abra o console (F12) e deixe visível. Critério de aceite: **sem erro vermelho
  no console** e sem crash.

## Cenário por cenário

### 1 — Cadastro
**Passos:** criar conta com nome, e-mail válido, senha (mín. 4) e repetir igual.
**Esperado:** abre o assistente **"Antes de começar"** — crie a pergunta de
segurança (resposta repetida igual; **maiúsculas e minúsculas não importam**,
e espaços sobrando nas pontas ou repetidos no meio da frase são ignorados) e anote o
código de recuperação mostrado uma vez só. Toque *Já anotei — entrar no app*.
Só então entra na aba **Hoje**, já com a faixa verde, saudação
conforme o horário, data em português, as três zonas visíveis (Prioridades,
campo de captura, Inbox) e a tab bar com 5 abas. Se já houver ideias ou
prioridades, os três cartões de número aparecem na faixa.

### 2 — Cadastro inválido
**Passos:** cadastrar com senhas diferentes; depois com e-mail sem `@`.
**Esperado:** erro **inline** ("não coincidem" / "incompleto"), nada é criado,
você continua na tela de login.

### 3 — Login
**Passos:** Perfil → *Sair*; entrar com e-mail + senha certa; depois com
senha errada; depois com e-mail que não existe.
**Esperado:** a conta certa entra; as outras duas mostram "Senha incorreta" e
"Não achei esse e-mail". Nenhum dos três pode ser silencioso (ver cenário 12).

### 4 — Captura
**Passos:** despejar 2 ideias — uma com prazo *Hoje* + categoria *Trabalho*,
outra sem nada.
**Esperado:** a ideia com prazo entra **no bloco de datadas**: o Inbox é
sequência crescente por data (atrasada primeiro, futuras na ordem dos dias), e
as ideias sem prazo ficam **abaixo**, na ordem em que chegaram — tudo em
faixas de uma linha só.
A primeira mostra o pill da categoria com o ícone dela (maleta, no azul) e, do
prazo, **só o círculo com o glifo** (relógio, no âmbar) — a palavra fica no
rótulo de acessibilidade, não na linha. A segunda fica só com o texto e o
lápis. **Ideia com nome comprido** deve truncar com reticências, nunca com o
pill em cima do texto.

### 5 — Promover (regressão do bug de 28/09)
**Passos:** na ideia, tocar no **lápis** → *Virar prioridade de hoje*.
**Esperado:** o item **some do Inbox e aparece na zona "Prioridades de
hoje"**, no topo da tela, com o texto e os mesmos pills. **Falha aqui é
bloqueante: é o bug de perda de dado.** O contador de prioridades sobe para
1/1 e o badge da aba mostra quantas ideias ainda esperam.

### 6 — Limite de 3 prioridades, com saída
**Passos:** promover 3 itens; tentar promover um 4º pelo lápis.
**Esperado:** o 4º **não entra**, e abre a folha "O dia já tem 3 prioridades" —
que explica que mais de 3 coisas abertas costumam virar sobrecarga e oferece
**duas** saídas: *Trocar por uma que já está aqui* (lista as 3; a escolhida sai
e a nova entra) ou *Deixar para amanhã* (o item fica no Inbox e volta amanhã).
**Nunca pode haver beco sem saída** — a pessoa sempre tem caminho adiante. Em
nenhum caminho o item do Inbox desaparece.

### 7 — Concluir
**Passos:** marcar o checkbox de uma prioridade.
**Esperado:** risca o texto, o contador vira 1/1, o cartão de concluído mostra
a % e a barra muda de cor (vermelho → âmbar → verde, em 34% e 67%).

### 8 — Editar e excluir
**Passos:** no lápis de uma ideia → *Editar*, mudar texto/prazo/categoria,
salvar. Depois no lápis → *Excluir*.
**Esperado:** a edição persiste e o pill acompanha; a exclusão some o item e,
se o Inbox esvaziar, aparece o empty state em bloco colorido. Os chips de
categoria no sheet de edição já aparecem coloridos.

### 9 — Acessibilidade dos prazos
**Passos:** criar itens com prazo *ontem* (ou esperar), *hoje* e *amanhã*.
**Esperado:** os três pills têm **ícones diferentes** — `alert-circle`
(atrasado, vermelho), `time` (hoje, âmbar) e `calendar-outline` (futuro,
cinza). A informação não pode depender só da cor: quem não distingue
vermelho de verde precisa ler o ícone. Checagem rápida: force a tela e veja se
os três continuam legíveis.

### 10 — Saída: checklist e o único lápis
**Passos:** *Adicionar* → criar item. Depois *Editar tudo* → renomear dois
itens (um apertando "pronto" no teclado, outro só clicando fora do campo) →
excluir um (confirmação) → *Pronto*. Marcar todos e *Confirmar saída*.
**Esperado:**
- na lista **não há lápis nem lixeira por linha** — a linha é só checkbox e
  texto. Existe **um** botão *Editar tudo*;
- renomear no campo grava (ao sair do campo ou no "pronto") e a lista de
  baixo **não sobrescreve** o que está sendo digitado enquanto a folha está
  aberta;
- a confirmação de exclusão **aparece** e o item sai da lista;
- *Pronto* fecha; o botão de confirmar saída só libera com tudo marcado,
  registra a hora, e a revisão conta mais uma saída no dia.

### 11 — Timer: relógio, persistência e fim de bloco
**Passos:** zerar, anotar o relógio, esperar **30 segundos**, ler de novo.
Depois: iniciar, trocar de aba, voltar, pausar, retomar, zerar.
**Esperado:**
- o relógio anda **no ritmo certo** — em 30 s de espera ele perde 30 s, não
  30 min (bug corrigido em 29/09: o timer era quadrático e acelerava);
- *Continuar* **retoma** de onde parou, não volta a 25:00;
- trocar de aba não zera; a pausa congela; *Zerar* limpa;
- **"Zerar" não abre a folha de fim de bloco** — zerar não é terminar;
- a barra do ciclo mostra a % com o rótulo "Progresso do ciclo".

**Como medir sem calendário:** anote o relógio (ex.: 00:24:30), espere 30 s,
leia de novo. Tem que estar perto de 00:24:00. Se perder minutos em segundos,
o relógio voltou a ser quadrático.

### 12 — Aviso de fim de bloco (RF07)
**Passos:** escolher **5 minutos** na engrenagem da aba Timer (ver cenário 22)
e deixar o ciclo terminar.
**Esperado:** abre uma folha com "Bloco de 5 minutos concluído" — o texto
acompanha a duração escolhida —, o progresso do dia no formato `x/3
concluídas — NN%` e as prioridades em aberto para escolher. Se as 3 estiverem
concluídas, a folha pede pausa em vez de oferecer trabalho. O aviso **não**
oferece adicionar uma 4ª prioridade, e **não aparece durante o ciclo** — só
no fim. O aviso de sistema correspondente está no cenário 23.

### 13 — Avisos no navegador (bug de 29/09)
**Passos:** no **navegador**, provocar qualquer aviso: promover com foco cheio,
excluir um item da Saída, ou entrar com senha errada.
**Esperado:** o aviso **aparece**. O `Alert` do react-native-web é no-op
silencioso — se nada aparecer, o shim `src/lib/notify.ts` não está sendo usado.
**Este cenário só vale no web; no celular o diálogo é nativo.**

### 14 — Lembrete de saída
**Passos:** aba Saída → *Programar lembrete*. Mexer nos botões de 15 min.
**Esperado:** o card mostra o horário escolhido e, abaixo, **a hora em que o
celular avisa** (15 min antes). Agendar de novo substitui o agendamento
anterior, e *Desligar lembrete* cancela. No navegador o aviso aparece no app
aberto; **no Android ele chega com o app fechado** — essa parte só dá para
confirmar no aparelho, e é a validação que falta para o CA-PI07.
**Limitação conhecida:** a contagem de pendências vai congelada no momento do
agendamento (notificação local não lê o banco depois). O texto do rodapé da
tela Saída avisa isso.

### 15 — Revisão
**Passos:** ver % do dia e o resumo da semana, salvar um ajuste.
**Esperado:** o ajuste aparece em "Ajustes anteriores"; os números da faixa
batem com a tela do dia. ("Trocar de perfil" saiu da Revisão em 10/11:
virou *Sair* na aba **Perfil** — ver cenário 29.)

### 16 — Alarme de saída não se acumula (bug de 01/10)
**Passos:** aba Saída → *Programar lembrete* → escolher 15 min. **Repita três
vezes**, mudando o horário. Depois vá na área de notificações do sistema.
**Esperado:** existe **um só** lembrete de saída, no horário escolhido por
último. Antes, cada reagendamento adicionava um alarme porque a notificação
recebia um identificador sorteado pela biblioteca e o cancelamento procurava
outro — "Desligar lembrete" não desligava nada. Depois de *Desligar lembrete*,
**zero** lembretes na área de notificações.

### 17 — Itens da noite não somem do Hoje (bug de 01/10)
**Passos:** entre **21h e meia-noite**, capturar um item pelo campo do Hoje.
Espere alguns minutos e volte para a aba Hoje. Compare com o Inbox.
**Esperado:** o item continua na lista de prioridades **e** não aparece
duplicado no Inbox. Antes, o "hoje" era o dia UTC: num fuso UTC-3 um item
criado às 20h locais (23h UTC) deixava de aparecer no Hoje a partir das 21h,
e o reset diário o devolvia ao Inbox como se fosse de ontem.

### 18 — Toques rápidos na caixa de seleção (bug de 01/10)
**Passos:** toque duas vezes, **muito rápido**, no quadrado de um item do
Hoje. Toque de novo para desfazer.
**Esperado:** o quadrado e a lista **sempre concordam** com o que está salvo, e
cada toque visível produz uma mudança. Antes, dois toques alternavam o mesmo
valor duas vezes e o segundo era engolido, e a tela mantinha um estado
paralelo ao banco.

### 19 — Remover item do Hoje (bug de 01/10)
**Passos:** em um item do Hoje, abrir as ações e escolher remover.
**Esperado:** o item some **e** aparece um aviso se a remoção falhar. Antes, a
função era passada diretamente ao item e a falha virava rejeição sem
tratamento: o item sumia da tela sem nenhum aviso.

### 20 — Revisão não inventa número (bug de 01/10)
**Passos:** aba Revisão. Depois: forçar falha de leitura (com o app aberto,
fechar o servidor de desenvolvimento e recarregar a tela).
**Esperado:** **não** aparece `0/7 dias zerados` nem `0 saídas` antes da
leitura terminar nem quando ela falha — no lugar da faixa surge o painel
"Não consegui ler seu dia" com **Tentar de novo**. Antes, o `catch` zerava os
números e a tela afirmava que nenhum dia tinha sido zerado. Ao voltar para a
aba (ou puxar para baixo), os números recarregam: as abas do React Navigation
ficam montadas e a tela exibia os números de quando o app foi aberto.

### 21 — Timer: ciclo de 3 segundos e "Continuar" em 00:00 (bug de 01/10)
**Passos:** iniciar o bloco; **pausar**; **retomar**; repetir. Deixe o ciclo
terminar e, com o relógio em `00:00`, toque em *Continuar*.
**Esperado:** o relógio avança em **tempo real** e o ciclo não reinicia sozinho.
Antes, dois toques em Iniciar criavam dois laços de animação competindo e o
bloco fechava em segundos; e *Continuar* em `00:00` rodava um ciclo de duração
zero que reabria sozinho a folha de conclusão.

### 22 — Duração do bloco configurável
**Passos:** aba Timer → engrenagem ao lado do texto de ajuda → escolher **5**,
**15**, **45** e **25**.
**Esperado:** o relógio mostra a duração escolhida, a barra de progresso
acompanha, a faixa passa a exibir "termina às HH:MM" e o título da folha de
conclusão acompanha ("Bloco de 5 minutos concluído"). **Reabra o app:** a
duração continua a mesma. Ao trocar a duração com um ciclo em andamento, o
bloco **zera** de propósito — o que é preferível a exibir progresso medido
numa régua que mudou.

### 23 — Aviso de fim de bloco com o app fechado
**Passos:** **no aparelho**, configure um bloco de **5** minutos, toque em
*Começar* e **feche o app** (não minimizes: feche). Espere o bloco terminar.
**Esperado:** chega **uma** notificação do sistema ("Bloco de 5 min concluído").
Com o app aberto, **não** chega notificação — quem informa é a folha de
conclusão dentro do app, que mostra o quanto do dia saiu e oferece a próxima
prioridade. Teste também **pausar**: o aviso agendado é cancelado e nada
dispara no fim. **Esta parte só dá para confirmar no aparelho**; no navegador
não há notificação de sistema e o aviso vale só dentro do app.

### 24 — Dia específico e sequência por data (16/10)
**Passos:** na captura, tocar *Escolher data…* — abre a fileira de dias — e
marcar um dia daqui a uma semana; guardar. Capturar outra ideia com um dia
mais próximo (ex.: daqui a 3 dias). Pelo lápis → *Editar*, mudar só o texto e
salvar. Depois tocar em *Sem prazo* e conferir a fileira. Por fim, abrir a
fileira de novo e usar as setas ‹ › para avançar até um dia de uns **3 meses
à frente** e marcar.
**Esperado:**
- a ideia com o dia mais próximo fica **antes** na lista: o Inbox é
  sequência crescente por data, atrasadas primeiro;
- salvar a edição **não apaga a data** — a edição antiga convertia data fora
  dos 4 presets em "sem prazo" ao salvar (regressão);
- *Sem prazo* fecha a fileira de dias; tocar no dia já escolhido desmarca,
  como os chips de categoria;
- o chip *Escolher data…* mostra a data escolhida (ex.: 25/10) enquanto
  houver uma, e as prioridades promovidas herdam a data na mesma ordem;
- as setas avançam a fileira em **janelas de 30 dias** — o rótulo entre elas
  mostra o intervalo (ex.: "16/10 – 14/11") — e param em **um ano à frente**:
  ‹ desabilita na primeira janela e › na última.

### 25 — Assistente de recuperação no cadastro (10/11)
**Passos:** criar conta (nome, e-mail, senha mín. 4, repetir igual).
**Esperado:** as abas **não** abrem direto — abre o assistente **"Antes de
começar"**. Passo 1: escolha a pergunta, digite a resposta **duas vezes**
(iguais; maiúsculas e minúsculas não importam; espaços sobrando são ignorados)
→ *Criar pergunta*. Passo 2: aparece um código `XXXX-XXXX-XXXX` uma vez só —
anote/tire print → *Já anotei — entrar no app*. Só então Hoje abre. Fechar e
reabrir o app não pede de novo. **No Android:** o mesmo assistente aparece no
primeiro login de conta criada antes de 10/11 (e sem pergunta/código).

### 26 — Esqueci minha senha (as duas rotas) (10/11)
**Passos:** Perfil → *Sair*; na tela de login, *Esqueci minha senha*; digitar
o e-mail com **maiúsculas de propósito**; escolher *Responder minha pergunta*
e responder com caixa diferente de quando cadastrou (ex.: "STROGONOFF" vs
"strogonoff") → criar senha nova → entrar com ela. **Esperado:** e-mail com
caixa trocada e resposta com caixa trocada **passam os dois** (a comparação
normaliza). Repita o fluxo escolhendo *Usar meu código*, digitando o código
**sem traços, minúsculo e com espaços** ("6744 x3dw g925" se o seu for
6744-X3DW-G925): também passa. Digitar um código errado mostra erro inline
("Código não confere…"). Conta que nunca configurou recuperação cai na tela
honesta: "Essa conta não tem recuperação configurada" — **sem** liberar reset.

### 27 — Perfil: nome, e-mail e foto (10/11)
**Passos:** Perfil → editar *Nome* → *Salvar conta*; editar *E-mail* (tente um
já em uso) → salvar; *Galeria* → escolher imagem quadrada; *Câmera* no
aparelho; *Remover*. **Esperado:** aparece "Salvo." inline; o avatar do canto
superior direito, em **todas as abas**, e o grande da aba Perfil **mudam na
hora** — sem foto, mostram as iniciais em círculo sobre o tom da família. O
e-mail novo vale no login; o já em uso dá "Esse e-mail já tem conta." (ver a
unicidade rechecada no update). **No Android:** testar *Câmera* (permissão) e
*Galeria* com arquivo real — no navegador o seletor é o de arquivo.

### 28 — Alterar senha e pergunta no Perfil (10/11)
**Passos:** Perfil → *Alterar senha* → errar a senha atual de propósito;
depois acertar → salvar; *Sair* e entrar com a senha nova. Perfil →
*Pergunta de segurança* → salvar pergunta nova. **Esperado:** senha atual
errada mostra "A senha atual não confere." — nada salva. Salvando, a senha
nova entra e a antiga não entra mais. A pergunta salva é a que vale no
"Esqueci minha senha" (cenário 26).

### 29 — Sair, sem apagar, x Excluir e zerar (10/11)
**Passos:** marque os 5 itens da Saída e um item no Inbox. *Sair* → entrar de
novo: tudo continua onde estava. Perfil → digitar `EXCLUIR` → *Excluir e
apagar tudo* → tela de login. Cadastrar de novo com o **mesmo e-mail**.
**Esperado:** após *Sair*, dados e checklist intactos (Sair só encerra a
sessão). A exclusão mostra o aviso em vermelho, exige digitar EXCLUIR, zera
**todas** as tabelas e volta para o login; com o mesmo e-mail a conta nova é
criada sem reclamar, e a Saída volta com os 5 itens padrão (chave, ponto,
marmita, fone, portão) — prova de que o banco zerou e foi ressemeado.

## Critério de aceite

## O que estes testes não pegam

Nenhum cenário automático diz se a interface ficou **bonita** ou se o contraste
passa em tela de verdade. A checagem de faixa colorida, altura da faixa em tela
pequena e legibilidade dos números é **humana** — rode o app no aparelho e
olhe. É onde o feedback do professor sobre as "4 cores" veio.
