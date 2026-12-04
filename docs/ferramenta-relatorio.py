#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ferramenta-relatorio.py — edicao segura do relatorio .docx do Projeto Integrador Minha Rotina.

Por que este arquivo existe (ONDE-ESTAMOS.md, regra 1 e 2):
  O editor de texto reescreve a estrutura interna do .docx e ja perdeu paragrafo
  do relatorio uma vez. Por isso as edicoes sao feitas aqui, no XML, com:
    (a) backup do original antes de qualquer coisa;
    (b) substituicoes com contagem EXATA — se achar 0 ou 2 onde espera 1, ABORTA
        e nada e gravado;
    (c) medicao de palavras/paragrafos/tabelas antes e depois;
    (d) normalizacao da entrelinha (NBR 14724:2011, 5.2): corpo em 1,5 e
        simples apenas em lendas, fontes e referencias, com trava que prova
        que apenas atributos de espacamento mudaram;
    (e) prova de vida: abertura em LibreOffice com perfil isolado.

Uso:
    python3 docs/ferramenta-relatorio.py medir      # so mede a origem
    python3 docs/ferramenta-relatorio.py aplicar    # gera a copia corrigida (v7)
    python3 docs/ferramenta-relatorio.py aplicar v7.1  # gera copia com outro sufixo
    python3 docs/ferramenta-relatorio.py validar X # prova de vida do arquivo X

Dependencias: apenas a biblioteca padrao (zipfile, re, shutil, subprocess).
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(PROJETO, "docs")
ORIGEM = os.path.join(DOCS, "MinhaRotina-PI v6.docx")
ALVO = os.path.join(DOCS, "MinhaRotina-PI v7.docx")  # ver cmd_aplicar(sufixo)

DATA = "29 de novembro de 2026"


# --------------------------------------------------------------------------
# 1. UTILIDADES DE TEXTO
# --------------------------------------------------------------------------
def esc(s):
    """Escapa texto para o interior de um <w:t>."""
    E = chr(38)  # sinal de ampersand
    return (s.replace(E, E + "amp;")
             .replace("<", E + "lt;")
             .replace(">", E + "gt;"))


def texto_de(bloco):
    """Texto corrido de um pedaco de XML (paragrafo, celula, ...)."""
    return "".join(re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", bloco, re.S))


# --------------------------------------------------------------------------
# 2. TEMPLATES (copiados do proprio documento para nao inventar estilo)
# --------------------------------------------------------------------------
# NBR 14724:2011, 5.2: corpo do texto em espacamento 1,5 (w:line=360).
# O template anterior usava 240 (simples) e foi justamente o que deixou
# partes do documento com entrelinha diferente do resto.
PPR_CORPO = (
    '<w:pPr><w:pStyle w:val="normal1"/>'
    '<w:spacing w:lineRule="auto" w:line="360" w:before="240" w:after="240"/>'
    '<w:jc w:val="both"/><w:rPr></w:rPr></w:pPr>'
)
# paragrafo vazio: simples, para nao inflar o documento (ver normalizar_espacamento)
PPR_VAZIO = (
    '<w:pPr><w:pStyle w:val="normal1"/>'
    '<w:spacing w:lineRule="auto" w:line="240" w:before="240" w:after="240"/>'
    '<w:jc w:val="both"/><w:rPr></w:rPr></w:pPr>'
)
RPR_CORPO = '<w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'


def p(texto):
    """Paragrafo de corpo (estilo normal1)."""
    return (f"<w:p>{PPR_CORPO}<w:r>{RPR_CORPO}"
            f'<w:t xml:space="preserve">{esc(texto)}</w:t></w:r></w:p>')


def p_vazio():
    return f"<w:p>{PPR_VAZIO}</w:p>"


def h1(texto, numerado=True):
    num = '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>' if numerado else ""
    return (
        "<w:p><w:pPr><w:pStyle w:val=\"Heading1\"/>" + num +
        '<w:spacing w:lineRule="auto" w:line="360" w:before="0" w:after="120"/>'
        '<w:ind w:hanging="360" w:start="1440"/><w:jc w:val="both"/>'
        '<w:rPr><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>'
        '<w:r><w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
        f'<w:t>{esc(texto)}</w:t></w:r></w:p>'
    )


def h2(texto):
    return (
        '<w:p><w:pPr><w:pStyle w:val="Heading2"/>'
        '<w:keepNext w:val="false"/><w:keepLines w:val="false"/>'
        '<w:spacing w:lineRule="auto" w:line="360" w:before="360" w:after="80"/>'
        '<w:ind w:firstLine="720"/><w:jc w:val="both"/>'
        '<w:rPr><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>'
        '<w:r><w:rPr><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
        f'<w:t>{esc(texto)}</w:t></w:r></w:p>'
    )


def legenda_tabela(texto):
    # NBR 14724:2011, 5.2: legenda de ilustracao e de tabela em espaco simples
    return (
        '<w:p><w:pPr><w:pStyle w:val="normal1"/><w:keepNext w:val="true"/>'
        '<w:spacing w:lineRule="auto" w:line="240" w:before="0" w:after="240"/>'
        '<w:jc w:val="center"/><w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>'
        f'<w:r><w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
        f'<w:t>{esc(texto)}</w:t></w:r></w:p>'
    )


def fonte():
    return (
        '<w:p><w:pPr><w:pStyle w:val="normal1"/>'
        '<w:spacing w:lineRule="auto" w:line="240" w:before="240" w:after="120"/>'
        '<w:ind w:firstLine="720"/><w:jc w:val="center"/>'
        '<w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>'
        '<w:r><w:rPr><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>Fonte:</w:t></w:r>'
        '<w:r><w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
        '<w:t xml:space="preserve"> Autores (2026). </w:t></w:r></w:p>'
    )


_BORDAS = (
    '<w:tcBorders><w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
    '<w:start w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
    '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
    '<w:end w:val="single" w:sz="8" w:space="0" w:color="000000"/></w:tcBorders>'
)


def celula(texto, w, negrito=False, centro=False, destaque=False):
    """Celula de tabela. destaque=True pinta de amarelo (celula a preencher)."""
    shd = '<w:shd w:val="clear" w:color="auto" w:fill="FFF2CC"/>' if destaque else ""
    jc = '<w:jc w:val="center"/>' if centro else ""
    neg = "<w:b/><w:bCs/>" if negrito else ""
    return (
        f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{_BORDAS}{shd}</w:tcPr>'
        f'<w:p><w:pPr><w:pStyle w:val="normal1"/>{jc}<w:rPr></w:rPr></w:pPr>'
        f'<w:r><w:rPr>{neg}<w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>'
        f'<w:t xml:space="preserve">{esc(texto)}</w:t></w:r></w:p></w:tc>'
    )


def linha(cels, cabecalho=False):
    if cabecalho:
        trpr = ('<w:trPr><w:tblHeader w:val="true"/>'
                '<w:trHeight w:val="360" w:hRule="atLeast"/><w:cantSplit/></w:trPr>')
    else:
        trpr = ('<w:trPr><w:trHeight w:val="340" w:hRule="atLeast"/>'
                '<w:cantSplit/></w:trPr>')
    return "<w:tr>" + trpr + "".join(cels) + "</w:tr>"


def tabela(larguras, linhas):
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in larguras)
    assert sum(larguras) == 9060, f"larguras somam {sum(larguras)}, esperado 9060"
    return (
        '<w:tbl><w:tblPr><w:tblStyle w:val="Table1"/><w:tblW w:w="9060" w:type="dxa"/>'
        '<w:jc w:val="start"/><w:tblInd w:w="0" w:type="dxa"/>'
        '<w:tblLayout w:type="fixed"/><w:tblCellMar>'
        '<w:top w:w="60" w:type="dxa"/><w:start w:w="80" w:type="dxa"/>'
        '<w:bottom w:w="60" w:type="dxa"/><w:end w:w="80" w:type="dxa"/></w:tblCellMar>'
        '<w:tblLook w:val="0600"/></w:tblPr>'
        f"<w:tblGrid>{grid}</w:tblGrid>" + "".join(linhas) + "</w:tbl>"
    )


