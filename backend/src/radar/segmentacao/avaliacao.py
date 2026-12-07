"""Mede a separação em atos contra a amostra conferida à mão.

    uv run python -m radar.segmentacao.avaliacao

Lê ``avaliacao/segmentacao/rotulos.json`` (páginas sorteadas e os atos anotados em cada uma)
e compara com o que ``segmentar_arquivo`` encontra nas mesmas páginas:

- precisão: dos atos que o segmentador abriu nessas páginas, quantos existem de fato;
- cobertura (recall): dos atos anotados, quantos o segmentador encontrou;
- entre os encontrados, acerto de tipo, de número/ano e de órgão.

Um ato encontrado casa com um anotado quando o título começa do mesmo jeito (sem acento e
sem caixa) e o título está na mesma página. Atos repetidos na página ("DECRETO", "DECRETO")
casam na ordem em que aparecem.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from radar import config
from radar.segmentacao import Ato, normalizar, segmentar_arquivo

ROTULOS = config.RAIZ_REPO / "avaliacao" / "segmentacao" / "rotulos.json"


@dataclass
class Resultado:
    paginas: int = 0
    anotados: int = 0
    encontrados: int = 0
    casados: int = 0
    tipo_ok: int = 0
    numero_ok: int = 0
    orgao_ok: int = 0
    faltando: list[str] = field(default_factory=list)  # anotados que não foram achados
    sobrando: list[str] = field(default_factory=list)  # achados que não existem
    erros_campo: list[str] = field(default_factory=list)

    @property
    def precisao(self) -> float:
        return self.casados / self.encontrados if self.encontrados else 0.0

    @property
    def cobertura(self) -> float:
        return self.casados / self.anotados if self.anotados else 0.0


def _casa(rotulo: dict[str, Any], ato: Ato) -> bool:
    esperado = normalizar(rotulo["titulo"])
    linha = normalizar(ato.linha_titulo)
    return (
        normalizar(ato.titulo).startswith(esperado)
        or linha.startswith(esperado)
        or esperado.startswith(linha)
    )


def avaliar(rotulos: Path = ROTULOS, pasta: Path | None = None) -> Resultado:
    pasta = pasta or config.diretorio_dados() / "extraido"
    dados = json.loads(rotulos.read_text(encoding="utf-8"))
    resultado = Resultado()
    cache: dict[str, list[Ato]] = {}
    for pagina in dados["paginas"]:
        arquivo = pagina["arquivo"]
        caminho = next(pasta.rglob(arquivo), None)
        if caminho is None:
            raise FileNotFoundError(f"{arquivo} não está em {pasta}")
        if arquivo not in cache:
            cache[arquivo] = segmentar_arquivo(caminho).atos
        achados = [a for a in cache[arquivo] if a.pagina_titulo == pagina["pagina"]]
        resultado.paginas += 1
        resultado.anotados += len(pagina["atos"])
        resultado.encontrados += len(achados)

        livres = list(achados)
        for rotulo in pagina["atos"]:
            par = next((a for a in livres if _casa(rotulo, a)), None)
            local = f"{arquivo[26:34]} p{pagina['pagina']}"
            if par is None:
                resultado.faltando.append(f"{local}: {rotulo['titulo']}")
                continue
            livres.remove(par)
            resultado.casados += 1
            if par.tipo == rotulo["tipo"]:
                resultado.tipo_ok += 1
            else:
                resultado.erros_campo.append(
                    f"{local}: tipo {par.tipo} ≠ {rotulo['tipo']} ({rotulo['titulo']})"
                )
            if (par.numero, par.ano) == (rotulo["numero"], rotulo["ano"]):
                resultado.numero_ok += 1
            else:
                resultado.erros_campo.append(
                    f"{local}: número {par.numero}/{par.ano} ≠ "
                    f"{rotulo['numero']}/{rotulo['ano']} ({rotulo['titulo']})"
                )
            if par.orgao == rotulo["orgao"]:
                resultado.orgao_ok += 1
            else:
                resultado.erros_campo.append(
                    f"{local}: órgão {par.orgao} ≠ {rotulo['orgao']} ({rotulo['titulo']})"
                )
        for ato in livres:
            resultado.sobrando.append(
                f"{arquivo[26:34]} p{pagina['pagina']}: {ato.linha_titulo[:70]}"
            )
    return resultado


def _pct(parte: int, todo: int) -> str:
    return f"{parte}/{todo} ({parte / todo:.0%})" if todo else "0/0"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="radar.segmentacao.avaliacao", description=__doc__)
    parser.add_argument("--rotulos", type=Path, default=ROTULOS)
    args = parser.parse_args(argv)

    r = avaliar(args.rotulos)
    edicoes = len({p["arquivo"] for p in json.loads(args.rotulos.read_text("utf-8"))["paginas"]})
    print(f"páginas conferidas: {r.paginas} ({edicoes} edições)")
    print(f"atos anotados: {r.anotados} · atos encontrados: {r.encontrados}")
    print(f"precisão: {_pct(r.casados, r.encontrados)}")
    print(f"cobertura: {_pct(r.casados, r.anotados)}")
    print(f"tipo certo: {_pct(r.tipo_ok, r.casados)}")
    print(f"número e ano certos: {_pct(r.numero_ok, r.casados)}")
    print(f"órgão certo: {_pct(r.orgao_ok, r.casados)}")
    for titulo, itens in (
        ("não encontrados", r.faltando),
        ("encontrados a mais", r.sobrando),
        ("campos errados", r.erros_campo),
    ):
        if itens:
            print(f"\n{titulo}:")
            for item in itens:
                print(f"  - {item}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
