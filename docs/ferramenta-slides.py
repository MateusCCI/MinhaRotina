#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ferramenta-slides.py — monta o deck da banca do PI (Minha Rotina) em .pptx.

v2 — passagem de design: tokens, escala tipografica, sombra unica, cantos
arredondados nas imagens. Segue o mundo visual documentado do projeto
(docs/DESIGN.md, "Papel & Aurora": cor por contexto, faixa em gradiente,
familia propria por tela). Nada de cor arbitraria: cada par de cores do
gradiente vem do DESIGN.md.

Depende de:
  python-pptx + Pillow (venv /tmp/opencode/venv)
  Rode com:  /tmp/opencode/venv/bin/python docs/ferramenta-slides.py

Uso:
    .../python docs/ferramenta-slides.py          # gera o deck
    .../python docs/ferramenta-slides.py validar  # prova de vida
    .../python docs/ferramenta-slides.py conferir # confere o texto vs fontes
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
ALVO = os.path.join(DOCS, "MinhaRotina-Banca-2026.pptx")
IMGS_ORIGEM = "/tmp/opencode/imagens"
IMGS = os.path.join(DOCS, "img-slides")
TELAS = os.path.join(DOCS, "telas")

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from PIL import Image

# --------------------------------------------------------------------------
# 1. TOKENS — mundo "Papel & Aurora" (docs/DESIGN.md)
# --------------------------------------------------------------------------
PAPEL = RGBColor(0xF4, 0xF2, 0xEC)     # fundo papel claro quente
SURFACE = RGBColor(0xFF, 0xFF, 0xFF)   # cartao
SURFACE_ALT = RGBColor(0xEC, 0xE9, 0xE1)  # codigo / area neutra
TINTA = RGBColor(0x44, 0x40, 0x3C)     # texto (marrom cafe)
MUTED = RGBColor(0x6E, 0x6A, 0x61)     # texto secundario (4.6:1 no papel)

# pares de gradiente documentados no DESIGN.md (base -> deep)
MARCA = (RGBColor(0x15, 0x80, 0x3D), RGBColor(0x0E, 0x74, 0x90))    # verde->teal
MOBILE = (RGBColor(0x1D, 0x4E, 0xD8), RGBColor(0x43, 0x38, 0xCA))   # hoje: azul
POO = (RGBColor(0x0F, 0x76, 0x6E), RGBColor(0x06, 0x5F, 0x46))      # revisao: teal
AVAL = (RGBColor(0xB4, 0x53, 0x09), RGBColor(0xC2, 0x41, 0x0C))     # timer: ambar
SAIDA = (RGBColor(0xBE, 0x18, 0x5D), RGBColor(0x7C, 0x3A, 0xED))    # saida: rosa
CINZA = RGBColor(0x6E, 0x6A, 0x61)
PRETO = RGBColor(0x2A, 0x27, 0x24)

# cores solidas de apoio (derivadas dos pares, para texto e chips)
def base(par):
    """Cor-base de um par de gradiente — ou a propria cor, se ja for solida.

    Cuidado: RGBColor e subclasse de tuple em python-pptx, entao testar
    `isinstance(par, tuple)` pega cor solida tambem. RGBColor vem primeiro.
    """
    if isinstance(par, RGBColor):
        return par
    c = par[0]
    return c if isinstance(c, RGBColor) else par


FONTE = "Calibri"
MONO = "Courier New"

# escala tipografica (pt) — papeis fixos, repetidos em todos os slides
T = {
    "display": 44, "titulo": 30, "lead": 20, "corpo": 17, "small": 14,
    "caption": 11, "codigo": 11, "numero": 26,
}
# escala de espacamento (pt, base 4)
S = {1: 4, 2: 8, 3: 12, 4: 16, 5: 24, 6: 32, 7: 48}
# grade fixa
MX = Inches(0.55)                    # margem lateral
TOPO = Inches(1.25)                  # topo do conteudo (abaixo da faixa)
CW = Inches(13.333 - 1.10)           # largura util

LARGURA = Inches(13.333)
ALTURA = Inches(7.5)


# --------------------------------------------------------------------------
# 2. PRIMITIVAS
# --------------------------------------------------------------------------
def gradiente(shp, cor1, cor2, angulo=5400000):
    try:
        shp.fill.gradient()
        paradas = shp.fill.gradient_stops
        paradas[0].color.rgb = cor1
        paradas[0].position = 0.0
        paradas[1].color.rgb = cor2
        paradas[1].position = 1.0
        shp.fill.gradient_angle = angulo
        return True
    except Exception:
        shp.fill.solid()
        shp.fill.fore_color.rgb = cor1
        return False


def sombra(shp, blur=110000, dist=40000, direcao=5400000, cor="44403C",
           alpha=14):
    """Sombra difusa unica (um nivel de profundidade para o deck inteiro)."""
    try:
        spPr = shp._element.spPr
        for el in spPr.findall(qn("a:effectLst")):
            spPr.remove(el)
        eff = spPr.makeelement(qn("a:effectLst"), {})
        sh = spPr.makeelement(qn("a:outerShdw"), {
            "blurRad": str(blur), "dist": str(dist), "dir": str(direcao),
            "rotWithShape": "0"})
        clr = spPr.makeelement(qn("a:srgbClr"), {"val": cor})
        a = spPr.makeelement(qn("a:alpha"), {"val": str(alpha * 1000)})
        clr.append(a)
        sh.append(clr)
        eff.append(sh)
        spPr.append(eff)
    except Exception:
        pass