# --------------------------------------------------------------------------
# 3. MEDICAO E MANIPULACAO SEGURA
# --------------------------------------------------------------------------
def medir(xml):
    paras = re.findall(r"<w:p\b[^>]*>.*?</w:p>", xml, re.S)
    corpo = " ".join(texto_de(x) for x in paras)
    return {
        "palavras": len(corpo.split()),
        "paragrafos": len(paras),
        "tabelas": xml.count("<w:tbl>"),
        "linhas_tabela": xml.count("<w:tr>"),
        "figuras": xml.count("<w:drawing>"),
        "titulo_vazio": sum(
            1 for x in paras
            if ("Heading1" in x or "Heading2" in x) and not texto_de(x).strip()
        ),
    }


class Erro(Exception):
    pass


def sub(xml, old, new, n=1):
    """Substitui com contagem exata. Aborta se nao bater."""
    o, n_ = esc(old), esc(new)
    achou = xml.count(o)
    if achou != n:
        raise Erro(f"ESPERAVA {n} OCORRENCIA(S), ACHEI {achou}: {old[:90]!r}")
    return xml.replace(o, n_)


def sub_ocorrencias(xml, old, new, minimo=1):
    """Substitui todas, mas exige ao menos `minimo` ocorrencias."""
    o = esc(old)
    achou = xml.count(o)
    if achou < minimo:
        raise Erro(f"ACHEI {achou}, ESPERAVA AO MENOS {minimo}: {old[:90]!r}")
    return xml.replace(o, esc(new))


def cortar(xml, bloco, n=1):
    """Remove um bloco exato (usado para titulos vazios)."""
    achou = xml.count(bloco)
    if achou != n:
        raise Erro(f"cortar: achei {achou}, esperava {n}: {bloco[:90]!r}")
    return xml.replace(bloco, "", n)


def inserir_antes(xml, ancora, bloco):
    if xml.count(ancora) != 1:
        raise Erro(f"ancora nao unica ({xml.count(ancora)}x): {ancora[:90]!r}")
    return xml.replace(ancora, bloco + ancora, 1)


def inserir_depois(xml, ancora, bloco):
    if xml.count(ancora) != 1:
        raise Erro(f"ancora nao unica ({xml.count(ancora)}x): {ancora[:90]!r}")
    return xml.replace(ancora, ancora + bloco, 1)


def paragrafo_por_texto(xml, trecho):
    """Devolve o paragrafo completo que contem o trecho (precisa ser unico)."""
    acha = [q for q in re.findall(r"<w:p\b[^>]*>.*?</w:p>", xml, re.S) if trecho in texto_de(q)]
    if len(acha) != 1:
        raise Erro(f"paragrafo '{trecho[:60]}' aparece {len(acha)} vezes")
    return acha[0]


def renumerar_h2(xml, mapa):
    """Renomeia o prefixo numérico dos títulos H2. `mapa` = {'6.8':'7.8', ...}."""
    def faz(m):
        bloco = m.group(0)
        if '<w:pStyle w:val="Heading2"/>' not in bloco:
            return bloco
        t = texto_de(bloco)
        for antigo, novo in mapa.items():
            if t.startswith(antigo + " "):
                return bloco.replace(f"<w:t>{antigo} ", f"<w:t>{novo} ", 1)
        return bloco

    total = len(mapa)
    achados = set()

    def conta(m):
        r = faz(m)
        if r != m.group(0):
            achados.add(texto_de(m.group(0)).split(" ")[0])
        return r

    out = re.sub(r"<w:p\b[^>]*>.*?</w:p>", conta, xml, flags=re.S)
    faltando = {a for a in mapa if a not in achados}
    if faltando:
        raise Erro(f"renumerar H2: nao achei {sorted(faltando)}")
    return out


# --------------------------------------------------------------------------
# 3.1 NORMALIZACAO DA ENTRELINHA (NBR 14724:2011, 5.2)
# --------------------------------------------------------------------------
# Regra da norma: todo texto em 1,5 (w:line=360); espaco simples (w:line=240)
# apenas para citacoes de mais de 3 linhas, notas de rodape, referencias,
# legendas de ilustracoes/tabelas e natureza.
#
# O documento acumulou tres desvios:
#   (a) o template de corpo usava 240 (simples) -> secoes novas destacadas;
#   (b) lendas e referencias em 360 (1,5) -> excecoes da norma em 1,5;
#   (c) valores perdidos de importacao do Word (245, 276).
#
# So altera paragrafo que JA tem <w:spacing ... />: sem esse elemento, o
# paragrafo herda o espacamento do estilo e nao deve ser tocado.

TIPOS = ("Heading1", "Heading2")


def normalizar_espacamento(xml):
    """Devolve (xml_normalizado, contadores). Nao muda texto, so w:line."""
    tabelas = [(m.start(), m.end())
               for m in re.finditer(r"<w:tbl>.*?</w:tbl>", xml, re.S)]
    paras = [(m.start(), m.group(0))
             for m in re.finditer(r"<w:p\b[^>]*>.*?</w:p>", xml, re.S)]

    def em_tabela(inicio):
        return any(a < inicio < b for a, b in tabelas)

    # a capa vai do inicio ao titulo 'RESUMO' e nao e normalizada
    pos_resumo = next(i for i, (_, q) in enumerate(paras)
                      if texto_de(q).strip() == "RESUMO")
    i_ref = next(i for i, (_, q) in enumerate(paras)
                 if texto_de(q).strip() == "REFERÊNCIAS")
    i_fim_ref = next(i for i in range(i_ref + 1, len(paras))
                     if "Heading1" in paras[i][1])

    def alvo_de(i, inicio, bloco):
        txt = texto_de(bloco).strip()
        if i < pos_resumo:
            return None                       # capa: intocada
        if not txt:
            return "240"                      # paragrafo vazio: simples
        if any(t in bloco for t in TIPOS):
            return "360"                      # titulos em 1,5 (com H2)
        if em_tabela(inicio):
            return "240"                      # celula: simples
        if txt.startswith(("Tabela ", "Figura ")):
            return "240"                      # legenda: simples (norma)
        if txt.startswith("Fonte"):
            return "240"                      # fonte da ilustracao: simples
        if i_ref < i < i_fim_ref:
            return "240"                      # referencia: simples (norma)
        return "360"                          # corpo do texto: 1,5 (norma)

    contadores = {}
    pedacos = []
    anterior = 0
    for i, (inicio, bloco) in enumerate(paras):
        alvo = alvo_de(i, inicio, bloco)
        novo = bloco
        if alvo is not None and "<w:spacing " in bloco:
            m = re.search(r'(<w:spacing [^/]*?w:line=")(\d+)(")', bloco)
            if m:
                antigo = m.group(2)
                if antigo != alvo:
                    novo = bloco[:m.start(2)] + alvo + bloco[m.end(2):]
                    chave = f"{antigo}->{alvo}"
                    contadores[chave] = contadores.get(chave, 0) + 1
                else:
                    novo = bloco
        pedacos.append(xml[anterior:inicio])
        pedacos.append(novo)
        anterior = inicio + len(bloco)
    pedacos.append(xml[anterior:])
    return "".join(pedacos), contadores


# --------------------------------------------------------------------------
# 4. LEITURA/GRAVACAO DO DOCX
# --------------------------------------------------------------------------
def abrir(caminho):
    z = zipfile.ZipFile(caminho)
    return z.read("word/document.xml").decode("utf-8"), z


def gravar(caminho, xml, zip_origem):
    tmp = caminho + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
        for item in zip_origem.infolist():
            dados = zip_origem.read(item.filename)
            if item.filename == "word/document.xml":
                dados = xml.encode("utf-8")
            out.writestr(item, dados)
    os.replace(tmp, caminho)


def backup(caminho):
    destino = caminho + ".bak-antes-feedback-" + DATA.replace(" de ", "-")
    if not os.path.exists(destino):
        shutil.copy2(caminho, destino)
    return destino


def prova_de_vida(caminho):
    """Abre no LibreOffice com perfil isolado e converte em PDF."""
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(
            ["soffice", f"-env:UserInstallation=file://{tmp}/perfil",
             "--headless", "--convert-to", "pdf", "--outdir", tmp, caminho],
            capture_output=True, timeout=900,
        )
        pdf = os.path.join(
            tmp, os.path.splitext(os.path.basename(caminho))[0] + ".pdf"
        )
        if not os.path.exists(pdf):
            return False, "LibreOffice nao gerou PDF: " + (r.stderr or b"").decode()[:300]
        with open(pdf, "rb") as f:
            m = re.search(rb"/Count\s+(\d+)", f.read())
        return True, f"abriu e virou PDF de {m.group(1) if m else '?'} paginas"


