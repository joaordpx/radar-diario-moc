"""Leitura do índice de edições do Diário Oficial.

O índice é uma única página HTML com todos os links de edição desde 2021. Cada link tem um
texto no formato "Diário Oficial Eletrônico DD/MM/AAAA", às vezes seguido de " - Edição Extra".

Decisão: a data vem do TEXTO do link, não da URL. Na coleta de 06/12/2026 encontramos 9 links
em que a data da URL não bate com a do texto (ex.: URL ``.../2024/outubro/...-16112023`` com
texto "16/10/2024"); o texto é o que a prefeitura mostra ao cidadão e confere com o PDF.
A URL é tratada só como identificador opaco.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from selectolax.lexbor import LexborHTMLParser

# Aceita "05/12/2026", "25-10-22" e espaços extras. Ancorado no início do texto.
_PADRAO_TEXTO = re.compile(
    r"^\s*Di[aá]rio\s+Oficial\s+Eletr[oô]nico\s+"
    r"(?P<dia>\d{1,2})[/-](?P<mes>\d{1,2})[/-](?P<ano>\d{2,4})"
    r"(?P<resto>.*)$",
    re.IGNORECASE,
)
_PADRAO_EXTRA = re.compile(r"edi[cç][aã]o\s+extra", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class EdicaoIndice:
    """Uma edição listada no índice (ainda sem saber a URL do PDF)."""

    data: date
    url: str
    extra: bool
    texto: str


def _ano_completo(ano: int) -> int:
    return ano + 2000 if ano < 100 else ano


def interpretar_texto(texto: str) -> tuple[date, bool] | None:
    """Extrai (data, é_extra) do texto de um link, ou ``None`` se não for uma edição."""
    m = _PADRAO_TEXTO.match(texto)
    if m is None:
        return None
    try:
        data = date(_ano_completo(int(m["ano"])), int(m["mes"]), int(m["dia"]))
    except ValueError:
        return None
    return data, bool(_PADRAO_EXTRA.search(m["resto"]))


def ler_indice(html: str) -> list[EdicaoIndice]:
    """Lista as edições do índice, sem repetição de URL, da mais recente para a mais antiga.

    Em datas iguais, a edição normal vem antes da extra.
    """
    arvore = LexborHTMLParser(html)
    vistas: set[str] = set()
    edicoes: list[EdicaoIndice] = []
    for a in arvore.css("a[href]"):
        url = (a.attributes.get("href") or "").strip()
        texto = " ".join(a.text().split())
        interpretado = interpretar_texto(texto)
        if interpretado is None or not url or url in vistas:
            continue
        vistas.add(url)
        data, extra = interpretado
        edicoes.append(EdicaoIndice(data=data, url=url, extra=extra, texto=texto))
    edicoes.sort(key=lambda e: (e.data, not e.extra), reverse=True)
    return edicoes
