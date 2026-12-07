"""PDF → páginas com linhas de texto, usando PyMuPDF.

``page.get_text("dict")`` devolve a hierarquia bloco → linha → span:
- *bloco*: um parágrafo (ou imagem, ``type == 1``) segundo a heurística do PyMuPDF;
- *linha*: texto na mesma linha de base;
- *span*: trecho com a mesma fonte, tamanho e flags (bit 16 = negrito, 2 = itálico).

Usamos a LINHA como unidade, porque os blocos do PyMuPDF às vezes juntam células de tabela
de colunas diferentes. Cada linha herda: bbox, texto, negrito (todos os spans com conteúdo são
negrito) e o maior tamanho de fonte.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pymupdf

from radar.extracao.modelos import Linha, Pagina

_FLAG_NEGRITO = 16


def _span_negrito(span: dict[str, Any]) -> bool:
    return bool(span["flags"] & _FLAG_NEGRITO) or "bold" in str(span["font"]).lower()


def _linha(numero_pagina: int, linha: dict[str, Any]) -> Linha | None:
    spans = [s for s in linha["spans"] if str(s["text"]).strip()]
    if not spans:
        return None
    texto = " ".join("".join(str(s["text"]) for s in linha["spans"]).split())
    x0, y0, x1, y1 = (float(v) for v in linha["bbox"])
    return Linha(
        pagina=numero_pagina,
        x0=x0,
        y0=y0,
        x1=x1,
        y1=y1,
        texto=texto,
        negrito=all(_span_negrito(s) for s in spans),
        tamanho=max(float(s["size"]) for s in spans),
    )


def ler_pdf(caminho: Path) -> list[Pagina]:
    paginas: list[Pagina] = []
    with pymupdf.open(caminho) as doc:
        for indice, page in enumerate(doc):
            numero = indice + 1
            pagina = Pagina(numero, float(page.rect.width), float(page.rect.height))
            dados = page.get_text("dict")
            for bloco in dados["blocks"]:
                if bloco.get("type") != 0:  # 1 = imagem
                    continue
                for bruta in bloco["lines"]:
                    linha = _linha(numero, bruta)
                    if linha is not None:
                        pagina.linhas.append(linha)
            paginas.append(pagina)
    return paginas