# --------------------------------------------------------------------------
# 5. CONTEUDO NOVO
# --------------------------------------------------------------------------
def secao_fundamentacao():
    """Seção 2 — FUNDAMENTAÇÃO TEÓRICA (item 4 do feedback)."""
    b = [h1("FUNDAMENTAÇÃO TEÓRICA")]

    b.append(p(
        "Esta seção apresenta os conceitos que sustentam as decisões de produto do "
        "Minha Rotina. Em cada subseção, o tema é explicado e a funcionalidade dele "
        "derivada é apontada, de modo que a fundamentação possa ser confrontada com o "
        "que foi construído e não apenas citada."
    ))

    b.append(h2("2.1 Organização pessoal e gerenciamento de tarefas"))
    b.append(p(
        "A organização pessoal parte de uma observação simples: compromissos guardados "
        "apenas na cabeça ocupam memória de trabalho e voltam à consciência justamente "
        "quando a atenção já está em outra coisa. Registrá-los em um suporte único "
        "alivia essa carga e devolve atenção à tarefa em curso. O gerenciamento de "
        "tarefas, por sua vez, separa a captura — registrar o que surgiu — da decisão "
        "sobre o que fazer com isso; misturar as duas operações é o que transforma uma "
        "lista longa em fonte de paralisia. McKeown (2014) sintetiza o risco ao defender "
        "que a busca por mais opções costuma custar mais do que o valor que elas "
        "acrescentam."
    ))
    b.append(p(
        "No Minha Rotina esses conceitos viraram três decisões: o Inbox único, que "
        "concentra toda captura em um só lugar; o limite de três prioridades diárias, "
        "que força a escolha em vez de acumular; e a ordem da tela do dia, com as "
        "prioridades no topo, o campo de captura no meio e o Inbox embaixo, de modo que "
        "a ideia não precise trocar de aba para percorrer esse caminho."
    ))

    b.append(h2("2.2 Memória prospectiva e esquecimento de compromissos"))
    b.append(p(
        "Memória prospectiva é a capacidade de lembrar de executar uma intenção no "
        "futuro: levar a marmita, pagar o boleto, sair às 7h40. Diferentemente da "
        "memória retrospectiva, ela só é cobrada quando o prazo chega — e é justamente "
        "aí que falha, com mais frequência quando a rotina é fragmentada e o ambiente "
        "muda. Chen et al. (2015) demonstram que intenções especificadas com "
        "antecedência melhoram a recuperação da intenção, e Gollwitzer e Sheeran (2006), "
        "em meta-análise, mostram que esse efeito se sustenta em diferentes domínios. "
        "Jones et al. (2021) acrescentam o limite prático: auxílios externos de memória "
        "ajudam, mas lembretes em excesso perdem a capacidade de chamar a atenção."
    ))
    b.append(p(
        "Três decisões do aplicativo decorrem disso. O checklist de saída é acionado no "
        "ponto da ação, e não horas antes. O lembrete de saída é um só, agendado 15 "
        "minutos antes da hora escolhida, em vez de uma sequência de avisos. E a Revisão "
        "semanal encerra a semana sem criar tarefa nova, registrando apenas o que já "
        "aconteceu."
    ))

    b.append(h2("2.3 Metodologia GTD"))
    b.append(p(
        "A metodologia Getting Things Done (GTD), de Allen (2015), organiza o ciclo em "
        "cinco etapas: capturar, esclarecer, organizar, refletir e envolver-se. A "
        "premissa central é dispor de um sistema externo único e confiável, no qual tudo "
        "o que ainda não foi feito esteja registrado — assim a mente deixa de servir de "
        "depósito e passa a servir de processador. O mesmo método determina que a "
        "revisão periódica é o que mantém o sistema confiável: sem ela, a lista perde "
        "credibilidade e o usuário volta a confiar apenas na memória."
    ))
    b.append(p(
        "O aplicativo reproduz esse ciclo. O Inbox realiza a captura; a tela do Hoje "
        "realiza a escolha, ao mover manualmente até três ideias para o dia; a Saída "
        "realiza a organização no ponto da ação; e a Revisão semanal realiza a reflexão, "
        "contando os dias com o Inbox zerado e as saídas registradas. A promoção de uma "
        "ideia ao dia é sempre manual: o método trata a priorização como decisão da "
        "pessoa, não do sistema, o que também explica por que não há sugestão automática "
        "de tarefa."
    ))

    b.append(h2("2.4 Técnica Pomodoro"))
    b.append(p(
        "A Técnica Pomodoro, de Cirillo (2018), divide o trabalho em intervalos curtos e "
        "indivisíveis — em regra, 25 minutos — separados por pausas breves. A regra "
        "central é que o intervalo não deve ser interrompido: uma interrupção invalida o "
        "pomodoro e obriga a recomeçar. A técnica organiza ainda o trabalho em cinco "
        "etapas, do planejamento à visualização dos resultados."
    ))
    b.append(p(
        "As decisões do Minha Rotina seguem essa lógica com duas adaptações. A primeira: "
        "a duração é configurável (5, 15, 25 ou 45 minutos), porque o intervalo útil "
        "depende da tarefa e do momento do dia. A segunda: o aviso de fim de bloco é o "
        "único alerta do Timer e ocorre somente quando o relógio termina. A folha de "
        "conclusão abre uma única vez, apresenta o progresso do dia e as prioridades em "
        "aberto, e o Timer preserva o estado quando o usuário troca de aba. Pausar "
        "cancela o aviso agendado, de modo que nenhuma notificação surge durante o "
        "intervalo — exatamente a proteção contra interrupção que a técnica recomenda."
    ))

    b.append(h2("2.5 Usabilidade e acessibilidade"))
    b.append(p(
        "Usabilidade é o atributo de qualidade que trata da facilidade de uso: o usuário "
        "consegue aprender a operar, executa as tarefas com pouco esforço e se sente "
        "satisfeito com a experiência (NIELSEN, 2012). Acessibilidade é o desdobramento "
        "desse princípio para pessoas com restrições visuais, motoras ou cognitivas, e "
        "as Diretrizes de Conteúdo Web do W3C (WCAG 2.1) sintetizam os critérios em "
        "quatro princípios: o conteúdo deve ser percebível, operável, compreendível e "
        "robusto. Um ponto merece atenção em interfaces coloridas: quando a cor é a "
        "única pista, quem não distingue vermelho de verde perde a informação."
    ))
    b.append(p(
        "No Minha Rotina isso virou requisito explícito em RNF01: alvos de toque de 44 "
        "pt, corpo de texto de 17 px e rótulos a partir de 12 px. A barra de progresso "
        "combina cor e percentual, e os prazos combinam cor e ícone — relógio no âmbar, "
        "círculo de alerta no vermelho, calendário no cinza —, de modo que a informação "
        "nunca depende apenas do matiz. A interface inteira está em português e o limite "
        "de três prioridades é explicado no momento da recusa, em vez de simplesmente "
        "bloquear a ação."
    ))

    b.append(h2("2.6 Engenharia de software e qualidade"))
    b.append(p(
        "A Engenharia de Software trata o desenvolvimento como atividade disciplinada: "
        "levantar requisitos, analisar, projetar, implementar, verificar e manter "
        "(PRESSMAN; MAXIM, 2021). Esses autores apontam requisitos mal definidos como "
        "uma das causas mais frequentes de fracasso de projeto, o que justifica que cada "
        "requisito seja específico, negociável, rastreável e testável. Sommerville (2019) "
        "distingue, por sua vez, a verificação — o produto foi construído corretamente? — "
        "da validação — o produto correto foi construído? —, atividades distintas e "
        "complementares."
    ))
    b.append(p(
        "A qualidade, segundo Pressman (2016), tem três dimensões: gestão efetiva para "
        "evitar defeitos, produto útil que atende a exigências explícitas e implícitas, e "
        "geração de valor tanto para quem produz quanto para quem usa. No Minha Rotina "
        "essas referências viraram estrutura: os oito requisitos funcionais, os três não "
        "funcionais e os sete critérios de aceite da Tabela 1 formam a especificação "
        "rastreável; as três sprints de duas semanas organizam a execução; a verificação "
        "estática contínua com TypeScript e ESLint ataca defeitos antes da execução; e o "
        "roteiro de 29 cenários de teste manual é a camada de validação. A distinção "
        "entre verificação e validação é retomada na subseção 8.2, que separa o que foi "
        "verificado em navegador do que ainda depende de aparelho."
    ))

    b.append(p_vazio())
    return "".join(b)


