"""Separação em atos.

Os trechos abaixo vêm de edições reais (novembro e dezembro de 2026), com a mesma quebra de
linhas e os mesmos ``## `` do texto extraído. Nomes de pessoas, CPFs e CNPJs foram trocados.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from radar.segmentacao import (
    Ato,
    classificar_tipo,
    extrair_numero_ano,
    ler_texto,
    segmentar,
    segmentar_arquivo,
)

# Página 1: sumário, um aviso de licitação cortado pelo quadro de expediente, e um extrato.
PRIMEIRA_PAGINA = """\
=== página 1 ===
## SUMÁRIO
DIÁRIO DO EXECUTIVO/LEGISLATIVO
Administração Direta ........................................ 1
Câmara Municipal ......................................... 1
## PREFEITURA MUNICIPAL
## PREFEITURA MUNICIPAL DE
## MONTES CLAROS/MG
Aviso de Licitação
## PROCESSO N°. 495/2026 – CONCORRÊNCIA
## PÚBLICA ELETRÔNICA N°. 063/2026
Plataforma Compras.Gov.Br: 984865 – 172/2026
O Município de Montes Claros/MG, através da
Secretaria Municipal de Saúde e da Agente de
## PREFEITURA DE MONTES CLAROS-MG
PREFEITO MUNICIPAL
## FULANO DE TAL
EDITORAÇÃO GRÁFICA E DIAGRAMAÇÃO
## BELTRANO DE TAL
## DIÁRIO OFICIAL ELETRÔNICO DO MUNICÍPIO
Documento assinado digitalmente conforme MP n°
2.200-2 de 24/08/2001, que institui a Infraestrutura de
Chaves Públicas Brasileira - ICP-Brasil.
## CADERNO 1 - DIÁRIO DO EXECUTIVO/LEGISLATIVO
Contratação designada, torna público o edital de
Concorrência Pública Eletrônica.
Montes Claros/MG, 03 de dezembro de 2026.
Ciclana de Tal
Agente de Contratação
## PREFEITURA MUNICIPAL DE
## MONTES CLAROS/MG
Extrato de Ratificação nº. 1157/2026
O MUNICÍPIO DE MONTES CLAROS TORNA
PÚBLICA A RATIFICAÇÃO DO PROCESSO
PROCESSO N°. 492/2026 - DISPENSA
ELETRÔNICA N°. 052/2026 - OBJETO:
Montes Claros/ MG, 03 de dezembro de 2026.
"""

DECRETOS = """\
=== página 2 ===
## PREFEITURA MUNICIPAL
Município de Montes Claros – MG
Procuradoria-Geral
## DECRETO
O PREFEITO DE MONTES CLAROS, no uso de
suas atribuições legais;
## DECRETA:
Art. 1º – Fica o servidor FULANO DE TAL, matrícula 0000000/1,
portador do CPF. n.º 000.000.000-00, exonerado, a pedido.
Montes Claros, 03 de dezembro de 2026.
Fulano de Tal
Prefeito de Montes Claros
Município de Montes Claros – MG
Procuradoria-Geral
Decreto nº 5419, 09 de novembro de 2026
## SUPLEMENTA DOTAÇÕES NO ORÇAMENTO VIGENTE E DÁ OUTRAS PROVIDÊNCIAS.
O Prefeito Municipal de Montes Claros – MG., no uso de suas atribuições legais,
nos termos da Sindicância Administrativa constituída pela
Portaria nº 044/2026, em razão do afastamento
"""

CAMARA = """\
=== página 3 ===
## CÂMARA MUNICIPAL
## CÂMARA MUNICIPAL DE MONTES CLAROS
## AVISO DE EDITAL
## PROCESSO LICITATÓRIO Nº064/2026 –
## PREGÃO ELETRÔNICO Nº13/2026
OBJETO: Contratação de empresa especializada
para o fornecimento e montagem de 01 (um)
elevador de passageiros. LOCAL
## PARA
## REALIZAÇÃO
DO
## PREGÃO
ELETRÔNICO:
https://www.portaldecompraspublicas.com.br .
## PREVMOC
## INSTITUTO MUNICIPAL DE PREVIDÊNCIA
## DOS SERVIDORES PÚBLICOS DE
## MONTES CLAROS – PREVMOC
## PORTARIA Nº 68/2026
## DISPÕE SOBRE DESIGNAÇÃO DE SERVIDOR
O Presidente do Instituto Municipal de Previdência
"""

LISTA_MCTRANS = """\
=== página 4 ===
## MCTRANS
## MCTRANS
Empresa Municipal de Planejamento, Gestão e Educação em
Trânsito e Transportes
## EDITAL DE NOTIFICAÇÃO DE PENALIDADE DE MULTA
## RELATIVA A INFRAÇÕES DE TRANSITO– 54/2026.
A Empresa Municipal de Planejamento, Gestão e Educação em
Trânsito e Transportes - MCTRANS, NOTIFICA através do presente Edital
AAA0A00
BBB1B11
=== página 5 ===
## MCTRANS
MC00000001
MC00000002
"""


def _atos(texto: str, ilegiveis: tuple[int, ...] = ()) -> list[Ato]:
    return segmentar(ler_texto(texto), ilegiveis).atos


def test_le_paginas_e_destaques() -> None:
    linhas = ler_texto("=== página 3 ===\n## DECRETO\ntexto\n\n")
    assert [(ln.pagina, ln.texto, ln.destaque) for ln in linhas] == [
        (3, "DECRETO", True),
        (3, "texto", False),
    ]


def test_primeira_pagina_sem_sumario_nem_expediente() -> None:
    atos = _atos(PRIMEIRA_PAGINA)
    assert [a.tipo for a in atos] == ["licitacao", "ratificacao"]
    aviso, extrato = atos
    assert aviso.titulo.startswith("Aviso de Licitação PROCESSO N°. 495/2026")
    assert (aviso.numero, aviso.ano, aviso.orgao) == ("495", 2026, "Prefeitura Municipal")
    # o aviso continua depois do quadro de expediente, que sai do texto
    assert "Concorrência Pública Eletrônica." in aviso.texto
    assert "EDITORAÇÃO" not in aviso.texto and "ICP-Brasil" not in aviso.texto
    assert "SUMÁRIO" not in aviso.texto
    assert aviso.texto.startswith("PREFEITURA MUNICIPAL")
    assert (extrato.numero, extrato.ano) == ("1157", 2026)
    assert extrato.texto.startswith("PREFEITURA MUNICIPAL DE\nMONTES CLAROS/MG\nExtrato")
    # o "PROCESSO N°." em caixa alta no corpo do extrato não abre outro ato
    assert "PROCESSO N°. 492/2026" in extrato.texto


def test_decretos_com_e_sem_numero() -> None:
    sem_numero, com_numero = _atos(DECRETOS)
    assert sem_numero.tipo == com_numero.tipo == "decreto"
    assert (sem_numero.numero, sem_numero.ano) == (None, None)
    assert sem_numero.texto.splitlines()[:3] == [
        "PREFEITURA MUNICIPAL",
        "Município de Montes Claros – MG",
        "Procuradoria-Geral",
    ]
    assert sem_numero.texto.endswith("Prefeito de Montes Claros")
    assert (com_numero.numero, com_numero.ano) == ("5419", 2026)
    assert "SUPLEMENTA DOTAÇÕES" in com_numero.titulo
    # a portaria citada no corpo não vira ato
    assert "Portaria nº 044/2026" in com_numero.texto


def test_palavra_solta_em_negrito_nao_abre_ato_e_orgao_quebrado() -> None:
    aviso, portaria = _atos(CAMARA)
    assert (aviso.tipo, aviso.numero, aviso.ano, aviso.orgao) == (
        "licitacao",
        "64",
        2026,
        "Câmara Municipal",
    )
    assert "## PREGÃO" not in aviso.texto and "PREGÃO\nELETRÔNICO:" in aviso.texto
    assert (portaria.tipo, portaria.numero, portaria.orgao) == ("portaria", "68", "PREVMOC")
    assert portaria.texto.startswith("PREVMOC\nINSTITUTO MUNICIPAL DE PREVIDÊNCIA")


def test_cabecalho_repetido_em_lista_nao_abre_ato() -> None:
    atos = _atos(LISTA_MCTRANS)
    assert len(atos) == 1
    edital = atos[0]
    assert (edital.tipo, edital.numero, edital.ano, edital.orgao) == (
        "notificacao",
        "54",
        2026,
        "MCTRANS",
    )
    assert edital.texto.startswith("MCTRANS\nMCTRANS\nEmpresa Municipal")
    assert edital.texto.endswith("MC00000002")


def test_paginas_ilegiveis_ficam_de_fora() -> None:
    texto = DECRETOS + LISTA_MCTRANS.replace("página 4", "página 6").replace("página 5", "página 7")
    seg = segmentar(ler_texto(texto), paginas_ignoradas=[6, 7])
    assert seg.paginas_ignoradas == [6, 7]
    assert [a.tipo for a in seg.atos] == ["decreto", "decreto"]
    assert all("MCTRANS" not in a.texto for a in seg.atos)


def test_ordem_e_pagina_inicial() -> None:
    atos = _atos(PRIMEIRA_PAGINA + DECRETOS + CAMARA)
    assert [a.ordem for a in atos] == list(range(1, len(atos) + 1))
    assert [a.pagina_inicial for a in atos] == [1, 1, 2, 2, 3, 3]


def test_edicao_sem_atos() -> None:
    seg = segmentar(ler_texto("=== página 1 ===\nsó texto corrido\n"))
    assert seg.atos == [] and seg.linhas_sem_ato == 1


def test_segmentar_arquivo_le_paginas_ilegiveis_do_json(tmp_path: Path) -> None:
    txt = tmp_path / "edicao.txt"
    txt.write_text(DECRETOS + CAMARA, encoding="utf-8")
    txt.with_suffix(".json").write_text(json.dumps({"paginas_ilegiveis": [3]}), encoding="utf-8")
    seg = segmentar_arquivo(txt)
    assert seg.paginas_ignoradas == [3]
    assert len(seg.atos) == 2


@pytest.mark.parametrize(
    ("titulo", "esperado"),
    [
        ("EXTRATO DE CONTRATO EXTRATO 244/2026", ("244", 2026)),
        ("EXTRATO Nº 132/2026 – DECISÃO ADMINISTRATIVA", ("132", 2026)),
        ("PORTARIA Nº239/2026", ("239", 2026)),
        ("Decreto nº 5427, 11 de novembro de 2026", ("5427", 2026)),
        ("LEI 6.049, DE 11 DE NOVEMBRO DE 2026. ALTERA A LEI MUNICIPAL Nº 6.002", ("6049", 2026)),
        ("PROCESSO N°. 483/2026 – CONCORRÊNCIA PÚBLICA ELETRÔNICA N°. 058/2026", ("483", 2026)),
        ("Pregão Eletrônico N.º 036/2026", ("36", 2026)),
        ("EDITAL DE NOTIFICAÇÃO ... TRANSITO– 54/2026.", ("54", 2026)),
        ("PORTARIA/SME N° 29, DE 24 DE NOVEMBRO", ("29", None)),
        ("DECRETO", (None, None)),
    ],
)
def test_numero_e_ano(titulo: str, esperado: tuple[str | None, int | None]) -> None:
    assert extrair_numero_ano(titulo) == esperado


@pytest.mark.parametrize(
    ("titulo", "tipo"),
    [
        ("DECRETO", "decreto"),
        ("Decreto nº 5444, 03 de dezembro de 2026 SUPLEMENTA DOTAÇÕES", "decreto"),
        ("PORTARIA/SMDS Nº 12, DE 26 DE NOVEMBRO", "portaria"),
        ("Resolução nº50, de 01 de dezembro de 2026", "resolucao"),
        ("EXTRATO DE CONTRATO EXTRATO 1146/2026", "contrato"),
        ("EXTRATO DE TERMO ADITIVO DE ATA EXTRATO Nº 215/2026", "aditivo"),
        ("EXTRATO – 4º TERMO DE ADITAMENTO", "aditivo"),
        ("EXTRATO DE ATA DE REGISTRO DE PREÇO EXTRATO Nº 210/2026", "ata_registro_precos"),
        ("Extrato de Ratificação nº. 1158/2026", "ratificacao"),
        ("Extrato nº. 1155/2026 ADJUDICAÇÃO E HOMOLOGAÇÃO", "resultado_licitacao"),
        ("TERMO DE HABILITAÇÃO PROCESSO ADMINISTRATIVO Nº 45.614/2026", "resultado_licitacao"),
        ("EXTRATO Nº 150/2026 – DECISÃO ADMINISTRATIVA", "decisao"),
        ("Aviso de Dispensa Eletrônica de Licitação", "licitacao"),
        ("AVISO DE LICITAÇÃO – NOVA DATA PREGÃO ELETRÔNICO Nº 41/2026", "licitacao"),
        ("EDITAL Nº 004/2026 – MOTORISTA CATEGORIA “D” CONVOCAÇÃO", "edital"),
        ("EXTRATO DE PUBLICAÇÃO DOS TERMOS DE EXECUÇÃO CULTURAL", "termo"),
        ("NOTIFICAÇÕES & ALERTA SANITÁRIO", "notificacao"),
        ("EXTRATO DE RETIFICAÇÃO EXTRATO 1112/2026", "errata"),
        ("EXTRATO DE ORDEM DE SERVIÇO INICIAL", "extrato"),
        ("MARCO REGULATÓRIO DA SOCIEDADE", "outro"),
    ],
)
def test_tipo(titulo: str, tipo: str) -> None:
    assert classificar_tipo(titulo) == tipo
