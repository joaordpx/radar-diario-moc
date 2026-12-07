"""Linha de comando da coleta.

Exemplos::

    uv run python -m radar.coleta --limite 20          # 20 edições mais recentes
    uv run python -m radar.coleta --limite 5 --sem-extras
"""

from __future__ import annotations

import argparse
import logging
import sys

from radar import config
from radar.coleta.cliente import ClienteEducado
from radar.coleta.download import baixar_edicoes
from radar.coleta.indice import ler_indice


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="radar.coleta", description=__doc__)
    parser.add_argument("--limite", type=int, default=20, help="quantas edições (mais recentes)")
    parser.add_argument("--sem-extras", action="store_true", help="ignora edições extras")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    destino = config.diretorio_dados() / "raw"

    with ClienteEducado(pausa_segundos=config.pausa_segundos(), contato=config.contato()) as c:
        edicoes = ler_indice(c.get(config.URL_INDICE).text)
        logging.info("índice: %d edições listadas", len(edicoes))
        if args.sem_extras:
            edicoes = [e for e in edicoes if not e.extra]
        resumo = baixar_edicoes(c, edicoes[: args.limite], destino)
        logging.info(
            "fim: %d novas, %d em cache, %d erros, %d requisições",
            resumo.novas,
            resumo.em_cache,
            len(resumo.erros),
            c.requisicoes,
        )
    return 1 if resumo.erros else 0


if __name__ == "__main__":
    sys.exit(main())
