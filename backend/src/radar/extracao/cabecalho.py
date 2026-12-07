"""Remoção de cabeçalhos e rodapés repetidos.

Ideia: um cabeçalho é um texto que se repete em várias páginas, sempre na MESMA altura, na
faixa de cima (ou de baixo) da página. Normalizamos o texto (dígitos → ``#``, espaços
colapsados) para que "Nº 3191"/"Nº 3192" e números de página contem como o mesmo texto.

A posição importa: "PREFEITURA MUNICIPAL DE MONTES CLAROS" aparece no topo de várias páginas,
mas em alturas diferentes, porque é o início de um ato — e não pode ser removido.

Regras:
1. Assinatura = (texto normalizado, y) que aparece na faixa superior (ou inferior) em pelo
   menos metade das páginas (mínimo 2), com y variando no máximo ``TOLERANCIA_Y``.
2. Remove toda linha da faixa que bate com uma assinatura.
3. Na faixa superior, remove também linhas que são só um número (número da página) e linhas
   com o padrão conhecido do cabeçalho do diário — isso cobre edições de 1 página e a
   página 1, onde o cabeçalho aparece mais abaixo, sob o logotipo.
"""

from __future__ import annotations

import math
import re
from collections import defaultdict

from radar.extracao.modelos import Linha, Pagina

# Faixas (fração da altura) onde procuramos textos repetidos. São estreitas de propósito:
# no diário o cabeçalho termina em y≈70 e o corpo começa em y≈89 (página de 1077 pt). Com
# faixas largas, títulos de atos que começam na mesma altura em páginas diferentes eram
# confundidos com cabeçalho (achado no teste com a edição de 05/12/2026).
FAIXA_SUPERIOR = 0.075
FAIXA_INFERIOR = 0.94
# Faixa maior, só para o padrão conhecido do cabeçalho (na página 1 ele fica sob o logotipo).
FAIXA_PADRAO = 0.20
TOLERANCIA_Y = 4.0  # pt

_PADRAO_CABECALHO_DIARIO = re.compile(
    r"DI[AÁ]RIO\s+OFICIAL\s+ELETR[OÔ]NICO\s*\|\s*MONTES\s+CLAROS", re.IGNORECASE
)

Assinaturas = dict[str, list[float]]  # texto normalizado → alturas (y0) em que se repete


def normalizar(texto: str) -> str:
    return " ".join(re.sub(r"\d+", "#", texto).split()).casefold()


def _na_faixa_superior(linha: Linha, pagina: Pagina) -> bool:
    return linha.y1 <= pagina.altura * FAIXA_SUPERIOR


def _na_faixa_inferior(linha: Linha, pagina: Pagina) -> bool:
    return linha.y0 >= pagina.altura * FAIXA_INFERIOR


def _nas_faixas(linha: Linha, pagina: Pagina) -> bool:
    return _na_faixa_superior(linha, pagina) or _na_faixa_inferior(linha, pagina)


def encontrar_assinaturas(paginas: list[Pagina]) -> Assinaturas:
    minimo = max(2, math.ceil(len(paginas) / 2))
    # texto → lista de (página, y0)
    ocorrencias: dict[str, list[tuple[int, float]]] = defaultdict(list)
    for pagina in paginas:
        for linha in pagina.linhas:
            if _nas_faixas(linha, pagina):
                ocorrencias[normalizar(linha.texto)].append((pagina.numero, linha.y0))

    assinaturas: Assinaturas = {}
    for texto, lista in ocorrencias.items():
        alturas: list[float] = []
        for _, y in lista:
            paginas_perto = {p for p, y2 in lista if abs(y2 - y) <= TOLERANCIA_Y}
            if len(paginas_perto) >= minimo:
                alturas.append(y)
        if alturas:
            assinaturas[texto] = alturas
    return assinaturas


def eh_cabecalho_ou_rodape(linha: Linha, pagina: Pagina, assinaturas: Assinaturas) -> bool:
    alturas = assinaturas.get(normalizar(linha.texto), [])
    if _nas_faixas(linha, pagina) and any(abs(linha.y0 - y) <= TOLERANCIA_Y for y in alturas):
        return True
    if _na_faixa_superior(linha, pagina) and linha.texto.strip().isdigit():
        return True  # número da página
    return linha.y1 <= pagina.altura * FAIXA_PADRAO and bool(
        _PADRAO_CABECALHO_DIARIO.search(linha.texto)
    )


def remover_cabecalhos(paginas: list[Pagina]) -> tuple[list[Pagina], int]:
    """Devolve novas páginas sem cabeçalhos/rodapés e quantas linhas foram removidas."""
    assinaturas = encontrar_assinaturas(paginas)
    removidas = 0
    resultado: list[Pagina] = []
    for pagina in paginas:
        mantidas = [
            linha
            for linha in pagina.linhas
            if not eh_cabecalho_ou_rodape(linha, pagina, assinaturas)
        ]
        removidas += len(pagina.linhas) - len(mantidas)
        resultado.append(Pagina(pagina.numero, pagina.largura, pagina.altura, mantidas))
    return resultado, removidas
