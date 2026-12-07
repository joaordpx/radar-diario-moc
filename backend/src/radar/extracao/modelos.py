"""Estruturas da extração: linhas de texto com coordenadas, agrupadas por página.

Coordenadas em pontos tipográficos (1 pt = 1/72 pol), origem no canto SUPERIOR esquerdo da
página, y crescendo para baixo — a convenção do PyMuPDF.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Linha:
    pagina: int  # 1-based
    x0: float
    y0: float
    x1: float
    y1: float
    texto: str
    negrito: bool = False
    tamanho: float = 0.0

    @property
    def largura(self) -> float:
        return self.x1 - self.x0

    @property
    def centro_y(self) -> float:
        return (self.y0 + self.y1) / 2

    @property
    def caixa_alta(self) -> bool:
        """Verdadeiro se há pelo menos 3 letras e todas são maiúsculas.

        Os indicadores ordinais "º" e "ª" (como em "Nº") são ignorados: para o Python eles
        são letras minúsculas.
        """
        letras = [c for c in self.texto if c.isalpha() and c not in "ºª"]
        return len(letras) >= 3 and all(c.isupper() for c in letras)


@dataclass(slots=True)
class Pagina:
    numero: int  # 1-based
    largura: float
    altura: float
    linhas: list[Linha] = field(default_factory=list)
