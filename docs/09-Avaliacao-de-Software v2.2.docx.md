1. # **09 – AVALIAÇÃO DE SOFTWARE**

Segundo Pressman (2016), qualidade de software é uma gestão de qualidade efetiva aplicada de modo a criar um produto útil que forneça valor mensurável para aqueles que o produzem e para aqueles que o utilizam. A definição possui três dimensões: uma gestão de qualidade efetiva, que estabelece a infraestrutura de controle e revisão para evitar a ocorrência de defeitos; um produto útil, que atende às exigências explicitamente definidas pelos envolvidos e aos requisitos implícitos esperados de todo software de alta qualidade, como facilidade de uso; e a geração de valor tanto para quem produz quanto para quem utiliza o produto, reduzindo manutenção, correções e suporte e, ao mesmo tempo, apoiando processos de negócio da comunidade usuária.

No Minha Rotina, qualidade manifesta-se na operação integralmente local, na captura e priorização imediatas, na interface em português e na previsibilidade dos limites de três prioridades e do checklist de saída.

Este item apresenta a avaliação de software do Minha Rotina por meio de uma história de usuário e do caso de teste correspondente. A história selecionada representa a captura de tarefas, função que sustenta a premissa de externalização de compromissos do aplicativo. O protótipo em texto valida a forma de acesso e o caso de teste permite a verificação objetiva dos critérios de aceite.

**História de Usuário – HU Registro de tarefas no Inbox**

**Descrição:** Registrar uma tarefa sem obrigação de prazo ou categoria.

**Como** usuário do aplicativo Minha Rotina,

**Quero** registrar uma tarefa em um campo único,

**Para** externalizar o compromisso no momento em que ele surge,

**E** não ser obrigado a informar prazo e categoria na captura.

**Critérios de aceite**

* O sistema apresenta um campo de texto na aba Hoje para registro da tarefa.

* Ao salvar, a tarefa aparece imediatamente no topo do Inbox, sem recarregar a tela.

* A captura opera de forma offline, com persistência local.

* Texto extenso é truncado com reticências sem sobrepor os controles da linha.

* O usuário pode registrar a tarefa sem informar prazo ou categoria.

**Perfil:** Usuário com rotina variável que acumula compromissos em múltiplos suportes e necessita de ponto único de captura.

**Forma de acesso:** Abrir o aplicativo Minha Rotina e acessar a aba **Hoje**, onde se localiza o campo de captura e a lista do Inbox.

**Protótipo**

┌──────────────────────────────┐  
│ HOJE                         │  
│ PRIORIDADES DE HOJE   1/3    │  
│ \[ \] Sair 7h40                │  
├──────────────────────────────┤  
│ CAPTURAR                     │  
│ \[ pagar luz            \]\[Salvar\]│  
├──────────────────────────────┤  
│ INBOX (2)                    │  
│ ( ) pagar luz        \[...\]   │  
│ ( ) levar marmita            │  
├──────────────────────────────┤  
│ \[Hoje\] \[Saída\] \[Timer\] \[Revisão\]│  
└──────────────────────────────┘

*Figura 1 – Campo de captura central e Inbox, na aba Hoje. Fonte: telas-minha-rotina.md.*

Após a definição dos critérios de aceite e a apresentação do protótipo, é necessário verificar se a história de usuário produz o comportamento esperado na execução do sistema. A transição para o caso de teste converte a intenção funcional da HU em uma verificação objetiva, com pré-condição, passos e resultado esperado. Dessa forma, o leitor pode acompanhar como a captura de tarefas descrita anteriormente é avaliada no contexto operacional do Minha Rotina.

**Caso de Teste – CT-01**

**Funcionalidade:** Registro de tarefas no Inbox

**Pré-condição:** Aplicativo aberto, usuário autenticado, aba Hoje acessível, sessão ativa.

**Passos:**

* Acessar o aplicativo Minha Rotina.

* Acessar a aba Hoje.

* Preencher o campo de captura com a tarefa "Revisar relatório".

* Clicar em Salvar.

* Verificar a lista do Inbox.

**Resultado esperado:**

* A tarefa é exibida no topo do Inbox em faixa de linha única.

* Nenhum erro de console e nenhum travamento.

* Lista permanece responsiva.

Origem: Cen. 4 e CA-PI01 em docs/TESTES-MANUAIS.md.

**Referências**

PRESSMAN, R. S. *Engenharia de software: uma abordagem profissional*. 8\. ed. Porto Alegre: AMGH, 2016\. cap. 19, p. 413-415.