def secao_resultados():
    """Seção 8 — RESULTADOS E ANÁLISE (itens 2 e 6 do feedback)."""
    b = [h1("RESULTADOS E ANÁLISE")]
    b.append(p_vazio())
    b.append(p(
        "Esta seção responde à pergunta que a funcionalidade sozinha não responde: se os "
        "objetivos propostos foram alcançados e que evidência sustenta essa conclusão. A "
        "subseção 8.1 reúne os indicadores mensuráveis do projeto; a subseção 8.2 "
        "registra cenário a cenário a execução do roteiro de teste; e a subseção 8.3 "
        "analisa as limitações encontradas, para que separe o que está comprovado do que "
        "permanece pendente."
    ))

    # --- 8.1 indicadores ---
    b.append(h2("8.1 Indicadores de resultado"))
    b.append(p(
        "A Tabela 3 reúne os indicadores verificáveis do projeto. Os itens de verificação "
        "estática foram obtidos por execução direta dos comandos de checagem na data de "
        "fechamento deste relatório, e não por afirmação dos autores: o compilador "
        "TypeScript e o analisador ESLint retornaram zero erros. A varredura do diretório "
        "de código-fonte não encontrou nenhuma chamada de rede, o que sustenta "
        "objetivamente o RNF03, de arquitetura 100% local. Os demais valores são "
        "contagens estruturais do produto e do roteiro de testes."
    ))

    ind = [
        ("Requisitos funcionais (RF)", "8 — RF01 a RF08", "Tabela 1"),
        ("Requisitos não funcionais (RNF)", "3 — RNF01 a RNF03", "Tabela 1"),
        ("Critérios de aceite (CA-PI)", "7 — CA-PI01 a CA-PI07", "Tabela 1"),
        ("Cenários de teste manual", "29", "docs/TESTES-MANUAIS.md e Tabela 4"),
        ("CA cumpridos em navegador", "6 de 7 — CA-PI07 pendente", "Subseção 8.3"),
        ("Verificação de tipos (TypeScript)", "0 erros — `tsc --noEmit`", "npm run typecheck"),
        ("Análise estática (ESLint)", "0 erros", "npm run lint"),
        ("Chamadas de rede no código-fonte", "0 — varredura em src/", "Sustenta o RNF03"),
        ("Tabelas no banco local", "9", "src/lib/database.ts"),
        ("Abas do aplicativo", "5 — Hoje, Saída, Timer, Revisão, Perfil", "Seção 7"),
        ("Sprints de duas semanas", "3", "Subseção 3 da metodologia"),
        ("Linhas de código-fonte (src/)", "4.306", "Contagem automática"),
    ]
    linhas = [linha([
        celula("Indicador", 3200, negrito=True, centro=True),
        celula("Valor", 2400, negrito=True, centro=True),
        celula("Como foi verificado", 3460, negrito=True, centro=True),
    ], cabecalho=True)]
    for a, bb, c in ind:
        linhas.append(linha([
            celula(a, 3200), celula(bb, 2400), celula(c, 3460),
        ]))

    b.append(legenda_tabela("Tabela 3 – Indicadores mensuráveis do Projeto Integrador"))
    b.append(tabela([3200, 2400, 3460], linhas))
    b.append(fonte())

    # --- 8.2 evidencias ---
    b.append(h2("8.2 Evidência da execução dos testes"))
    b.append(p(
        "O roteiro de teste manual é composto por 29 cenários, cada um com pré-condição, "
        "passos e resultado esperado, registrados em docs/TESTES-MANUAIS.md. A Tabela 4 "
        "relaciona cada cenário à funcionalidade que ele verifica e ao ambiente em que a "
        "execução é possível. A coluna Status permanece em branco e destacada em amarelo "
        "de propósito: deve ser preenchida com o resultado observado na execução, e não "
        "presumido. Registrar aprovação sem ter executado o cenário descaracterizaria a "
        "evidência que se pretende apresentar."
    ))
    b.append(p(
        "Dois cenários não podem ser concluídos no navegador: o 23, que depende do "
        "fechamento do aplicativo para que a notificação de sistema dispare, e as partes "
        "dos cenários 14 e 27 que exigem permissão de câmera e acesso a arquivo no "
        "aparelho. Eles estão sinalizados na coluna Ambiente e permanecem pendentes, na "
        "mesma condição do CA-PI07 descrita na subseção 8.3."
    ))

    cenarios = [
        ("1", "Cadastro e assistente de recuperação", "Segurança", "Navegador"),
        ("2", "Cadastro inválido (senha e e-mail)", "Segurança", "Navegador"),
        ("3", "Login com senha errada e e-mail inexistente", "Segurança", "Navegador"),
        ("4", "Captura no Inbox com prazo e categoria", "RF01, CA-PI01", "Navegador"),
        ("5", "Promover ideia para prioridade do dia", "RF05", "Navegador"),
        ("6", "Limite de 3 prioridades, com as duas saídas", "RF02, CA-PI02", "Navegador"),
        ("7", "Concluir prioridade e barra de progresso", "RF06", "Navegador"),
        ("8", "Editar e excluir itens do Inbox", "CA-PI01", "Navegador"),
        ("9", "Acessibilidade dos prazos (cor e ícone)", "RNF01", "Navegador"),
        ("10", "Checklist de saída e confirmação de horário", "RF03, CA-PI03", "Navegador"),
        ("11", "Relógio do Timer, persistência e troca de aba", "RF04, CA-PI04, RNF02", "Navegador"),
        ("12", "Aviso de fim de bloco com o aplicativo aberto", "RF07", "Navegador"),
        ("13", "Avisos no navegador (shim de Alert)", "RF07", "Navegador"),
        ("14", "Lembrete de saída agendado 15 min antes", "CA-PI06", "Navegador; parte no aparelho pendente"),
        ("15", "Revisão semanal e ajuste escrito", "RF08, CA-PI05", "Navegador"),
        ("16", "Alarme de saída não se acumula", "CA-PI06", "Navegador"),
        ("17", "Itens da noite não somem do Hoje", "RF05", "Navegador"),
        ("18", "Toques rápidos no checkbox", "RF06", "Navegador"),
        ("19", "Remover item do Hoje com aviso de falha", "RF02", "Navegador"),
        ("20", "Revisão não exibe número antes da leitura", "CA-PI05", "Navegador"),
        ("21", "Ciclo do Timer e \"Continuar\" em 00:00", "CA-PI04", "Navegador"),
        ("22", "Duração do bloco configurável", "RF04", "Navegador"),
        ("23", "Aviso de fim de bloco com o aplicativo fechado", "RF07", "Aparelho Android — pendente"),
        ("24", "Dia específico e sequência por data", "RF01", "Navegador"),
        ("25", "Assistente de recuperação no cadastro", "Segurança", "Navegador"),
        ("26", "Esqueci minha senha (pergunta e código)", "Segurança", "Navegador"),
        ("27", "Perfil: nome, e-mail e foto", "Perfil", "Navegador; parte no aparelho pendente"),
        ("28", "Alterar senha e pergunta de segurança", "Segurança", "Navegador"),
        ("29", "Sair sem apagar x excluir conta e zerar", "Segurança", "Navegador"),
    ]
    linhas = [linha([
        celula("Cen.", 700, negrito=True, centro=True),
        celula("O que o cenário verifica", 4000, negrito=True, centro=True),
        celula("Vinculado a", 1600, negrito=True, centro=True),
        celula("Ambiente", 1660, negrito=True, centro=True),
        celula("Status", 1100, negrito=True, centro=True),
    ], cabecalho=True)]
    for num, desc, vinc, amb in cenarios:
        linhas.append(linha([
            celula(num, 700, centro=True),
            celula(desc, 4000),
            celula(vinc, 1600),
            celula(amb, 1660),
            celula("", 1100, centro=True, destaque=True),
        ]))

    b.append(legenda_tabela(
        "Tabela 4 – Evidência da execução dos 29 cenários de teste manual"
    ))
    b.append(tabela([700, 4000, 1600, 1660, 1100], linhas))
    b.append(fonte())

    # --- 8.3 limitacoes ---
    b.append(h2("8.3 Limitações encontradas durante o desenvolvimento"))
    b.append(p(
        "A limitação mais relevante é a ausência de validação em aparelho Android físico. "
        "A rede do ambiente em que os testes foram executados impedia a conexão entre o "
        "celular e o computador, o que manteve a passagem por QR pendente desde o "
        "planejamento. Em consequência, o CA-PI07 não está cumprido e nenhum resultado "
        "deste trabalho deve ser lido como validação em ambiente Android: a captura, a "
        "revisão, o lembrete de saída e a notificação de fim de bloco com o aplicativo "
        "fechado foram verificados no navegador, e no navegador não existe notificação de "
        "sistema. A pendência é a primeira ação registrada para a reta final, e a Tabela 4 "
        "a mantém visível cenário a cenário."
    ))
    b.append(p(
        "A segunda limitação está na natureza da própria verificação: os 29 cenários são "
        "manuais e foram conduzidos pela própria equipe, sem testes automatizados e sem "
        "participantes externos ao projeto. Isso confere cobertura funcional, mas não mede "
        "usabilidade percebida, tempo de conclusão por usuário não envolvido nem "
        "acessibilidade avaliada por pessoas com deficiência. O próprio roteiro registra "
        "essa fronteira ao declarar que a checagem de contraste, de altura da faixa em "
        "tela pequena e de legibilidade dos números é humana."
    ))
    b.append(p(
        "A terceira limitação é de segurança e está descrita na subseção 7.9: o resumo "
        "SHA-256 com salt protege a senha contra leitura direta do banco, mas não é uma "
        "função derivada de chave lenta, e o arquivo do banco não é criptografado em "
        "repouso. A proteção, portanto, vale contra quem consulta os dados de um "
        "aplicativo em uso; não vale contra quem obtém cópia do arquivo e dispõe de "
        "tempo de máquina para testar senhas fracas."
    ))
    b.append(p(
        "Por fim, a equipe de duas pessoas, sem designer e sem analista de qualidade, com "
        "orçamento zero e prazo de seis semanas, impôs escolhas por eliminação: não há "
        "sincronização, exportação, gamificação nem versão para iOS, todas registradas no "
        "TAP como exclusões conscientes de escopo. Registre-se que essa restrição não "
        "comprometeu os objetivos propostos: seis dos sete critérios de aceite estão "
        "cumpridos em navegador, e o sétimo está pendente de condição de teste, e não de "
        "desenvolvimento."
    ))
    b.append(p_vazio())
    return "".join(b)


