"""Linha de comando ``radar``.

radar migrar                     aplica as migrações pendentes
radar carregar                   separa as edições extraídas em atos e grava no banco
radar buscar "termo" [filtros]   busca textual nos atos
radar exportar [--amostra N]     grava os CSVs do painel em exports/
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path

from radar import config
from radar.busca import buscar, formatar
from radar.carga import carregar
from radar.db import conectar, locale_ok
from radar.db.migracoes import migrar
from radar.exportacao import PASTA_EXPORTS, exportar
from radar.segmentacao import TIPOS

Comando = Callable[[argparse.Namespace], int]


def _migrar(_args: argparse.Namespace) -> int:
    with conectar() as conexao:
        novas = migrar(conexao)
        if not locale_ok(conexao):
            logging.warning(
                "o banco não converte maiúsculas acentuadas (locale C?): a busca vai perder "
                "palavras em caixa alta. Crie o banco com LOCALE UTF-8 (o docker-compose já usa)."
            )
    print(f"{len(novas)} migração(ões) aplicada(s)" + (f": {', '.join(novas)}" if novas else ""))
    return 0


def _carregar(args: argparse.Namespace) -> int:
    pasta = args.pasta or config.diretorio_dados() / "extraido"
    manifesto = config.diretorio_dados() / "raw" / "manifesto.jsonl"
    with conectar() as conexao:
        r = carregar(conexao, pasta, manifesto)
        total_edicoes, total_atos = conexao.execute(
            "SELECT (SELECT count(*) FROM edicoes), (SELECT count(*) FROM atos)"
        ).fetchone() or (0, 0)
    print(
        f"carregadas: {len(r.carregadas)} edições ({r.atos} atos) · "
        f"sem mudança: {len(r.sem_mudanca)} · falhas: {len(r.falhas)}"
    )
    for nome, erro in r.falhas:
        print(f"  falhou {nome}: {erro}")
    for nome in r.sem_atos:
        print(f"  aviso {nome}: nenhum ato encontrado")
    print(f"no banco: {total_edicoes} edições, {total_atos} atos")
    return 1 if r.falhas else 0


def _buscar(args: argparse.Namespace) -> int:
    with conectar() as conexao:
        busca = buscar(
            conexao,
            args.termo,
            tipo=args.tipo,
            orgao=args.orgao,
            de=args.de,
            ate=args.ate,
            limite=args.limite,
        )
    print(formatar(busca, args.termo))
    return 0


def _exportar(args: argparse.Namespace) -> int:
    with conectar() as conexao:
        feitos = exportar(conexao, args.destino, amostra=args.amostra)
    for item in feitos:
        print(f"{item.caminho.relative_to(args.destino.parent)}: {item.linhas} linhas")
    return 0


def montar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="radar", description="Radar do Diário Oficial")
    sub = parser.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("migrar", help="aplica as migrações pendentes")
    p.set_defaults(func=_migrar)

    p = sub.add_parser("carregar", help="separa as edições extraídas em atos e grava no banco")
    p.add_argument("--pasta", type=Path, help="padrão: <dados>/extraido")
    p.set_defaults(func=_carregar)

    p = sub.add_parser("buscar", help="busca textual nos atos")
    p.add_argument("termo", help='ex.: nomeação, "dispensa de licitação", fomento -cultura')
    p.add_argument("--tipo", choices=TIPOS)
    p.add_argument("--orgao", help="parte do nome, sem acento (ex.: camara, mctrans)")
    p.add_argument("--de", type=date.fromisoformat, help="data inicial AAAA-MM-DD")
    p.add_argument("--ate", type=date.fromisoformat, help="data final AAAA-MM-DD")
    p.add_argument("--limite", type=int, default=10)
    p.set_defaults(func=_buscar)

    p = sub.add_parser("exportar", help="grava os CSVs do painel em exports/")
    p.add_argument("--destino", type=Path, default=PASTA_EXPORTS)
    p.add_argument(
        "--amostra", type=int, default=0, help="grava também exports/amostra/ com N linhas"
    )
    p.set_defaults(func=_exportar)
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = montar_parser().parse_args(argv)
    func: Comando = args.func
    return func(args)


if __name__ == "__main__":
    sys.exit(main())
