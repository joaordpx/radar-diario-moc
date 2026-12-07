"""PDF → páginas com linhas de texto, usando pdfplumber (para comparação com o PyMuPDF).

O pdfplumber trabalha no nível de caracteres (cada um com x0, top, fontname, size) e agrupa
em palavras com ``extract_words``. O ``extract_text_lines`` dele agrupa por altura na página
INTEIRA e mistura colunas ("EXTRATO 264/2026 momento oportuno..." juntava a coluna 1 com a 3).
Por isso montamos as linhas nós mesmos: palavras na mesma altura (±``TOLERANCIA_Y``) e com
distância horizontal <= ``VAO_MAXIMO_PALAVRAS`` formam uma linha. As calhas entre colunas têm
~12-15 pt; o espaço entre palavras, mesmo em texto justificado, fica abaixo de ~5 pt.

O resultado usa a mesma ``Linha`` do PyMuPDF, para passar pelo mesmo pipeline.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pdfplumber

from radar.extracao.modelos import Linha, Pagina

TOLERANCIA_Y = 2.0  # pt
VAO_MAXIMO_PALAVRAS = 7.0  # pt


def _negrito(fontname: str) -> bool:
    return "bold" in fontname.lower()


def _montar_linha(pagina: int, palavras: list[dict[str, Any]]) -> Linha:
    return Linha(
        pagina=pagina,
        x0=min(float(p["x0"]) for p in palavras),
        y0=min(float(p["top"]) for p in palavras),
        x1=max(float(p["x1"]) for p in palavras),
        y1=max(float(p["bottom"]) for p in palavras),
        texto=" ".join(str(p["text"]) for p in palavras),
        negrito=all(_negrito(str(p["fontname"])) for p in palavras),
        tamanho=max(float(p["size"]) for p in palavras),
    )


def agrupar_em_linhas(pagina: int, palavras: list[dict[str, Any]]) -> list[Linha]:
    """Agrupa palavras em linhas sem atravessar calhas entre colunas."""
    ordenadas = sorted(palavras, key=lambda p: (float(p["top"]), float(p["x0"])))
    # 1. fileiras: palavras com o mesmo "top" (dentro da tolerância)
    fileiras: list[list[dict[str, Any]]] = []
    for palavra in ordenadas:
        if fileiras and abs(float(palavra["top"]) - float(fileiras[-1][0]["top"])) <= TOLERANCIA_Y:
            fileiras[-1].append(palavra)
        else:
            fileiras.append([palavra])
    # 2. em cada fileira, quebra onde o vão entre palavras é grande (calha)
    linhas: list[Linha] = []
    for fileira in fileiras:
        fileira.sort(key=lambda p: float(p["x0"]))
        atual = [fileira[0]]
        for palavra in fileira[1:]:
            if float(palavra["x0"]) - float(atual[-1]["x1"]) > VAO_MAXIMO_PALAVRAS:
                linhas.append(_montar_linha(pagina, atual))
                atual = []
            atual.append(palavra)
        linhas.append(_montar_linha(pagina, atual))
    return linhas


def ler_pdf(caminho: Path) -> list[Pagina]:
    paginas: list[Pagina] = []
    with pdfplumber.open(caminho) as pdf:
        for indice, page in enumerate(pdf.pages):
            numero = indice + 1
            palavras = page.extract_words(extra_attrs=["fontname", "size"])
            paginas.append(
                Pagina(
                    numero,
                    float(page.width),
                    float(page.height),
                    agrupar_em_linhas(numero, palavras),
                )
            )
    return paginas
