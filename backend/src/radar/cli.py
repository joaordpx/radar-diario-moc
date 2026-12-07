"""Linha de comando ``radar``.

radar migrar                     aplica as migrações pendentes
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Callable

from radar.db import conectar
from radar.db.migracoes import migrar

Comando = Callable[[argparse.Namespace], int]


def _migrar(_args: argparse.Namespace) -> int:
    with conectar() as conexao:
        novas = migrar(conexao)
    print(f"{len(novas)} migração(ões) aplicada(s)" + (f": {', '.join(novas)}" if novas else ""))
    return 0


def montar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="radar", description="Radar do Diário Oficial")
    sub = parser.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("migrar", help="aplica as migrações pendentes")
    p.set_defaults(func=_migrar)
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = montar_parser().parse_args(argv)
    func: Comando = args.func
    return func(args)


if __name__ == "__main__":
    sys.exit(main())
