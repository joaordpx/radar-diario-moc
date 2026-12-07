"""Download das edições com cache local.

Cache: o PDF de cada edição fica em ``{destino}/{ano}/{nome}.pdf``, onde ``nome`` é o último
trecho da URL da edição (é único no índice). Se o arquivo já existe, nenhuma requisição é feita
para aquela edição — nem para a página, nem para o PDF. Um manifesto JSONL registra de onde
veio cada arquivo, o hash SHA-256 e o tamanho.

A escrita é atômica (arquivo temporário + rename) para que uma interrupção no meio do download
não deixe um PDF pela metade que o cache consideraria válido.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from radar.coleta.cliente import ClienteEducado
from radar.coleta.indice import EdicaoIndice
from radar.coleta.pagina_edicao import extrair_url_pdf

log = logging.getLogger(__name__)

NOME_MANIFESTO = "manifesto.jsonl"


class ColetaError(Exception):
    """Falha ao obter o PDF de uma edição."""


@dataclass(frozen=True, slots=True)
class RegistroDownload:
    data: str
    extra: bool
    url_edicao: str
    url_pdf: str
    arquivo: str
    sha256: str
    bytes: int
    baixado_em: str


def caminho_local(edicao: EdicaoIndice, destino: Path) -> Path:
    nome = edicao.url.rstrip("/").rsplit("/", 1)[-1]
    return destino / str(edicao.data.year) / f"{nome}.pdf"


def baixar_edicao(
    cliente: ClienteEducado, edicao: EdicaoIndice, destino: Path
) -> RegistroDownload | None:
    """Baixa o PDF da edição. Devolve ``None`` se já estava no cache."""
    arquivo = caminho_local(edicao, destino)
    if arquivo.exists() and arquivo.stat().st_size > 0:
        log.info("cache: %s", arquivo.name)
        return None

    pagina = cliente.get(edicao.url)
    url_pdf = extrair_url_pdf(pagina.text)
    if url_pdf is None:
        raise ColetaError(f"URL do PDF não encontrada na página {edicao.url}")

    resp = cliente.get(url_pdf)
    conteudo = resp.content
    if not conteudo.startswith(b"%PDF"):
        raise ColetaError(f"conteúdo não é PDF: {url_pdf} ({resp.headers.get('content-type')})")

    arquivo.parent.mkdir(parents=True, exist_ok=True)
    temporario = arquivo.with_suffix(".pdf.parcial")
    temporario.write_bytes(conteudo)
    temporario.replace(arquivo)

    registro = RegistroDownload(
        data=edicao.data.isoformat(),
        extra=edicao.extra,
        url_edicao=edicao.url,
        url_pdf=url_pdf,
        arquivo=arquivo.relative_to(destino).as_posix(),
        sha256=hashlib.sha256(conteudo).hexdigest(),
        bytes=len(conteudo),
        baixado_em=datetime.now(UTC).isoformat(timespec="seconds"),
    )
    with (destino / NOME_MANIFESTO).open("a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(registro), ensure_ascii=False) + "\n")
    log.info("baixado: %s (%d bytes)", arquivo.name, len(conteudo))
    return registro


@dataclass(slots=True)
class ResumoColeta:
    novas: int = 0
    em_cache: int = 0
    erros: list[str] = field(default_factory=list)


def baixar_edicoes(
    cliente: ClienteEducado, edicoes: list[EdicaoIndice], destino: Path
) -> ResumoColeta:
    """Baixa várias edições; um erro numa edição não interrompe as outras."""
    resumo = ResumoColeta()
    for edicao in edicoes:
        try:
            registro = baixar_edicao(cliente, edicao, destino)
        except Exception as e:  # registramos e seguimos para a próxima
            log.error("erro em %s: %s", edicao.url, e)
            resumo.erros.append(f"{edicao.url}: {e}")
            continue
        if registro is None:
            resumo.em_cache += 1
        else:
            resumo.novas += 1
    return resumo
