"""Cliente HTTP "educado": identifica-se e espaça as requisições.

Regras de coleta do projeto (ver docs/DECISOES.md):
- User-Agent com nome do projeto e contato;
- no mínimo ``pausa_segundos`` entre o FIM de uma resposta e o início da próxima requisição
  (qualquer host) — assim um download lento não encurta a pausa;
- poucas tentativas em erro temporário (5xx, timeout), com espera crescente.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Self

import httpx

from radar import __version__

log = logging.getLogger(__name__)

_STATUS_TEMPORARIOS = {429, 500, 502, 503, 504}


def montar_user_agent(contato: str = "") -> str:
    base = f"radar-diario-moc/{__version__} (projeto pessoal de portfolio"
    return f"{base}; +{contato})" if contato else f"{base})"


class ClienteEducado:
    def __init__(
        self,
        *,
        pausa_segundos: float = 5.0,
        contato: str = "",
        tentativas: int = 3,
        timeout_segundos: float = 60.0,
        transport: httpx.BaseTransport | None = None,
        relogio: Callable[[], float] = time.monotonic,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self._pausa = pausa_segundos
        self._tentativas = tentativas
        self._relogio = relogio
        self._dormir = dormir
        self._ultima: float | None = None
        self.requisicoes = 0
        self._http = httpx.Client(
            headers={"User-Agent": montar_user_agent(contato)},
            timeout=timeout_segundos,
            follow_redirects=True,
            transport=transport,
        )

    def _esperar_vez(self) -> None:
        if self._ultima is not None:
            falta = self._pausa - (self._relogio() - self._ultima)
            if falta > 0:
                self._dormir(falta)

    def get(self, url: str) -> httpx.Response:
        """GET respeitando a pausa. Levanta ``httpx.HTTPError`` se falhar de vez."""
        erro: Exception | None = None
        for tentativa in range(1, self._tentativas + 1):
            self._esperar_vez()
            self.requisicoes += 1
            try:
                resp = self._http.get(url)
            except (httpx.TimeoutException, httpx.TransportError) as e:
                self._ultima = self._relogio()
                erro = e
                log.warning("falha de rede em %s (tentativa %d): %s", url, tentativa, e)
            else:
                self._ultima = self._relogio()  # pausa conta a partir do FIM da resposta
                if resp.status_code not in _STATUS_TEMPORARIOS:
                    resp.raise_for_status()
                    return resp
                erro = httpx.HTTPStatusError(
                    f"status {resp.status_code}", request=resp.request, response=resp
                )
                log.warning("status %d em %s (tentativa %d)", resp.status_code, url, tentativa)
            if tentativa < self._tentativas:
                self._dormir(self._pausa * tentativa)
        assert erro is not None
        raise erro

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
