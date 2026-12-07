"""Extração: PDF → linhas de texto em ordem de leitura, sem cabeçalhos e rodapés."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from radar.extracao.cabecalho import remover_cabecalhos
from radar.extracao.colunas import ordenar_leitura
from radar.extracao.leitor_pymupdf import ler_pdf
from radar.extracao.modelos import Linha, Pagina


@dataclass(slots=True)
class Extracao:
    paginas: list[Pagina]
    linhas_removidas: int
    segundos: float

    @property
    def linhas(self) -> list[Linha]:
        return [linha for pagina in self.paginas for linha in pagina.linhas]

    def texto(self) -> str:
        return "\n".join(linha.texto for linha in self.linhas)


def eh_titulo_candidato(linha: Linha) -> bool:
    """Linha em negrito e caixa alta: candidata a (parte de) título de ato."""
    return linha.negrito and linha.caixa_alta


Leitor = Callable[[Path], list[Pagina]]


def extrair(caminho: Path, leitor: Leitor = ler_pdf) -> Extracao:
    """PDF → linhas limpas e em ordem de leitura. ``leitor`` padrão: PyMuPDF."""
    inicio = time.perf_counter()
    paginas, removidas = remover_cabecalhos(leitor(caminho))
    ordenadas = [Pagina(p.numero, p.largura, p.altura, ordenar_leitura(p.linhas)) for p in paginas]
    return Extracao(ordenadas, removidas, time.perf_counter() - inicio)