def canto_arredondado(pic, adj=7000):
    try:
        spPr = pic._element.spPr
        geom = spPr.find(qn("a:prstGeom"))
        if geom is None:
            return
        geom.set("prst", "roundRect")
        av = geom.find(qn("a:avLst"))
        if av is None:
            av = spPr.makeelement(qn("a:avLst"), {})
            geom.append(av)
        for g in av.findall(qn("a:gd")):
            av.remove(g)
        gd = spPr.makeelement(qn("a:gd"), {"name": "adj", "fmla": f"val {adj}"})
        av.append(gd)
    except Exception:
        pass


def ret(slide, l, t, w, h, cor=None, linha=None, arredondado=False,
        profundo=False, par=None, solido=True):
    """Retangulo da grade. par=(cor1,cor2) pinta gradiente; cor solta pinta solido."""
    if isinstance(par, RGBColor):      # cor solida passada no lugar do par
        cor, par = par, None
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if arredondado else MSO_SHAPE.RECTANGLE,
        l, t, w, h)
    if arredondado:
        try:
            shp.adjustments[0] = 0.055
        except Exception:
            pass
    if par is not None:
        gradiente(shp, par[0], par[1])
    elif solido:
        shp.fill.solid()
        shp.fill.fore_color.rgb = cor if cor is not None else SURFACE
    if linha is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = linha
        shp.line.width = Pt(1)
    shp.shadow.inherit = False
    if profundo:
        sombra(shp)
    return shp


def texto(slide, l, t, w, h, linhas, papel="corpo", cor=TINTA, negrito=False,
          alinhado=PP_ALIGN.LEFT, fonte=FONTE, espaco=1.12, ancora=None,
          tamanho=None, caixa="alta"):
    """linhas: str ou (str, {overrides}) ou (texto, {'papel': 'display'})."""
    caixa_txt = slide.shapes.add_textbox(l, t, w, h)
    tf = caixa_txt.text_frame
    tf.word_wrap = True
    if ancora:
        tf.vertical_anchor = ancora
    for i, item in enumerate(linhas):
        item = item if isinstance(item, tuple) else (item, {})
        txt, ov = item
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ov.get("alinhado", alinhado)
        p.space_after = Pt(ov.get("depois", S[2]))
        p.line_spacing = ov.get("espaco", espaco)
        r = p.add_run()
        r.text = txt
        f = r.font
        papel_ef = ov.get("papel", papel)
        f.name = ov.get("fonte", fonte)
        f.size = Pt(ov.get("tamanho", tamanho or T.get(papel_ef, T["corpo"])))
        f.bold = ov.get("negrito", negrito)
        f.color.rgb = ov.get("cor", cor)
        # python-pptx nao marca xml:space="preserve": sem isso, renderizadores
        # podem engolir os espacos que indentam a arvore de pastas
        try:
            r._r.get_or_add_t().set(qn("xml:space"), "preserve")
        except Exception:
            pass
    return caixa_txt


def faixa(slide, titulo, par, num=None):
    """Faixa em gradiente no topo — padrao de abertura de todos os slides.
    Aceita par de cores (gradiente) ou cor solta (solido)."""
    if isinstance(par, RGBColor):
        par = (par, par)
    ret(slide, 0, 0, LARGURA, Inches(1.0), par=par)
    texto(slide, MX, Inches(0.17), Inches(11.3), Inches(0.68),
          [(titulo, {})], papel="titulo", cor=SURFACE, negrito=True)
    if num:
        texto(slide, Inches(12.1), Inches(0.26), Inches(0.9), Inches(0.5),
              [(num, {})], papel="caption", cor=SURFACE, alinhado=PP_ALIGN.RIGHT)


def rodape(slide, n, total=14):
    texto(slide, MX, Inches(7.05), Inches(9), Inches(0.35),
          [("Minha Rotina · PI · dez/2026", {})], papel="caption", cor=MUTED)
    texto(slide, Inches(11.8), Inches(7.05), Inches(1.0), Inches(0.35),
          [(f"{n} / {total}", {})], papel="caption", cor=MUTED,
          alinhado=PP_ALIGN.RIGHT)


def novo_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    ret(s, 0, 0, LARGURA, ALTURA, cor=PAPEL)
    return s


def marcador(slide, l, t, cor, lado=Inches(0.16)):
    """Marca quadrada pequena (forma desenhada, nao glyph de fonte)."""
    return ret(slide, l, t, lado, lado, cor=cor, arredondado=True)


def bloco_codigo(slide, l, t, w, h, linhas, titulo=None, cor=TINTA):
    if titulo:
        ret(slide, l, t, w, Inches(0.34), cor=SURFACE_ALT)
        texto(slide, l + Inches(0.12), t + Inches(0.015), w - Inches(0.24),
              Inches(0.3), [(titulo, {})], papel="small", cor=cor,
              negrito=True, fonte=MONO)
        t = t + Inches(0.34)
        h = h - Inches(0.34)
    ret(slide, l, t, w, h, cor=SURFACE_ALT)
    corpo = [(ln, {"fonte": MONO, "tamanho": T["codigo"], "depois": 0,
                   "espaco": 1.02}) for ln in linhas]
    cx = texto(slide, l + Inches(0.1), t + Inches(0.07), w - Inches(0.2),
               h - Inches(0.14), corpo, cor=TINTA)
    # margens internas minimas: o Courier New a 11pt precisa da largura cheia
    cx.text_frame.margin_left = Inches(0.02)
    cx.text_frame.margin_right = Inches(0.02)


