"""Extrai o texto dos PDFs em ``data/raw`` para ``data/extraido``.

Para cada edição são gravados dois arquivos:

- ``.txt``: cada página começa com ``=== página N ===`` e as linhas candidatas a título
  (negrito + caixa alta) recebem o prefixo ``## ``. É a entrada da segmentação em atos.
- ``.json``: metadados — nº da edição (lido do cabeçalho), total de páginas, páginas ilegíveis
  e linhas de cabeçalho removidas.

    uv run python -m radar.extracao             # todos os PDFs
    uv run python -m radar.extracao --limite 3
"""

from __future__ import annotations

import argparse
import json
import sys

from radar import config
from radar.extracao import eh_titulo_candidato, extrair


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="radar.extracao", description=__doc__)
    parser.add_argument("--limite", type=int, default=0, help="0 = todos")
    args = parser.parse_args(argv)

    origem = config.diretorio_dados() / "raw"
    destino = config.diretorio_dados() / "extraido"
    pdfs = sorted(origem.rglob("*.pdf"), reverse=True)
    if args.limite:
        pdfs = pdfs[: args.limite]

    tot_pag = tot_linhas = tot_rem = tot_tit = tot_vazias = 0
    tot_seg = 0.0
    print(f"{'arquivo':48} {'pág':>4} {'linhas':>7} {'removidas':>9} {'títulos':>7} {'s':>6}")
    for pdf in pdfs:
        ext = extrair(pdf)
        saida = destino / pdf.relative_to(origem).with_suffix(".txt")
        saida.parent.mkdir(parents=True, exist_ok=True)
        partes: list[str] = []
        for pagina in ext.paginas:
            partes.append(f"=== página {pagina.numero} ===")
            partes.extend(
                f"## {linha.texto}" if eh_titulo_candidato(linha) else linha.texto
                for linha in pagina.linhas
            )
        saida.write_text("\n".join(partes) + "\n", encoding="utf-8")
        metadados = {
            "arquivo_pdf": pdf.relative_to(origem).as_posix(),
            "numero": ext.numero,
            "paginas": len(ext.paginas),
            "paginas_ilegiveis": ext.paginas_ilegiveis,
            "linhas_removidas": ext.linhas_removidas,
        }
        saida.with_suffix(".json").write_text(
            json.dumps(metadados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        titulos = sum(1 for linha in ext.linhas if eh_titulo_candidato(linha))
        tot_pag += len(ext.paginas)
        tot_linhas += len(ext.linhas)
        tot_rem += ext.linhas_removidas
        tot_tit += titulos
        tot_seg += ext.segundos
        tot_vazias += sum(1 for p in ext.paginas if not p.linhas)
        print(
            f"{pdf.name:48} {len(ext.paginas):>4} {len(ext.linhas):>7} "
            f"{ext.linhas_removidas:>9} {titulos:>7} {ext.segundos:>6.2f}"
        )
    if pdfs:
        print(
            f"{'TOTAL (' + str(len(pdfs)) + ' edições)':48} {tot_pag:>4} {tot_linhas:>7} "
            f"{tot_rem:>9} {tot_tit:>7} {tot_seg:>6.2f}"
        )
        print(f"páginas sem texto após remover cabeçalhos: {tot_vazias} de {tot_pag}")
        print(f"tempo médio por página: {tot_seg / max(tot_pag, 1):.3f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