def secao_seguranca():
    """Subseção 7.9 — Segurança e privacidade (item 5 do feedback)."""
    b = [h2("7.9 Segurança e privacidade dos dados")]
    b.append(p(
        "A conta do Minha Rotina é local: não há servidor, não há sincronização e "
        "nenhuma consulta de rede ocorre em qualquer fluxo do aplicativo — condição "
        "verificada por varredura do código-fonte. Nesta subseção descrevem-se os "
        "mecanismos implementados, suas limitações e as medidas de proteção adotadas, "
        "evitando afirmações absolutas de que algo é garantido."
    ))
    b.append(p(
        "Mecanismos. A senha não é armazenada em texto puro. Aplica-se o algoritmo "
        "SHA-256 sobre a concatenação de um salt aleatório de 16 bytes e da senha, "
        "gerados uma única vez por conta; o banco de dados guarda apenas o resumo "
        "(password_hash) e o salt correspondente, e nunca a senha. A mesma rotina é "
        "aplicada à resposta da pergunta de segurança e ao código de recuperação de 12 "
        "caracteres. O salt distinto por conta impede que duas senhas idênticas produzam "
        "o mesmo resumo e inviabiliza tabelas de consulta pré-computadas. A conferência é "
        "feita por comparação dos resumos, e a normalização de caixa e de espaços da "
        "resposta e do código torna a recuperação tolerante a digitação sem afrouxar a "
        "exigência."
    ))
    b.append(p(
        "Limitações. Dois limites precisam estar explícitos. Primeiro, SHA-256 é um "
        "algoritmo rápido: não é função derivada de senha, como bcrypt ou Argon2, e por "
        "isso não impõe custo computacional relevante a quem tenha obtido o arquivo do "
        "banco e queira testar senhas fracas em lote. Segundo, o banco SQLite não é "
        "criptografado em repouso: qualquer pessoa com acesso físico a um aparelho "
        "destravado pode ler os dados do aplicativo. A proteção, portanto, reduz o risco "
        "de leitura direta e de reuso de resumos; não garante a segurança dos dados contra "
        "um atacante com acesso ao dispositivo."
    ))
    b.append(p(
        "Medidas adotadas. Em face dessas limitações, adotaram-se: ausência de rede e de "
        "coleta de dados, o que retira da equação a interceptação e o vazamento em "
        "servidor; guarda exclusiva de resumos criptográficos, nunca de credenciais em "
        "claro; recuperação de senha inteiramente local, por pergunta de segurança ou por "
        "código exibido uma única vez, sem envio de e-mail; encerramento de sessão e "
        "exclusão total da conta mediante confirmação escrita, que apaga as tabelas "
        "locais; e leitura humana de cada alteração de código antes do commit, com o "
        "repositório Git como ponto de retorno."
    ))
    b.append(p(
        "Em síntese, o Minha Rotina troca superfície de ataque por conveniência: não há "
        "conta remota para comprometer nem servidor para invadir, mas a conveniência de "
        "operar apenas no aparelho tem como contrapartida depender da integridade do "
        "próprio dispositivo. Descrever essa troca é parte da validação, e não uma "
        "ressalva menor."
    ))
    return "".join(b)