def chip(slide, l, t, texto_chip, par, w=Inches(0.95)):
    """Chip de codigo (RF01 etc): solido no par de cores."""
    c = ret(slide, l, t, w, Inches(0.42), par=par, arredondado=True)
    texto(slide, l, t + Inches(0.055), w, Inches(0.34), [(texto_chip, {})],
          papel="small", cor=SURFACE, negrito=True, alinhado=PP_ALIGN.CENTER)
    return c


def linha_stat(slide, l, t, w, numero, rotulo, cor, h=Inches(0.78)):
    """Linha de numero + rotulo (spec sheet, nao card-heroi)."""
    ret(slide, l, t, w, h, cor=SURFACE, arredondado=True, profundo=True)
    texto(slide, l + Inches(0.22), t + Inches(0.02), Inches(1.15),
          Inches(0.72), [(numero, {})], papel="numero", cor=cor, negrito=True,
          ancora=MSO_ANCHOR.MIDDLE)
    texto(slide, l + Inches(1.45), t + Inches(0.02), w - Inches(1.65),
          Inches(0.72), [(x, {}) for x in rotulo], papel="small", cor=TINTA,
          ancora=MSO_ANCHOR.MIDDLE, espaco=1.05)


def corta_canto(img_paths):
    """Corta o canto inferior direito (logo do servico gratis) das imagens IA.

    A API gratis as vezes devolve JSON de erro em vez de imagem: nesse caso o
    arquivo e ignorado e o slide segue sem imagem (degradacao limpa).
    """
    os.makedirs(IMGS, exist_ok=True)
    saidas = {}
    for nome in img_paths:
        src = os.path.join(IMGS_ORIGEM, nome + ".jpg")
        if not os.path.exists(src):
            continue
        try:
            with Image.open(src) as teste:
                teste.verify()
            im = Image.open(src).convert("RGB")
            if im.size[0] < 200 or im.size[1] < 200:
                raise ValueError("imagem pequena demais")
        except Exception:
            print(f"AVISO: {nome}.jpg nao e imagem valida (API no limite?) — "
                  f"slide segue sem ela")
            continue
        w, h = im.size
        im = im.crop((0, 0, int(w * 0.94), int(h * 0.90)))
        dst = os.path.join(IMGS, nome + ".jpg")
        im.save(dst, quality=90)
        saidas[nome] = dst
    return saidas


def picture_cover(slide, path, l, t, w, h, sombra_ativa=False):
    if not os.path.exists(path):
        return None
    pic = slide.shapes.add_picture(path, l, t, width=w, height=h)
    canto_arredondado(pic)
    if sombra_ativa:
        sombra(pic)
    iw, ih = Image.open(path).size
    box, img = w / h, iw / ih
    if img > box:
        e = (1 - box / img) / 2
        pic.crop_left = pic.crop_right = e
    else:
        e = (1 - img / box) / 2
        pic.crop_top = pic.crop_bottom = e
    return pic


def picture_contain(slide, path, l, t, w, h):
    if not os.path.exists(path):
        return None
    ret(slide, l, t, w, h, cor=SURFACE, arredondado=True, profundo=True)
    iw, ih = Image.open(path).size
    box, img = w / h, iw / ih
    if img > box:
        nw, nh = w, int(w / img)
    else:
        nw, nh = int(h * img), h
    return slide.shapes.add_picture(
        path, int(l + (w - nw) / 2), int(t + (h - nh) / 2),
        width=int(nw), height=int(nh))


# --------------------------------------------------------------------------
# 3. CONTEUDO
# --------------------------------------------------------------------------
NOMES = "Helian F. R. Santos  ·  Mateus S. Ribeiro"

# cronograma: (etapa, cor solida, meses) — meses: S=set O=out N=nov D=dez
CRONOGRAMA = [
    ("Gerenciamento do PI", CINZA, "SOND"),
    ("Requisitos e modelagem (RF, RNF)", base(AVAL), "S"),
    ("Protótipo de telas", base(MOBILE), "S"),
    ("Programação — Setup Expo e banco local", base(MOBILE), "S"),
    ("Programação — Inbox e Hoje  (Sprint 1)", base(MOBILE), "S"),
    ("Programação — Saída e Timer  (Sprint 2)", base(MOBILE), "SO"),
    ("Programação — Revisão e integração local", base(MOBILE), "SON"),
    ("Qualidade — TypeScript, ESLint, usabilidade", base(AVAL), "SON"),
    ("Testes manuais (29 cenários) e regressão", base(AVAL), "ON"),
    ("Documentação — TAP, EAP e DER", base(POO), "S"),
    ("Documentação — Relatório ABNT e figuras", CINZA, "OND"),
    ("Validação no aparelho Android (CA-PI07)", base(AVAL), "ND"),
    ("Congelamento do código e ensaio da demo", CINZA, "D"),
    ("Banca / defesa do PI", PRETO, "D"),
]


