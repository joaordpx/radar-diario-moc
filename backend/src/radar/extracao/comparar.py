"""Compara PyMuPDF e pdfplumber nos PDFs de ``data/raw`` (Marco 0).

As duas bibliotecas passam pelo MESMO pipeline (remoção de cabeçalhos + XY-cut); muda só o
leitor. Métricas por edição:

- tempo de leitura (só a biblioteca) e tempo total (com limpeza e ordenação);
- caracteres não brancos extraídos;
- concordância de vocabulário: palavras em comum (multiconjunto) / maior total;
- concordância de ordem: ``difflib.SequenceMatcher`` sobre as sequências de palavras de cada
  página (1,0 = mesma sequência), média ponderada pelo nº de palavras;
- linhas candidatas a título (negrito + caixa alta) e páginas sem texto.

    uv run python -m radar.extracao.comparar
"""

from __future__ import annotations

import argparse
import difflib
import sys
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from radar import config
from radar.extracao import (
    Extracao,
    Leitor,
    eh_titulo_candidato,
    extrair,
    leitor_pdfplumber,
    leitor_pymupdf,
)


@dataclass(slots=True)
class Medida:
    leitura_s: float
    total_s: float
    caracteres: int
    titulos: int
    vazias: int


def _medir(pdf: Path, leitor: Leitor) -> tuple[Medida, Extracao]:
    inicio = time.perf_counter()
    leitor(pdf)
    leitura = time.perf_counter() - inicio
    ext = extrair(pdf, leitor)
    texto = ext.texto()
    return (
        Medida(
            leitura_s=leitura,
            total_s=ext.segundos,
            caracteres=sum(1 for c in texto if not c.isspace()),
            titulos=sum(1 for linha in ext.linhas if eh_titulo_candidato(linha)),
            vazias=sum(1 for p in ext.paginas if not p.linhas),
        ),
        ext,
    )


def _palavras(ext: Extracao, pagina: int) -> list[str]:
    return " ".join(linha.texto for linha in ext.paginas[pagina].linhas).split()


def concordancia_vocabulario(a: Counter[str], b: Counter[str]) -> float:
    maior = max(a.total(), b.total())
    return (a & b).total() / maior if maior else 1.0


def concordancia_ordem(a: Extracao, b: Extracao) -> float:
    soma = peso = 0.0
    for i in range(min(len(a.paginas), len(b.paginas))):
        pa, pb = _palavras(a, i), _palavras(b, i)
        n = max(len(pa), len(pb))
        if n == 0:
            continue
        soma += difflib.SequenceMatcher(None, pa, pb, autojunk=False).ratio() * n
        peso += n
    return soma / peso if peso else 1.0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="radar.extracao.comparar", description=__doc__)
    parser.add_argument("--limite", type=int, default=0, help="0 = todos")
    args = parser.parse_args(argv)

    pdfs = sorted((config.diretorio_dados() / "raw").rglob("*.pdf"), reverse=True)
    if args.limite:
        pdfs = pdfs[: args.limite]

    print(
        "| edição | pág | leitura MuPDF (s) | leitura plumber (s) | total MuPDF (s) "
        "| total plumber (s) | caract. MuPDF | caract. plumber | vocab. | ordem "
        "| títulos MuPDF | títulos plumber |"
    )
    print("|" + "---|" * 12)
    so_mu: Counter[str] = Counter()
    so_pl: Counter[str] = Counter()
    tot_mu = Medida(0, 0, 0, 0, 0)
    tot_pl = Medida(0, 0, 0, 0, 0)
    paginas = 0
    soma_vocab = soma_ordem = 0.0
    for pdf in pdfs:
        m_mu, e_mu = _medir(pdf, leitor_pymupdf.ler_pdf)
        m_pl, e_pl = _medir(pdf, leitor_pdfplumber.ler_pdf)
        v_mu, v_pl = Counter(e_mu.texto().split()), Counter(e_pl.texto().split())
        vocab = concordancia_vocabulario(v_mu, v_pl)
        ordem = concordancia_ordem(e_mu, e_pl)
        so_mu.update(v_mu - v_pl)
        so_pl.update(v_pl - v_mu)
        paginas += len(e_mu.paginas)
        soma_vocab += vocab
        soma_ordem += ordem
        for tot, m in ((tot_mu, m_mu), (tot_pl, m_pl)):
            tot.leitura_s += m.leitura_s
            tot.total_s += m.total_s
            tot.caracteres += m.caracteres
            tot.titulos += m.titulos
            tot.vazias += m.vazias
        data = pdf.stem.rsplit("-", 1)[-1]
        print(
            f"| {data} | {len(e_mu.paginas)} | {m_mu.leitura_s:.2f} | {m_pl.leitura_s:.2f} "
            f"| {m_mu.total_s:.2f} | {m_pl.total_s:.2f} | {m_mu.caracteres} | {m_pl.caracteres} "
            f"| {vocab:.4f} | {ordem:.4f} | {m_mu.titulos} | {m_pl.titulos} |",
            flush=True,
        )
    n = max(len(pdfs), 1)
    print(
        f"| **total ({len(pdfs)})** | {paginas} | {tot_mu.leitura_s:.2f} | {tot_pl.leitura_s:.2f} "
        f"| {tot_mu.total_s:.2f} | {tot_pl.total_s:.2f} | {tot_mu.caracteres} "
        f"| {tot_pl.caracteres} | {soma_vocab / n:.4f} (média) | {soma_ordem / n:.4f} (média) "
        f"| {tot_mu.titulos} | {tot_pl.titulos} |"
    )
    print(f"\npáginas sem texto: PyMuPDF {tot_mu.vazias}, pdfplumber {tot_pl.vazias}")
    print(f"\npalavras só no PyMuPDF ({so_mu.total()}), mais comuns: {so_mu.most_common(15)}")
    print(f"\npalavras só no pdfplumber ({so_pl.total()}), mais comuns: {so_pl.most_common(15)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