# --------------------------------------------------------------------------
# 6. APLICACAO DAS CORRECOES
# --------------------------------------------------------------------------
def aplicar_correcoes(xml):
    # ---- 1) REQUISITOS E CODIGOS (item 1 do feedback) --------------------
    # CA-PI05 x2: Objetivos especificos (Pomodoro) e secao do Timer
    xml = sub(
        xml,
        "com start/pause sem resetar ao trocar de aba e aviso de fim de bloco "
        "apenas ao encerrar o Pomodoro, sem interromper o foco (RF04, RF07, "
        "CA-PI04, CA-PI05);",
        "com iniciar e pausar sem resetar ao trocar de aba e aviso de fim de "
        "bloco apenas ao encerrar o Pomodoro, sem interromper o foco "
        "(RF04, RF07, CA-PI04);",
    )
    # Hoje: CA-PI04 nao pertence a tela do dia
    xml = sub(
        xml,
        "barra de progresso visual com cor dinâmica (RF02, RF05, RF06, "
        "CA-PI02 a CA-PI04);",
        "barra de progresso visual com cor dinâmica (RF02, RF05, RF06 e "
        "CA-PI02);",
    )
    # Falta um OE para a revisao semanal (RF08/CA-PI05)
    oe_timer = paragrafo_por_texto(xml, "Implementar temporizador Pomodoro de duração")
    oe_revisao = p(
        "Estruturar a revisão semanal, exibindo os dias com Inbox zerado sobre sete, as "
        "saídas registradas e o horário médio de saída, além do ajuste escrito da semana "
        "seguinte (RF08 e CA-PI05);"
    )
    xml = inserir_antes(xml, oe_timer, oe_revisao)
    # CA-PI06 apontava para o cenario 23, que testa o aviso de fim de bloco
    xml = sub(xml, "14, 16 e 23", "14 e 16")
    # RNF03 cobre os 29 cenarios, nao 23
    xml = sub(xml, "1 a 23", "1 a 29")

    # Contradicao 4.5 x 6.5 sobre notificacao de fim de bloco
    xml = sub(
        xml,
        "O aviso de fim de Pomodoro, esse, não é notificação do sistema e sim uma "
        "folha dentro do app, mostrada só ao encerrar o bloco e sem interromper o "
        "foco, conforme RF07 e a evidência de Jones et al. (2021).",
        "O aviso de fim de bloco tem dois canais, conforme o cenário 23: com o "
        "aplicativo aberto, quem informa é a folha de conclusão, exibida somente ao "
        "encerrar o bloco e sem interromper o foco (RF07); com o aplicativo fechado, "
        "chega a notificação de sistema agendada — no navegador, que não oferece "
        "notificação de sistema, o aviso vale apenas com o aplicativo aberto, "
        "limitação registrada no TAP. Os dois canais preservam a recomendação de "
        "auxílios externos de memória sem excesso de avisos, conforme Jones et al. "
        "(2021).",
    )
    xml = sub(
        xml,
        "o aviso agendado é o que garante que a pessoa seja avisada mesmo com o app "
        "fechado (CA-PI05).",
        "o aviso agendado é a via prevista para a pessoa ser avisada com o aplicativo "
        "fechado (RF07 e cenário 23, este último pendente de validação em aparelho).",
    )

    # ---- 2) ANDROID — nada pode afirmar validacao completa (item 3) -------
    xml = sub(
        xml,
        "O resultado é um aplicativo funcional, persistido localmente e validado por "
        "sete critérios de aceite e 29 cenários de teste manual, unindo teoria e "
        "prática.",
        "O resultado é um aplicativo funcional, persistido localmente, executado nos "
        "29 cenários de teste manual no navegador e validado em seis dos sete "
        "critérios de aceite, ficando pendente o CA-PI07, a passagem por aparelho "
        "Android; a análise das limitações consta da subseção 8.3, unindo teoria e "
        "prática.",
    )
    xml = sub(
        xml,
        "validated by seven acceptance criteria and 29 manual test scenarios, "
        "showing how theory meets practice.",
        "run through 29 manual test scenarios in the browser and validated against "
        "six of the seven acceptance criteria, with CA-PI07 — the run on an Android "
        "device — still pending; the limitations are analysed in Subsection 8.3, "
        "showing how theory meets practice.",
    )
    xml = sub(
        xml,
        "Validar o funcionamento do sistema por meio de 7 critérios de aceite e 29 "
        "cenários de teste manuais, além de verificação estática contínua com o "
        "compilador TypeScript e o ESLint.",
        "Validar o funcionamento do sistema por meio dos 7 critérios de aceite e dos "
        "29 cenários de teste manuais, além de verificação estática contínua com o "
        "compilador TypeScript e o ESLint, registrando o alcance de cada critério e "
        "as pendências na subseção 8.3.",
    )
    xml = sub(
        xml,
        "alta produtividade com teste via QR em 1 Android.",
        "alta produtividade com teste via QR, com a passagem em aparelho Android "
        "pendente de validação (CA-PI07).",
    )
    xml = sub(
        xml,
        "A passagem em aparelho Android físico por QR ficou pendente: a rede do "
        "ambiente onde os testes rodaram impedia a conexão entre o celular e o "
        "computador.",
        "A passagem em aparelho Android físico por QR ficou pendente: a rede do "
        "ambiente onde os testes rodaram impedia a conexão entre o celular e o "
        "computador. Por isso nenhum resultado deste trabalho é apresentado como "
        "validação em ambiente Android; a limitação é retomada na subseção 8.3.",
    )
    xml = sub(
        xml,
        "tudo 100% local em português, validado por 7 critérios de aceite e 29 "
        "cenários de teste manual.",
        "tudo 100% local em português, executado nos 29 cenários de teste manual e "
        "validado em 6 dos 7 critérios de aceite, com o sétimo (CA-PI07, execução em "
        "aparelho Android) pendente.",
    )

    # ---- 3) SEGURANCA — sem afirmacao absoluta (item 5) ------------------
    xml = sub(
        xml,
        "e a senha nunca é guardada em texto puro — segue o cálculo de hash SHA-256 "
        "com salt aleatório, de modo que nem quem abre o banco de dados consegue "
        "lê-la.",
        "e a senha não é guardada em texto puro: aplica-se o hash SHA-256 sobre a "
        "concatenação de um salt aleatório de 16 bytes, gerado por conta, de modo "
        "que o banco armazena apenas o resumo criptográfico e não a senha. Os "
        "mecanismos, suas limitações e as medidas de proteção são detalhados na "
        "subseção 7.9.",
    )
    xml = sub(
        xml,
        "Essa abordagem facilitou a manutenção, garantiu privacidade e tornou o app "
        "utilizável sem internet após instalado, conforme RNF03 e CA-PI07.",
        "Essa abordagem facilitou a manutenção, manteve os dados no próprio aparelho "
        "em vez de servidor externo e tornou o aplicativo utilizável sem internet "
        "após instalado, conforme RNF03 e CA-PI07.",
    )
    xml = sub(
        xml,
        "de uma plataforma moderna, simples e com privacidade total, pois todo o "
        "dado fica no aparelho.",
        "de uma plataforma moderna, simples e com privacidade ampliada, pois todo o "
        "dado fica no aparelho; as medidas de proteção e suas limitações estão "
        "descritas na subseção 7.9.",
    )
    xml = sub(
        xml,
        "privacidade total e execução offline",
        "privacidade reforçada e execução offline",
    )
    xml = sub(
        xml,
        "proporcionando maior organização, agilidade, privacidade e segurança no "
        "controle das informações, sem dependência de conta, nuvem ou internet.",
        "proporcionando maior organização, agilidade, privacidade e proteção das "
        "informações no próprio aparelho, sem dependência de conta, nuvem ou "
        "internet.",
    )

    # ---- 4) ESCRITA ACADEMICA (item 7) ----------------------------------
    xml = sub(xml, "a a persistência local foi escolha da equipe",
                 "a persistência local foi escolha da equipe")
    xml = sub(xml, "permitindo construção robusta e evolutiva para próximo semestre "
                   "com backend.",
                 "permitindo construção robusta e evolutiva para o próximo semestre, "
                 "com backend.")
    xml = sub(xml, "trocar de aba no meio do caminho da ideia até a prioridade só "
                   "custava velocidade",
                 "trocar de aba no meio do caminho da ideia até a prioridade "
                 "acarretava perda de velocidade")
    xml = sub(xml, "embaixo, o inbox despejado", "abaixo, a lista do Inbox")
    xml = sub(xml, "com botões separados em cada linha, o olhar ia para o controle "
                   "em vez de ir para a tarefa",
                 "com botões separados em cada linha, o olhar se dirigia ao controle "
                 "em vez da tarefa")
    xml = sub(xml, "A limitação, porém, nunca é beco sem saída:",
                 "A limitação, contudo, não é um beco sem saída:")
    xml = sub(xml, "a dupla descreve a tarefa em português claro",
                 "os dois integrantes descrevem a tarefa em português claro")
    xml = sub(xml, "o agente multiplicou a dupla no trabalho mecânico",
                 "o agente ampliou a capacidade da equipe no trabalho mecânico")
    xml = sub(xml, "entrega cada mudança como diff para a dupla conferir",
                 "entrega cada alteração como diferença (diff) para a equipe conferir")
    xml = sub(xml, "de 2 desenvolvedores sem designer/QA dedicado",
                 "de dois desenvolvedores, sem designer nem analista de qualidade "
                 "dedicados")
    xml = sub(xml, "conferida pela dupla antes de cada commit",
                 "conferida pela equipe antes de cada commit")
    # padroniza "app" -> "aplicativo" na escrita corrida (as etiquetas de tela
    # sao literais e ficam como estao)
    xml = sub_ocorrencias(xml, " o app", " o aplicativo", minimo=5)
    xml = sub_ocorrencias(xml, " do app", " do aplicativo", minimo=1)
    # ---- 6) REFERENCIAS NOVAS CITADAS NA FUNDAMENTACAO (item 4) -----------
    chen = paragrafo_por_texto(
        xml, "CHEN, X. J. et al. The effect of implementation intention"
    )
    xml = inserir_depois(
        xml, chen,
        p("CIRILLO, Francesco. The Pomodoro Technique: the acclaimed time-management "
          "system that has transformed how we work. New York: Currency, 2018.")
    )
    vargas = paragrafo_por_texto(
        xml, "VARGAS, Ricardo Viana. Gerenciamento de projetos."
    )
    xml = inserir_depois(
        xml, vargas,
        p("W3C. Web Content Accessibility Guidelines (WCAG) 2.1. W3C Recommendation, "
          "6 May 2025. Disponível em: https://www.w3.org/TR/WCAG21/. "
          "Acesso em: 26 nov. 2026.")
    )

    xml = sub_ocorrencias(xml, "apresentação pelo QR (1 Android e Wi-Fi na hora)",
                             "apresentação pelo QR (um aparelho Android e Wi-Fi na hora)")
    xml = sub_ocorrencias(xml, "abrindo pelo QR em 1 Android, provado por demo funcionando",
                             "abrindo pelo QR em um aparelho Android, provado por demo "
                             "funcionando")

    # ---- 5) NUMERACAO DE TABELAS E FIGURAS -------------------------------
    xml = sub(xml, "A Tabela 3 apresenta a distribuição",
                 "A Tabela 2 apresenta a distribuição")
    xml = sub(xml, "Tabela 3 - Cronograma de desenvolvimento",
                 "Tabela 2 – Cronograma de desenvolvimento")
    xml = sub(xml, "Tabela 1 - Requisitos funcionais",
                 "Tabela 1 – Requisitos funcionais")
    xml = sub(xml, "Fonte: telas-minha-rotina.md.",
                 "Fonte: Autores (2026).")

    # Figuras: numeracao em ordem de aparecimento e traco unico
    for antigo, novo in [
        ("Figura 08", "Figura 9"), ("Figura 07", "Figura 8"),
        ("Figura 06", "Figura 7"), ("Figura 05", "Figura 6"),
        ("Figura 04", "Figura 5"), ("Figura 03", "Figura 4"),
        ("Figura 02", "Figura 3"), ("Figura 01", "Figura 2"),
    ]:
        xml = xml.replace(antigo, novo)
    xml = sub(xml, "Figura 3 - Telas do aplicativo", "Figura 3 – Telas do aplicativo")
    xml = sub(xml, "Figura 2 - Estrutura Analítica", "Figura 2 – Estrutura Analítica")

    # ---- 6) TITULOS VAZIOS (nao devem aparecer em sumario) ---------------
    for vazio in [
        '<w:p><w:pPr><w:pStyle w:val="Heading2"/>'
        '<w:keepNext w:val="false"/><w:keepLines w:val="false"/>'
        '<w:spacing w:lineRule="auto" w:line="360" w:before="360" w:after="80"/>'
        '<w:ind w:firstLine="720"/><w:jc w:val="both"/>'
        '<w:rPr><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>'
        '<w:r><w:rPr><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
        '<w:t> </w:t></w:r></w:p>',
    ]:
        while xml.count(vazio):
            xml = xml.replace(vazio, "", 1)

    # ---- 7) RESUMO E ABSTRACT EM ATE 150 PALAVRAS ------------------------
    # Limite pedido pelo usuario. Cortes aprovados: "em qualquer idade, com
    # rotina variavel", "prototipagem visual", "em menos de dez segundos" e
    # "a foto (ou as iniciais) sempre a vista". Contagem verificada:
    # 148 palavras (pt) e 138 (en).
    xml = sub(
        xml,
        "O presente Projeto Integrador propõe o Minha Rotina, aplicativo mobile de "
        "organização de rotina para pessoas com dificuldade de lembrar das coisas, em "
        "qualquer idade, com rotina variável, desenvolvido em React Native via Expo, "
        "Node.js e TypeScript, com persistência no aparelho. O trabalho percorre "
        "levantamento de requisitos, planejamento, modelagem, desenvolvimento e testes, "
        "integrando Programação para Dispositivos Móveis I, Programação Orientada a "
        "Objetos e Avaliação de Software. A metodologia foi incremental, em três sprints "
        "de duas semanas, com versionamento em Git e prototipagem visual. A solução é "
        "100% local, em português, sem internet: captura em inbox único em menos de dez "
        "segundos, limite de três prioridades por dia, checklist de saída no ponto de "
        "ação e temporizador Pomodoro de duração configurável; completando as cinco "
        "abas está a aba Perfil, com a foto (ou as iniciais) sempre à vista no canto "
        "superior direito de qualquer tela e a recuperação de senha 100% local. O "
        "resultado é um aplicativo funcional, persistido localmente, executado nos 29 "
        "cenários de teste manual no navegador e validado em seis dos sete critérios de "
        "aceite, ficando pendente o CA-PI07, a passagem por aparelho Android; a análise "
        "das limitações consta da subseção 8.3, unindo teoria e prática.",
        "O presente Projeto Integrador propõe o Minha Rotina, aplicativo mobile de "
        "organização de rotina para pessoas com dificuldade de lembrar das coisas, "
        "desenvolvido em React Native via Expo, Node.js e TypeScript, com persistência "
        "local. O trabalho percorre requisitos, planejamento, modelagem, "
        "desenvolvimento e testes, integrando Programação para Dispositivos Móveis I, "
        "Programação Orientada a Objetos e Avaliação de Software, em metodologia "
        "incremental de três sprints de duas semanas com versionamento em Git. A "
        "solução é 100% local, em português e sem internet: captura em inbox único, "
        "limite de três prioridades diárias, checklist de saída, temporizador Pomodoro "
        "configurável e aba Perfil com recuperação de senha local. O resultado é um "
        "aplicativo funcional, executado nos 29 cenários de teste manual no navegador e "
        "validado em seis dos sete critérios de aceite, pendente apenas o CA-PI07, a "
        "execução em aparelho Android; a análise das limitações consta da subseção 8.3, "
        "unindo teoria e prática.",
    )
    xml = sub(
        xml,
        "This Integrative Project presents Minha Rotina, a mobile routine organization "
        "application for people with difficulty remembering things and variable "
        "routines, developed with React Native through Expo, Node.js and TypeScript, "
        "with the database on the device itself. The work covers requirements, "
        "planning, modeling, development and testing, integrating Mobile Programming "
        "I, Object-Oriented Programming, and Software Evaluation. The methodology was "
        "incremental, in three two-week sprints, with Git versioning and visual "
        "prototyping. The solution is fully local, in Portuguese, with no internet: "
        "capture into a single inbox in under ten seconds, a limit of three priorities "
        "per day, an exit checklist at the point of action, and a Pomodoro timer with "
        "configurable duration. The result is a functional application, persisted "
        "locally and run through 29 manual test scenarios in the browser and validated "
        "against six of the seven acceptance criteria, with CA-PI07 — the run on an "
        "Android device — still pending; the limitations are analysed in Subsection "
        "8.3, showing how theory meets practice. The app ships five tabs — Hoje, "
        "Saída, Timer, Revisão and Perfil — with the profile photo (or initials) "
        "always visible in the corner of every screen and an all-local password "
        "recovery flow.",
        "This Integrative Project presents Minha Rotina, a mobile routine organization "
        "application for people with difficulty remembering things, developed with "
        "React Native through Expo, Node.js and TypeScript, with local persistence. "
        "The work covers requirements, planning, modeling, development and testing, "
        "integrating Mobile Programming I, Object-Oriented Programming and Software "
        "Evaluation, following an incremental methodology of three two-week sprints "
        "with Git versioning. The solution is fully local, in Portuguese and offline: "
        "single-inbox capture, a limit of three daily priorities, an exit checklist, a "
        "configurable Pomodoro timer and a Perfil tab with local password recovery. "
        "The result is a functional application, run through 29 manual test scenarios "
        "in the browser and validated against six of the seven acceptance criteria, "
        "with only CA-PI07 — execution on an Android device — still pending; the "
        "limitations are analysed in Subsection 8.3, showing how theory meets practice.",
    )
    return xml