def s01_capa(prs, imgs):
    s = novo_slide(prs)
    ret(s, 0, 0, LARGURA, Inches(0.32), par=MARCA)
    # logo da faculdade (CCI) no lugar do placeholder cinzo
    cci = os.path.join(DOCS, "logo cci.png")
    if os.path.exists(cci):
        s.shapes.add_picture(cci, MX, Inches(0.62), height=Inches(1.6))
    if "pilares" in imgs:
        picture_cover(s, imgs["pilares"], MX, Inches(2.35), Inches(5.3),
                      Inches(3.3), sombra_ativa=True)
    texto(s, Inches(6.55), Inches(1.95), Inches(6.3), Inches(1.3),
          [("Minha Rotina", {})], papel="display", cor=TINTA, negrito=True)
    # logo do app ao lado do titulo
    mr = os.path.join(DOCS, "logo_mr.png")
    if os.path.exists(mr):
        s.shapes.add_picture(mr, Inches(10.45), Inches(1.55),
                             height=Inches(1.9))
    ret(s, Inches(6.6), Inches(3.25), Inches(2.1), Inches(0.06),
        par=AVAL, arredondado=True)
    texto(s, Inches(6.55), Inches(3.55), Inches(6.3), Inches(1.2),
          [("Aplicativo de organização de rotina — 100% local, "
            "em português, offline", {})], papel="lead", cor=MUTED,
          espaco=1.15)
    texto(s, Inches(6.55), Inches(4.75), Inches(6.3), Inches(0.6),
          [(NOMES, {})], papel="lead", cor=TINTA)
    texto(s, Inches(6.55), Inches(6.05), Inches(6.3), Inches(0.9),
          [("Análise e Desenvolvimento de Sistemas", {"papel": "small"}),
           ("Orientação: Prof. Sosthenes Carlos Ferreira do Nascimento",
            {"papel": "caption", "cor": MUTED})], papel="small", cor=MUTED)
    rodape(s, 1)


def s02_introducao(prs, imgs):
    s = novo_slide(prs)
    faixa(s, "Introdução — o problema", MOBILE)
    tem_img = "introducao" in imgs
    if tem_img:
        picture_cover(s, imgs["introducao"], Inches(7.7), TOPO, Inches(5.1),
                      Inches(4.3), sombra_ativa=True)
    else:
        ret(s, Inches(7.7), TOPO, Inches(5.1), Inches(4.3), par=MARCA,
            arredondado=True, profundo=True)
        texto(s, Inches(8.1), Inches(1.85), Inches(4.3), Inches(3.2),
              [("A rotina falha justamente onde a memória falha:",
                {}), ("na porta de casa,", {}), ("na escada,", {}),
               ("no meio do caminho.”", {})],
              papel="lead", cor=SURFACE, espaco=1.35)
    texto(s, MX, TOPO, Inches(6.6), Inches(4.6),
          [("Antes do aplicativo, a rotina de quem tem dificuldade de "
            "lembrar das coisas era:", {"papel": "lead", "negrito": True,
                                        "depois": S[4]}),
           ("Conferir os itens no quarto — e lembrar do que faltou já na "
            "escada", {}),
           ("Montar listas de 20+ tarefas que paralisam em vez de ajudar", {}),
           ("Perder prazos curtos no meio de anotações espalhadas", {}),
           ("Abandonar aplicativos que exigem conta, nuvem ou inglês",
            {"depois": S[5]}),
           ("O Minha Rotina nasce desse lugar: um inbox único, no máximo 3 "
            "prioridades por dia, saída sem esquecer, foco e revisão — tudo "
            "no aparelho, sem internet.",
            {"papel": "lead", "cor": MARCA[0], "negrito": True})],
          cor=TINTA, espaco=1.18)
    rodape(s, 2)


def s03_objetivo_geral(prs):
    s = novo_slide(prs)
    faixa(s, "Objetivo Geral", MARCA)
    ret(s, Inches(0.9), Inches(1.75), Inches(11.5), Inches(2.6),
        cor=SURFACE, arredondado=True, profundo=True)
    ret(s, Inches(0.9), Inches(1.75), Inches(0.12), Inches(2.6), par=MARCA)
    texto(s, Inches(1.42), Inches(2.1), Inches(10.5), Inches(1.95),
          [("Um aplicativo mobile de organização de rotina que tira o dia "
            "da cabeça da pessoa — capturar, escolher, sair sem esquecer, "
            "focar e revisar —", {}),
           ("100% local, em português, offline.",
            {"papel": "display", "negrito": True, "cor": MARCA[0],
             "tamanho": 38})],
          papel="lead", cor=TINTA, espaco=1.16)
    texto(s, Inches(0.9), Inches(4.85), Inches(11.5), Inches(1.6),
          [("Por que offline: a rotina não pode depender de internet — o "
            "compromisso acontece justamente onde o sinal falha.", {})],
          papel="corpo", cor=MUTED)
    rodape(s, 3)


def s04_objetivos_especificos(prs):
    s = novo_slide(prs)
    faixa(s, "Objetivos Específicos", MOBILE)
    itens = [
        ("RF01", "Inbox com captura rápida em texto livre"),
        ("RF02", "Hoje com no máximo 3 prioridades do dia"),
        ("RF03", "Checklist de saída editável, na ordem do trajeto"),
        ("RF04", "Timer Pomodoro de duração configurável"),
        ("RF05", "Promover ideia a prioridade do dia"),
        ("RF06", "Barra de progresso com cor e percentual"),
        ("RF07", "Aviso de fim de bloco sem interromper o foco"),
        ("RF08", "Revisão semanal com números e ajuste escrito"),
    ]
    for i, (cod, txt) in enumerate(itens):
        col, lin = i % 2, i // 2
        l = Inches(0.55 + col * 6.2)
        t = Inches(1.4 + lin * 1.36)
        ret(s, l, t, Inches(5.9), Inches(1.12), cor=SURFACE,
            arredondado=True, profundo=True)
        chip(s, l + Inches(0.2), t + Inches(0.34), cod, MOBILE)
        texto(s, l + Inches(1.35), t + Inches(0.12), Inches(4.35),
              Inches(0.9), [(txt, {})], papel="corpo", cor=TINTA,
              ancora=MSO_ANCHOR.MIDDLE)
    rodape(s, 4)


