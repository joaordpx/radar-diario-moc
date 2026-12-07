"""Página de cada edição → URL do PDF.

O link de cada edição no índice não redireciona por HTTP (responde 200 com HTML). O
"redirecionamento" é feito no navegador por um script ``window.onload = function(){
window.location = '<url do pdf>'}``. Por isso lemos a URL do PDF de dentro do HTML.

Alternativa considerada: montar a URL do PDF a partir da data. Funciona para a maioria das
edições, mas falha nas extras e nos nomes com carimbo de hora. Ler a página custa uma
requisição a mais por edição, só na primeira vez (depois fica no cache).
"""

from __future__ import annotations

import re

_PADRAO_LOCATION = re.compile(r"""window\.location\s*=\s*['"](?P<url>[^'"]+\.pdf)['"]""", re.I)
_PADRAO_PDF_SOLTO = re.compile(r"""https?://[^\s'"<>]+\.pdf""", re.I)


def extrair_url_pdf(html: str) -> str | None:
    """Devolve a URL do PDF citada na página da edição, ou ``None``."""
    m = _PADRAO_LOCATION.search(html)
    if m is not None:
        return m["url"]
    m2 = _PADRAO_PDF_SOLTO.search(html)
    return m2.group(0) if m2 is not None else None