def mover_figura_revisao(xml):
    """Move imagem + legenda da Revisão para depois do texto da subseção 7.6."""
    texto_66 = paragrafo_por_texto(xml, "Exibe o resumo da semana")
    # bloco = paragrafo com desenho imediatamente apos o H2 6.7 + legenda + fonte
    h2_67 = paragrafo_por_texto(xml, "6.7 Tela de Perfil")
    i = xml.index(h2_67)
    resto = xml[i + len(h2_67):]
    desenhos = re.findall(r"<w:p\b[^>]*>.*?</w:p>", resto, re.S)
    if len(desenhos) < 3:
        raise Erro("nao encontrei os 3 paragrafos da Figura da Revisao")
    img, legenda, fonte_p = desenhos[0], desenhos[1], desenhos[2]
    if "<w:drawing>" not in img or "Figura 8 – Aba Revisão" not in legenda:
        raise Erro(f"ordem inesperada: {texto_de(legenda)[:60]!r}")
    for bloco in (img, legenda, fonte_p):
        xml = xml.replace(bloco, "", 1)
    return inserir_depois(xml, texto_66, img + legenda + fonte_p)


def ajustar_tap(xml):
    """Corrige o Anexo A (TAP), que e uma versao anterior do documento."""
    xml = sub(
        xml,
        "Programação para Dispositivos Móveis I, Programação Orientada a Objetos, "
        "Tópicos Avançados em Análise e Desenvolvimento de Sistemas e Avaliação "
        "de Software",
        "Programação para Dispositivos Móveis I, Programação Orientada a Objetos "
        "e Avaliação de Software",
    )
    xml = sub(
        xml,
        "O Minha Rotina integra as quatro disciplinas do semestre em um produto "
        "real: Programação para Dispositivos Móveis I dá a forma (Expo, TypeScript e "
        "SQLite offline), Programação Orientada a Objetos dá a arquitetura (padrões "
        "Singleton e Observer), Tópicos Avançados em Análise e Desenvolvimento de "
        "Sistemas dá os requisitos com regras por tela e Avaliação de Software dá os "
        "critérios mensuráveis de aceite (CA-PI01 a CA-PI07) e o roteiro de testes.",
        "O Minha Rotina integra as três disciplinas do semestre em um produto real: "
        "Programação para Dispositivos Móveis I dá a forma (Expo, TypeScript e SQLite "
        "offline), Programação Orientada a Objetos dá a arquitetura (padrões "
        "Singleton e Observer) e Avaliação de Software dá os requisitos com regras "
        "por tela, os critérios mensuráveis de aceite (CA-PI01 a CA-PI07) e o roteiro "
        "de testes.",
    )
    xml = sub(
        xml,
        "CA-PI05: aviso de fim de bloco só ao encerrar, mostrando o progresso do dia.",
        "CA-PI05: a revisão conta os dias com inbox zerado, mostra as saídas "
        "registradas e o horário médio de saída.",
    )
    xml = sub(
        xml,
        "aplicativo funcional instalado por QR ou APK com 4 abas (Hoje, Saída, Timer "
        "e Revisão)",
        "aplicativo funcional instalado por QR ou APK com 5 abas (Hoje, Saída, "
        "Timer, Revisão e Perfil)",
    )
    xml = sub(xml, "roteiro de 23 casos de teste manual",
                 "roteiro de 29 cenários de teste manual")
    xml = sub(xml, "integração prática das quatro disciplinas",
                 "integração prática das três disciplinas")
    xml = sub(xml, "Programação II POO", "Programação Orientada a Objetos")

    # remove a linha da disciplina que nao integra o projeto
    linhas = re.findall(r"<w:tr>.*?</w:tr>", xml, re.S)
    alvo = [q for q in linhas if "Tópicos Avançados em Análises" in texto_de(q)]
    if len(alvo) != 1:
        raise Erro(f"linha do TAP 'Tópicos Avançados': achei {len(alvo)}")
    xml = xml.replace(alvo[0], "", 1)

    # renumera as secoes do anexo (faltava a 9; havia dois 15)
    for antigo, novo in [
        ("10. RESTRIÇÕES", "9. RESTRIÇÕES"),
        ("11. RISCOS", "10. RISCOS"),
        ("12.PARTES INTERESSADAS", "11. PARTES INTERESSADAS"),
        ("12. PARTES INTERESSADAS", "11. PARTES INTERESSADAS"),
        ("13. CRONOGRAMA DE ENTREGAS MACRO", "12. CRONOGRAMA DE ENTREGAS MACRO"),
        ("14. CRITÉRIOS DE ACEITAÇÃO", "13. CRITÉRIOS DE ACEITAÇÃO"),
        ("15. APROVAÇÕES", "14. APROVAÇÕES"),
        ("15. DISCIPLINAS", "DISCIPLINAS"),
    ]:
        xml = xml.replace(esc(antigo), esc(novo))
    return xml