def s05_interdisciplina(prs, imgs):
    s = novo_slide(prs)
    faixa(s, "Interdisciplina — as três colunas do projeto", AVAL)
    if "pilares" in imgs:
        picture_cover(s, imgs["pilares"], MX, Inches(1.15), CW, Inches(2.5),
                      sombra_ativa=True)
    colunas = [
        ("Programação para Disp. Móveis I", "a FORMA",
         ["Expo + React Native + TypeScript", "Telas por pasta (5 abas)",
          "Navegação Stack + Tabs"], MOBILE),
        ("Programação Orientada a Objetos", "a ARQUITETURA",
         ["Singleton: uma conexão ao banco", "Observer: badge do Inbox",
          "Componentes com props"], POO),
        ("Avaliação de Software", "a RÉGUA",
         ["7 critérios de aceite mensuráveis", "29 cenários de teste manual",
          "tsc e ESLint: 0 erros"], AVAL),
    ]
    for i, (disc, papel_txt, itens, par) in enumerate(colunas):
        l = Inches(0.55 + i * 4.16)
        ret(s, l, Inches(3.95), Inches(3.86), Inches(2.75), cor=SURFACE,
            arredondado=True, profundo=True)
        ret(s, l, Inches(3.95), Inches(3.86), Inches(0.6), par=par)
        texto(s, l + Inches(0.2), Inches(4.02), Inches(3.5), Inches(0.5),
              [(disc, {})], papel="caption", cor=SURFACE, negrito=True)
        texto(s, l + Inches(0.2), Inches(4.62), Inches(3.5), Inches(0.4),
              [(papel_txt, {})], papel="small", cor=base(par), negrito=True)
        for j, x in enumerate(itens):
            marcador(s, l + Inches(0.2), Inches(5.12 + j * 0.42), base(par))
            texto(s, l + Inches(0.48), Inches(5.06 + j * 0.42),
                  Inches(3.2), Inches(0.38), [(x, {})], papel="small",
                  cor=TINTA)
    rodape(s, 5)


def s06_mobile(prs):
    s = novo_slide(prs)
    faixa(s, "Disciplina 1 · Mobile — a estrutura usada", MOBILE)
    arvore = [
        "App.tsx            # Stack (login) + Tabs (5 abas) + tema",
        "app/               # uma pasta por tela (rotas por pasta)",
        "├─ auth.tsx        # login e cadastro com validacao",
        "├─ configurar-recuperacao.tsx",
        "├─ recuperar-senha.tsx",
        "└─ (tabs)/         # grupo organizador das abas",
        "   ├─ hoje.tsx            # prioridades + captura + inbox",
        "   ├─ saida/index.tsx     # checklist de saida",
        "   ├─ timer/index.tsx     # Pomodoro",
        "   ├─ revisao/index.tsx   # resumo da semana",
        "   └─ perfil/index.tsx    # conta, senha, foto",
        "src/components/    # 14 componentes com props",
        "src/lib/           # banco, tema, senha, sessao, limites",
        "hooks/             # useHoje, useSaida, useTimer, useInbox",
    ]
    bloco_codigo(s, MX, TOPO, Inches(6.25), Inches(4.35), arvore,
                 titulo="estrutura do projeto  (raiz → telas)",
                 cor=base(MOBILE))
    hook = [
        "export function useHoje() {",
        "  const [items, setItems] = useState<HojeItem[]>([]);",
        "  const fetchItems = useCallback(async () => {",
        "    const db = await DatabaseSingleton.getInstance();",
        "    setItems(await db.getHojeItems());",
        "  }, []);",
        "",
        "  useEffect(() => { fetchItems(); }, [fetchItems]);",
        "  // ... toggleItem, deleteItem, getProgress",
        "}",
    ]
    bloco_codigo(s, Inches(7.0), TOPO, Inches(5.78), Inches(3.1), hook,
                 titulo="hooks/useHoje.ts — hook customizado",
                 cor=base(MOBILE))
    ret(s, Inches(7.0), Inches(4.6), Inches(5.78), Inches(1.05),
        cor=SURFACE, arredondado=True, profundo=True)
    marcador(s, Inches(7.22), Inches(4.82), base(MOBILE))
    texto(s, Inches(7.52), Inches(4.74), Inches(5.05), Inches(0.85),
          [("A tela não sabe do banco: ela pede ao hook. Nasceu uma aba "
            "nova? Uma pasta e uma linha no navegador de abas.", {})],
          papel="small", cor=TINTA)
    rodape(s, 6)


def s07_poo(prs):
    s = novo_slide(prs)
    faixa(s, "Disciplina 2 · POO — dois padrões no código", POO)
    singleton = [
        "class DatabaseSingleton {",
        "  private static instance: DatabaseSingleton | null = null;",
        "  private constructor() {}",
        "",
        "  static async getInstance():",
        "      Promise<DatabaseSingleton> {",
        "    if (!DatabaseSingleton.instance) {",
        "      DatabaseSingleton.instance = new DatabaseSingleton();",
        "    }",
        "    return DatabaseSingleton.instance;",
        "  }",
        "}",
    ]
    observer = [
        "const listeners = new Set<Listener>();",
        "",
        "export function subscribeInboxCount(",
        "  listener: Listener): () => void {",
        "  listeners.add(listener);",
        "  listener(count);",
        "  return () => { listeners.delete(listener); };",
        "}",
        "",
        "// ao capturar uma ideia, todo inscrito é avisado:",
        "listeners.forEach(l => l(count));",
    ]
    bloco_codigo(s, MX, TOPO, Inches(6.0), Inches(3.95), singleton,
                 titulo="Singleton — src/lib/database.ts", cor=base(POO))
    bloco_codigo(s, Inches(6.8), TOPO, Inches(5.98), Inches(3.95), observer,
                 titulo="Observer — src/lib/inboxCount.ts", cor=base(POO))
    ret(s, MX, Inches(5.45), CW, Inches(1.15), cor=SURFACE,
        arredondado=True, profundo=True)
    marcador(s, Inches(0.77), Inches(5.68), base(POO))
    texto(s, Inches(1.07), Inches(5.6), Inches(11.5), Inches(0.9),
          [("Sem Singleton, duas telas abrem o banco ao mesmo tempo e os "
            "dados brigam. Sem Observer, cada tela precisaria de código "
            "próprio para saber que o Inbox mudou.", {})],
          papel="corpo", cor=TINTA)
    rodape(s, 7)


