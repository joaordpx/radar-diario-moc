"""Busca textual nos atos (full-text search do PostgreSQL).

A consulta usa ``websearch_to_tsquery``, que aceita a sintaxe de buscador:

- ``dispensa de licitação``  → todas as palavras (sem as stopwords, com radical);
- ``"termo aditivo"``        → frase exata;
- ``fomento -cultura``       → exclui uma palavra;
- ``nomeação or exoneração`` → qualquer uma.

A consulta é feita duas vezes e unida com OR (migração 002): com ``portuguese``, que junta
singular e plural de quem digita com acento ("licitações" acha "licitação"), e com
``pt_sem_acento`` (português + ``unaccent``), que acha quem digita sem acento ("licitacao").
O ranking é ``ts_rank`` normalizado pelo tamanho do ato (opção 1), com o título pesando mais
que o corpo (pesos A e B no ``texto_tsv``). O trecho vem de ``ts_headline``, pela análise que
marcou alguma palavra.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import psycopg

MARCA_INICIO = "«"
MARCA_FIM = "»"

_SQL = """
WITH partes AS (
    SELECT websearch_to_tsquery('portuguese', %(termo)s) AS com_acento,
           websearch_to_tsquery('pt_sem_acento', %(termo)s) AS sem_acento
), consulta AS (SELECT com_acento, sem_acento, com_acento || sem_acento AS q FROM partes)
SELECT e.data, e.numero, a.pagina_inicial, a.tipo, a.numero, a.ano, a.orgao, a.titulo,
       CASE WHEN strpos(ts_headline('portuguese', a.texto, consulta.com_acento, %(opcoes)s),
                        %(marca)s) > 0
            THEN ts_headline('portuguese', a.texto, consulta.com_acento, %(opcoes)s)
            ELSE ts_headline('pt_sem_acento', a.texto, consulta.sem_acento, %(opcoes)s)
       END AS trecho,
       ts_rank(a.texto_tsv, consulta.q, 1) AS relevancia,
       e.url_pdf,
       count(*) OVER () AS total
FROM atos a
JOIN edicoes e ON e.id = a.edicao_id
CROSS JOIN consulta
WHERE a.texto_tsv @@ consulta.q
  AND (%(tipo)s::text IS NULL OR a.tipo = %(tipo)s)
  AND (%(orgao)s::text IS NULL OR unaccent(a.orgao) ILIKE unaccent('%%' || %(orgao)s || '%%'))
  AND (%(de)s::date IS NULL OR e.data >= %(de)s)
  AND (%(ate)s::date IS NULL OR e.data <= %(ate)s)
ORDER BY relevancia DESC, e.data DESC, a.id
LIMIT %(limite)s
"""

_OPCOES_TRECHO = (
    f"StartSel={MARCA_INICIO}, StopSel={MARCA_FIM}, MaxWords=35, MinWords=15, "
    'MaxFragments=2, FragmentDelimiter=" … "'
)


@dataclass(frozen=True)
class Resultado:
    data: date
    edicao: int | None
    pagina: int
    tipo: str
    numero: str | None
    ano: int | None
    orgao: str | None
    titulo: str
    trecho: str
    relevancia: float
    url_pdf: str


@dataclass(frozen=True)
class Busca:
    total: int  # atos que casam com a consulta e os filtros (antes do limite)
    resultados: list[Resultado]


def buscar(
    conexao: psycopg.Connection,
    termo: str,
    *,
    tipo: str | None = None,
    orgao: str | None = None,
    de: date | None = None,
    ate: date | None = None,
    limite: int = 10,
) -> Busca:
    linhas = conexao.execute(
        _SQL,
        {
            "termo": termo,
            "opcoes": _OPCOES_TRECHO,
            "marca": MARCA_INICIO,
            "tipo": tipo,
            "orgao": orgao,
            "de": de,
            "ate": ate,
            "limite": limite,
        },
    ).fetchall()
    resultados = [
        Resultado(
            data=linha[0],
            edicao=linha[1],
            pagina=linha[2],
            tipo=linha[3],
            numero=linha[4],
            ano=linha[5],
            orgao=linha[6],
            titulo=linha[7],
            trecho=" ".join(linha[8].split()),
            relevancia=float(linha[9]),
            url_pdf=linha[10],
        )
        for linha in linhas
    ]
    return Busca(total=linhas[0][11] if linhas else 0, resultados=resultados)


def formatar(busca: Busca, termo: str) -> str:
    """Texto para o terminal."""
    if not busca.resultados:
        return f'nenhum ato encontrado para "{termo}"'
    partes = [
        f'{busca.total} ato(s) encontrado(s) para "{termo}"'
        + (f" (mostrando {len(busca.resultados)})" if busca.total > len(busca.resultados) else "")
    ]
    for i, r in enumerate(busca.resultados, start=1):
        ident = r.tipo + (f" {r.numero}/{r.ano}" if r.numero and r.ano else "")
        edicao = f"edição {r.edicao}" if r.edicao else "edição s/n"
        partes.append(
            f"\n{i}. {r.data.isoformat()} · {edicao} · p. {r.pagina} · {ident} · {r.orgao}"
            f"\n   {r.titulo[:110]}"
            f"\n   {r.trecho}"
        )
    return "\n".join(partes)