def cmd_aplicar(sufixo="v7"):
    """Regenera 'MinhaRotina-PI <sufixo>.docx' a partir da origem v6."""
    global ALVO
    ALVO = os.path.join(DOCS, f"MinhaRotina-PI {sufixo}.docx")
    print(f"ORIGEM: {ORIGEM}")
    print(f"ALVO  : {ALVO}")
    xml, z = abrir(ORIGEM)
    antes = medir(xml)
    print("ANTES :", antes)

    bak = backup(ORIGEM)
    print("BACKUP:", bak)
    if os.path.exists(ALVO):
        copia = ALVO + ".bak-antes-regeneracao-02122026"
        if not os.path.exists(copia):
            shutil.copy2(ALVO, copia)
        print("BACKUP do alvo:", copia)

    xml = aplicar_correcoes(xml)
    xml = mover_figura_revisao(xml)
    xml = ajustar_tap(xml)

    # renumera subsecoes existentes (ordem importa: das ultimas para as primeiras)
    xml = renumerar_h2(xml, {
        "6.8": "7.8", "6.7": "7.7", "6.6": "7.6", "6.5": "7.5",
        "6.4": "7.4", "6.3": "7.3", "6.2": "7.2", "6.1": "7.1",
        "5.1": "6.1",
        "4.9": "5.9", "4.8": "5.8", "4.7": "5.7", "4.6": "5.6",
        "4.5": "5.5", "4.4": "5.4", "4.3": "5.3", "4.2": "5.2",
        "4.1": "5.1",
        "3.3": "4.3", "3.2": "4.2", "3.1": "4.1",
    })

    # insere as duas secoes novas
    h1_metodologia = paragrafo_por_texto(xml, "METODOLOGIA")
    xml = inserir_antes(xml, h1_metodologia, secao_fundamentacao())

    h1_conclusao = paragrafo_por_texto(xml, "CONCLUSÃO")
    xml = inserir_antes(xml, h1_conclusao, secao_resultados())

    # subsecao de seguranca, logo apos a integracao local com o banco
    h2_banco = paragrafo_por_texto(xml, "7.8 Integração local com banco")
    fim = xml.index(h2_banco) + len(h2_banco)
    fim += len(paragrafo_por_texto(xml[fim:], "Segundo Sommerville (2019), a integração"))
    xml = xml[:fim] + secao_seguranca() + xml[fim:]

    # entrelinha igual em todo o documento (NBR 14724:2011, 5.2) — conferido
    # antes/depois para provar que so atributos mudaram
    pre_norm = medir(xml)
    xml, contadores = normalizar_espacamento(xml)
    pos_norm = medir(xml)
    for chave in ("palavras", "paragrafos", "tabelas", "linhas_tabela",
                  "figuras", "titulo_vazio"):
        if pre_norm[chave] != pos_norm[chave]:
            raise Erro(
                f"normalizacao alterou {chave}: {pre_norm[chave]} -> {pos_norm[chave]}"
            )
    print("ENTRELINHA:", contadores)

    depois = medir(xml)
    print("DEPOIS:", depois)

    if depois["palavras"] <= antes["palavras"]:
        raise Erro("contagem de palavras NAO AUMENTOU — algo foi perdido")
    if depois["tabelas"] != antes["tabelas"] + 2:
        raise Erro(f"tabelas: {depois['tabelas']} (esperado {antes['tabelas'] + 2})")
    if depois["figuras"] != antes["figuras"]:
        raise Erro(f"figuras: {depois['figuras']} != {antes['figuras']} (alguma imagem se perdeu)")
    if depois["titulo_vazio"] != antes["titulo_vazio"]:
        # Nao sao titulos de verdade: sao paragrafos de estilo Heading que
        # carregam <w:br w:type="page"/> (quebra de pagina). Remover
        # juntaria a Conclusao com as Referencias. Mantidos de proposito.
        raise Erro(
            f"titulo/quebra alterado: {antes['titulo_vazio']} -> "
            f"{depois['titulo_vazio']}"
        )

    gravar(ALVO, xml, z)
    print(f"GRAVADO: {ALVO}")

    novo_xml, _ = abrir(ALVO)
    depois_arq = medir(novo_xml)
    if depois_arq != depois:
        raise Erro("o arquivo gravado nao bate com o xml medido")
    print("CONFERENCIA de reabertura: OK")


def cmd_medir(caminho):
    xml, _ = abrir(caminho)
    print(caminho)
    print(" ", medir(xml))


def cmd_validar(caminho):
    ok, msg = prova_de_vida(caminho)
    print(("OK   " if ok else "FALHA") + " " + msg)
    return 0 if ok else 1


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else "medir"
    if modo == "medir":
        cmd_medir(sys.argv[2] if len(sys.argv) > 2 else ORIGEM)
    elif modo == "aplicar":
        cmd_aplicar(sys.argv[2] if len(sys.argv) > 2 else "v7")
    elif modo == "validar":
        if len(sys.argv) < 3:
            raise SystemExit("informe o arquivo: validar <arquivo.docx>")
        sys.exit(cmd_validar(sys.argv[2]))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main()
    except Erro as e:
        print("ABORTADO — nada foi gravado:", e)
        raise SystemExit(1)