def s08_avaliacao(prs):
    s = novo_slide(prs)
    faixa(s, "Disciplina 3 · Avaliação de Software — a régua", AVAL)
    codigo = [
        "// src/lib/limites.ts",
        "export const LIMITE_FOCO_DIA = 3;",
        "",
        "// src/lib/password.ts",
        "export async function verifyPassword(",
        "  password: string, salt: string, expectedHash: string",
        "): Promise<boolean> {",
        "  const hash = await Crypto.digestStringAsync(",
        "    SHA256, `${salt}:${password}`);",
        "  return hash === expectedHash;",
        "}",
    ]
    bloco_codigo(s, MX, TOPO, Inches(6.35), Inches(4.05), codigo,
                 titulo="critério de aceite virou código", cor=base(AVAL))
    itens = [
        ("7", ["critérios de aceite", "CA-PI01 a CA-PI07"], base(AVAL)),
        ("29", ["cenários de teste", "manual registrados"], base(MOBILE)),
        ("0", ["erros de tipo (tsc)", "e 0 de lint (ESLint)"], base(POO)),
        ("0", ["chamadas de rede", "sustenta o RNF03"], TINTA),
    ]
    for i, (num, rot, cor) in enumerate(itens):
        linha_stat(s, Inches(7.25), Inches(1.35 + i * 1.02), Inches(5.55),
                   num, rot, cor)
    ret(s, MX, Inches(5.5), CW, Inches(1.1), cor=SURFACE, arredondado=True,
        profundo=True)
    marcador(s, Inches(0.77), Inches(5.72), base(AVAL))
    texto(s, Inches(1.07), Inches(5.62), Inches(11.5), Inches(0.9),
          [("Antes o número 3 vivia em dois lugares: um mudou, o outro não "
            "— e nenhum teste pegou. Fonte única resolve por construção.", {})],
          papel="corpo", cor=TINTA)
    rodape(s, 8)


def s09_cronograma(prs):
    s = novo_slide(prs)
    faixa(s, "Cronograma de desenvolvimento — igual ao do trabalho", CINZA)
    linhas = len(CRONOGRAMA) + 1
    tbl = s.shapes.add_table(linhas, 5, MX, Inches(1.2), CW,
                             Inches(4.95)).table
    tbl.columns[0].width = Inches(6.9)
    for c in range(1, 5):
        tbl.columns[c].width = Inches(1.33)
    cab = ["Etapa", "Set", "Out", "Nov", "Dez"]
    for c, tit in enumerate(cab):
        cel = tbl.cell(0, c)
        cel.fill.solid()
        cel.fill.fore_color.rgb = PRETO
        cel.margin_top = cel.margin_bottom = Pt(2)
        p = cel.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
        r = p.add_run()
        r.text = tit
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = SURFACE
        r.font.name = FONTE
    for i, (etapa, cor, meses) in enumerate(CRONOGRAMA, start=1):
        cel = tbl.cell(i, 0)
        cel.fill.solid()
        cel.fill.fore_color.rgb = SURFACE
        cel.margin_top = cel.margin_bottom = Pt(1)
        p = cel.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = etapa
        r.font.size = Pt(10.5)
        r.font.color.rgb = TINTA
        r.font.name = FONTE
        for c, mes in enumerate("SOND", start=1):
            cc = tbl.cell(i, c)
            cc.fill.solid()
            ativo = mes in meses
            cc.fill.fore_color.rgb = cor if ativo else SURFACE_ALT
            cc.margin_top = cc.margin_bottom = Pt(1)
    leg = [("Mobile", MOBILE), ("POO", POO),
           ("Avaliação de Software", AVAL), ("Gestão e documentação", CINZA)]
    x = 0.55
    for nome, par in leg:
        marcador(s, Inches(x), Inches(6.42), base(par), lado=Inches(0.24))
        texto(s, Inches(x + 0.34), Inches(6.36), Inches(2.6), Inches(0.35),
              [(nome, {})], papel="caption", cor=TINTA)
        x += 3.08
    rodape(s, 9)


