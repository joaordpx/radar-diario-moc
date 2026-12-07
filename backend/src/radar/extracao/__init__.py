"""Extração: PDF → linhas de texto em ordem de leitura, sem cabeçalhos e rodapés."""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from radar.extracao.cabecalho import remover_cabecalhos
from radar.extracao.colunas import ordenar_leitura
from radar.extracao.leitor_pymupdf import ler_pdf
from radar.extracao.modelos import Linha, Pagina
from radar.extracao.qualidade import taxa_suspeita

# Página com 5% ou mais de palavras suspeitas é ilegível (limiar escolhido pela distribuição
# real, que é bimodal: ver docs/viabilidade.md).
LIMIAR_ILEGIVEL = 0.05

_NUMERO_EDICAO = re.compile(r"ANO\s+\d+\s*-?\s*N[º°o]\.?\s*(\d{3,5})", re.IGNORECASE)


@dataclass(slots=True)
class Extracao:
    paginas: list[Pagina]
    linhas_removidas: int
    segundos: float
    numero: int | None = None
    paginas_ilegiveis: list[int] = field(default_factory=list)

    @property
    def linhas(self) -> list[Linha]:
        return [linha for pagina in self.paginas for linha in pagina.linhas]

    def texto(self) -> str:
        return "\n".join(linha.texto for linha in self.linhas)


def eh_titulo_candidato(linha: Linha) -> bool:
    """Linha em negrito e caixa alta: candidata a (parte de) título de ato."""
    return linha.negrito and linha.caixa_alta


Leitor = Callable[[Path], list[Pagina]]


def numero_edicao(paginas: list[Pagina]) -> int | None:
    """Nº da edição impresso no cabeçalho ("ANO 14 - Nº 3191"), lido antes da limpeza."""
    for pagina in paginas[:2]:
        topo = " ".join(linha.texto for linha in pagina.linhas if linha.y1 <= pagina.altura * 0.2)
        m = _NUMERO_EDICAO.search(topo)
        if m is not None:
            return int(m.group(1))
    return None


def pagina_ilegivel(pagina: Pagina) -> bool:
    """Sem texto (imagem escaneada) ou com texto mal decodificado (fonte sem Unicode)."""
    texto = " ".join(linha.texto for linha in pagina.linhas)
    if not any(c.isalpha() for c in texto):
        return True
    return taxa_suspeita(texto) >= LIMIAR_ILEGIVEL


def extrair(caminho: Path, leitor: Leitor = ler_pdf) -> Extracao:
    """PDF → linhas limpas e em ordem de leitura. ``leitor`` padrão: PyMuPDF."""
    inicio = time.perf_counter()
    brutas = leitor(caminho)
    paginas, removidas = remover_cabecalhos(brutas)
    ordenadas = [Pagina(p.numero, p.largura, p.altura, ordenar_leitura(p.linhas)) for p in paginas]
    return Extracao(
        ordenadas,
        removidas,
        time.perf_counter() - inicio,
        numero=numero_edicao(brutas),
        paginas_ilegiveis=[p.numero for p in ordenadas if pagina_ilegivel(p)],
    )