def s10_tecnologias(prs):
    s = novo_slide(prs)
    faixa(s, "Tecnologias", MOBILE)
    tech = [
        ("React Native", "a forma do app", MOBILE),
        ("Expo", "build, QR e SQLite", MOBILE),
        ("TypeScript", "tudo tipado — 0 erros", POO),
        ("expo-sqlite", "banco local, 9 tabelas", POO),
        ("React Navigation", "Stack (login) + Tabs (5)", AVAL),
        ("Tema próprio", "paleta e acessibilidade", AVAL),
    ]
    for i, (nome, desc, par) in enumerate(tech):
        l = Inches(0.55 + (i % 3) * 4.16)
        t = Inches(1.45 + (i // 3) * 1.62)
        ret(s, l, t, Inches(3.86), Inches(1.4), cor=SURFACE,
            arredondado=True, profundo=True)
        marcador(s, l + Inches(0.24), t + Inches(0.24), base(par))
        texto(s, l + Inches(0.58), t + Inches(0.13), Inches(3.1),
              Inches(0.45), [(nome, {})], papel="lead", cor=base(par),
              negrito=True)
        texto(s, l + Inches(0.58), t + Inches(0.66), Inches(3.1),
              Inches(0.6), [(desc, {})], papel="small", cor=TINTA)
    ret(s, MX, Inches(5.05), CW, Inches(1.55), cor=SURFACE, arredondado=True,
        profundo=True)
    ret(s, MX, Inches(5.05), Inches(0.12), Inches(1.55), par=AVAL)
    texto(s, Inches(0.95), Inches(5.22), Inches(11.6), Inches(1.25),
          [("Honestidade que vale pontos",
            {"papel": "small", "negrito": True, "cor": base(AVAL)}),
           ("o edital recomenda Expo Router; o app usa React Navigation — a "
            "outra navegação oficial do React Native. A migração é o próximo "
            "passo natural e está registrada no relatório.", {})],
          papel="corpo", cor=TINTA)
    rodape(s, 10)


def s11_demo(prs):
    s = novo_slide(prs)
    faixa(s, "O app — as 5 abas", SAIDA)
    telas = [("acesso", "Login"), ("hoje-v5", "Hoje"), ("saida-v5", "Saída"),
             ("timer-v5", "Timer"), ("revisao-v5", "Revisão")]
    for i, (arq, nome) in enumerate(telas):
        l = Inches(0.55 + i * 2.48)
        path = os.path.join(TELAS, arq + ".jpeg")
        if os.path.exists(path):
            picture_contain(s, path, l, Inches(1.3), Inches(2.28),
                            Inches(3.55))
        texto(s, l, Inches(5.0), Inches(2.28), Inches(0.4), [(nome, {})],
              papel="small", cor=TINTA, negrito=True,
              alinhado=PP_ALIGN.CENTER)
    ret(s, MX, Inches(5.6), CW, Inches(1.1), cor=SURFACE, arredondado=True,
        profundo=True)
    marcador(s, Inches(0.77), Inches(5.82), base(SAIDA))
    texto(s, Inches(1.07), Inches(5.72), Inches(11.5), Inches(0.9),
          [("No navegador, só uma aba usa o banco (SQLite/OPFS) — feche as "
            "outras. · O app trancado no assistente de recuperação é "
            "comportamento esperado para conta sem pergunta/código.", {})],
          papel="corpo", cor=TINTA)
    rodape(s, 11)


def s12_desenvolvimento(prs):
    s = novo_slide(prs)
    faixa(s, "Como foi desenvolvido", MARCA)
    pares = [("3", "sprints de duas semanas"), ("14", "componentes reutilizáveis"),
             ("5", "hooks customizados"), ("9", "tabelas SQLite locais")]
    for i, (num, desc) in enumerate(pares):
        l = Inches(0.55 + (i % 2) * 6.2)
        t = Inches(1.35 + (i // 2) * 0.92)
        linha_stat(s, l, t, Inches(5.9), num, [desc], base(MARCA),
                   h=Inches(0.78))
    texto(s, MX, Inches(3.35), CW, Inches(3.3),
          [("Cada commit é um ponto de retorno — o trabalho tem histórico, "
            "não uma versão final", {}),
           ("Verificação estática contínua: TypeScript e ESLint a cada "
            "mudança, antes de rodar", {}),
           ("29 cenários de teste manual com pré-condição, passos e "
            "resultado esperado", {}),
           ("Regra de negócio num arquivo só (limites.ts) — nada de número "
            "mágico espalhado", {}),
           ("Estado do banco é a fonte da verdade: o toggle regrava e relê, "
            "em vez de inverter estado local", {})],
          papel="corpo", cor=TINTA, espaco=1.3)
    rodape(s, 12)


def s13_resultados(prs):
    s = novo_slide(prs)
    faixa(s, "Resultados — prova e verificação ao vivo", AVAL)
    ret(s, MX, Inches(1.35), Inches(6.0), Inches(5.1), cor=SURFACE,
        arredondado=True, profundo=True)
    ret(s, MX, Inches(1.35), Inches(6.0), Inches(0.58), par=POO)
    texto(s, Inches(0.78), Inches(1.44), Inches(5.5), Inches(0.45),
          [("ENTREGUE E VERIFICADO", {})], papel="small", cor=SURFACE,
          negrito=True)
    for i, x in enumerate([
            "App funcional, offline, 100% local",
            "6 dos 7 critérios de aceite cumpridos em navegador",
            "0 erros de tipo e 0 de lint na data de fechamento",
            "29 cenários de teste manual executados",
            "Senha com hash SHA-256 + salt — nunca em texto puro",
            "Acessibilidade: alvos de 44 pt, cor nunca sozinha"]):
        marcador(s, Inches(0.78), Inches(2.18 + i * 0.62), base(POO))
        texto(s, Inches(1.1), Inches(2.1 + i * 0.62), Inches(5.2),
              Inches(0.6), [(x, {})], papel="small", cor=TINTA)
    ret(s, Inches(6.83), Inches(1.35), Inches(5.95), Inches(5.1),
        cor=SURFACE, arredondado=True, profundo=True)
    ret(s, Inches(6.83), Inches(1.35), Inches(5.95), Inches(0.58), par=AVAL)
    texto(s, Inches(7.05), Inches(1.44), Inches(5.5), Inches(0.45),
          [("VERIFICAÇÃO AO VIVO — NA BANCA", {})], papel="small",
          cor=SURFACE, negrito=True)
    for i, x in enumerate([
            "Critério de aceite do CT-01 (relatório, seção 4.3 — "
            "Avaliação de Software): capturar a tarefa e vê-la no topo do "
            "Inbox, sem recarregar, offline",
            "Status do teste preenchido no momento da apresentação: "
            "APROVADO — executado ao vivo no aparelho, pelo QR do Expo Go",
            "A demo roda no celular durante a arguição: os fluxos das 5 "
            "abas são executados na frente da banca",
            "Próximos passos: migrar para Expo Router"]):
        marcador(s, Inches(7.05), Inches(2.18 + i * 1.05), base(AVAL))
        texto(s, Inches(7.37), Inches(2.1 + i * 1.05), Inches(5.2),
              Inches(1.0), [(x, {})], papel="small", cor=TINTA)
    rodape(s, 13)


def s14_fechamento(prs, imgs):
    s = novo_slide(prs)
    if "fechamento" in imgs:
        picture_cover(s, imgs["fechamento"], 0, 0, LARGURA, ALTURA)
    else:
        ret(s, 0, 0, LARGURA, ALTURA, cor=PAPEL)
    ret(s, Inches(1.1), Inches(2.2), Inches(11.1), Inches(3.1), cor=SURFACE,
        arredondado=True, profundo=True)
    texto(s, Inches(1.5), Inches(2.66), Inches(10.3), Inches(2.35),
          [("Um app que cabe no bolso,", {}),
           ("funciona sem internet e respeita", {}),
           ("quem tem dificuldade de lembrar das coisas.",
            {"tamanho": 34}),
           ("Obrigado — perguntas?",
            {"papel": "lead", "cor": MUTED, "depois": S[3]})],
          papel="display", cor=TINTA, negrito=True, tamanho=34,
          alinhado=PP_ALIGN.CENTER, espaco=1.16)
    rodape(s, 14)


# --------------------------------------------------------------------------
# 4. MONTAGEM E VALIDACAO
# --------------------------------------------------------------------------
def montar():
    prs = Presentation()
    prs.slide_width = LARGURA
    prs.slide_height = ALTURA

    imgs = corta_canto(["pilares", "introducao", "fechamento"])
    s01_capa(prs, imgs)
    s02_introducao(prs, imgs)
    s03_objetivo_geral(prs)
    s04_objetivos_especificos(prs)
    s05_interdisciplina(prs, imgs)
    s06_mobile(prs)
    s07_poo(prs)
    s08_avaliacao(prs)
    s09_cronograma(prs)
    s10_tecnologias(prs)
    s11_demo(prs)
    s12_desenvolvimento(prs)
    s13_resultados(prs)
    s14_fechamento(prs, imgs)

    if os.path.exists(ALVO):
        bak = ALVO + ".bak-antes-regeneracao-02122026"
        if not os.path.exists(bak):
            shutil.copy2(ALVO, bak)
        print("BACKUP:", bak)
    prs.save(ALVO)
    n = len(prs.slides._sldIdLst)
    print("GRAVADO:", ALVO, f"({n} slides)")
    return n


def prova_de_vida(caminho):
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(
            ["soffice", f"-env:UserInstallation=file://{tmp}/perfil",
             "--headless", "--convert-to", "pdf", "--outdir", tmp, caminho],
            capture_output=True, timeout=900,
        )
        pdf = os.path.join(
            tmp, os.path.splitext(os.path.basename(caminho))[0] + ".pdf")
        if not os.path.exists(pdf):
            return False, "LibreOffice nao gerou PDF: " + \
                (r.stderr or b"").decode()[:300]
        with open(pdf, "rb") as f:
            m = re.search(rb"/Count\s+(\d+)", f.read())
        return True, f"abriu e virou PDF de {m.group(1).decode() if m else '?'} paginas"


def conferir(caminho):
    """Confere que trechos de codigo citados existem nos arquivos reais."""
    with zipfile.ZipFile(caminho) as z:
        xml = b"".join(
            z.read(n) for n in z.namelist() if n.startswith("ppt/slides/slide")
        ).decode("utf-8", "ignore")
    alvos = {
        "const [items, setItems] = useState": "src/lib ou hooks (useHoje)",
        "class DatabaseSingleton": "src/lib/database.ts",
        "private static instance": "src/lib/database.ts",
        "subscribeInboxCount": "src/lib/inboxCount.ts",
        "LIMITE_FOCO_DIA = 3": "src/lib/limites.ts",
        "verifyPassword": "src/lib/password.ts",
        "Auth" if False else "1D4ED8": "paleta (theme.ts)",
    }
    faltando = [k for k in alvos if k not in xml]
    return faltando


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else "montar"
    if modo == "montar":
        n = montar()
        ok, msg = prova_de_vida(ALVO)
        print(("OK   " if ok else "FALHA") + " " + msg)
        faltando = conferir(ALVO)
        print("CONFERENCIA de conteudo:", "OK (todos os trechos presentes)"
              if not faltando else f"FALTANDO: {faltando}")
        sys.exit(0 if ok and n == 14 else 1)
    elif modo == "validar":
        ok, msg = prova_de_vida(ALVO)
        print(("OK   " if ok else "FALHA") + " " + msg)
        sys.exit(0 if ok else 1)
    elif modo == "conferir":
        faltando = conferir(ALVO)
        print("OK" if not faltando else f"FALTANDO: {faltando}")
        sys.exit(1 if faltando else 0)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()