"""Separa o texto extraído de uma edição em atos (decretos, portarias, extratos, avisos...).

A entrada é o ``.txt`` gravado por ``radar.extracao``: marcadores ``=== página N ===`` e o
prefixo ``## `` nas linhas em negrito e caixa alta (``destaque``).

Como um ato começa, pelo que se vê nas edições de Montes Claros:

1. às vezes um cabeçalho de órgão (``PREFEITURA MUNICIPAL DE / MONTES CLAROS – MG``,
   ``CÂMARA MUNICIPAL…``, ``MCTRANS``, ``Município de Montes Claros – MG / Procuradoria-Geral``);
2. sempre uma linha de título com o tipo do ato (``DECRETO Nº…``, ``Extrato de Ratificação
   nº…``, ``Aviso de Licitação``, ``EXTRATO DE CONTRATO``…).

A regra é: cada linha de título abre um ato, a não ser que ainda esteja dentro do cabeçalho
do ato anterior (título em várias linhas, ``Aviso de Licitação`` seguido de ``PROCESSO Nº…``).
As linhas de órgão logo acima do título entram no ato novo. Cabeçalho de órgão sem título
abaixo dele não abre ato: em listas longas o ``MCTRANS`` se repete no topo de cada página.

Títulos em negrito são aceitos por prefixo (``EXTRATO…``, ``PORTARIA…``). Títulos sem
negrito só valem com padrões estritos, porque o corpo dos atos cita outros atos
(``…constituída pela Portaria nº 044/2026…``).
"""

from __future__ import annotations

import json
import logging
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger(__name__)

_MARCADOR_PAGINA = re.compile(r"^=== página (\d+) ===$")
_PREFIXO_DESTAQUE = "## "
_MAX_TITULO = 300
_JANELA_ORGAO = 4  # linhas acima do título onde se procura o cabeçalho de órgão


@dataclass(frozen=True)
class Linha:
    pagina: int
    texto: str
    destaque: bool  # negrito + caixa alta (``## `` no .txt)


@dataclass(frozen=True)
class Ato:
    ordem: int
    tipo: str
    numero: str | None
    ano: int | None
    orgao: str | None
    titulo: str
    texto: str
    pagina_inicial: int
    linha_titulo: str  # a linha que disparou o início do ato, como está no texto
    pagina_titulo: int


@dataclass
class Segmentacao:
    atos: list[Ato]
    paginas_ignoradas: list[int] = field(default_factory=list)
    linhas_sem_ato: int = 0  # linhas antes do primeiro ato (fora do expediente)


def normalizar(texto: str) -> str:
    """Caixa alta, sem acento e com espaços simples — só para comparar padrões."""
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento).strip().upper()


# --- leitura -------------------------------------------------------------------------------


def ler_texto(conteudo: str) -> list[Linha]:
    linhas: list[Linha] = []
    pagina = 0
    for bruta in conteudo.splitlines():
        marcador = _MARCADOR_PAGINA.match(bruta)
        if marcador:
            pagina = int(marcador.group(1))
            continue
        destaque = bruta.startswith(_PREFIXO_DESTAQUE)
        texto = (bruta[len(_PREFIXO_DESTAQUE) :] if destaque else bruta).strip()
        if texto:
            linhas.append(Linha(pagina, texto, destaque))
    return linhas


_SUMARIO_ITEM = re.compile(r"\.{4,}\s*\d+$")


def _eh_caderno(linha: Linha) -> bool:
    return linha.destaque and normalizar(linha.texto).startswith("CADERNO ")


def _fim_expediente(linha: Linha) -> bool:
    return _eh_caderno(linha) or "ICP-BRASIL" in normalizar(linha.texto)


def remover_expediente(linhas: list[Linha]) -> list[Linha]:
    """Tira da primeira página o sumário e o quadro de expediente (prefeito, editoração...).

    O quadro cai no meio da coluna e corta o primeiro ato ao meio se ficar.
    """
    resultado: list[Linha] = []
    i = 0
    while i < len(linhas):
        linha = linhas[i]
        if linha.pagina <= 1 and linha.destaque and normalizar(linha.texto) == "SUMARIO":
            i += 1
            while i < len(linhas) and (
                _SUMARIO_ITEM.search(linhas[i].texto)
                or normalizar(linhas[i].texto).startswith("DIARIO DO ")
            ):
                i += 1
            continue
        if (
            linha.pagina <= 1
            and linha.destaque
            and normalizar(linha.texto).startswith("PREFEITURA DE MONTES CLAROS")
            and i + 1 < len(linhas)
            and normalizar(linhas[i + 1].texto) == "PREFEITO MUNICIPAL"
        ):
            # o quadro termina na nota da ICP-Brasil (às vezes seguida do "CADERNO 1")
            fim = next(
                (j for j in range(i, min(i + 40, len(linhas))) if _fim_expediente(linhas[j])),
                None,
            )
            if fim is not None:
                i = fim + 1
                continue
        if linha.pagina <= 1 and _eh_caderno(linha):
            i += 1
            continue
        resultado.append(linha)
        i += 1
    return resultado


# --- classificação das linhas --------------------------------------------------------------

_ORGAO_DESTAQUE = re.compile(
    r"^(PREFEITURA\b"
    r"|MUNICIPIO DE MONTES CLAROS\s*([-–/]\s*MG)?\.?$"
    r"|MONTES CLAROS\s*([-–/]\s*(MG|MINAS GERAIS|PREVMOC)\.?)?$"
    r"|CAMARA MUNICIPAL\b"
    r"|MCTRANS$|PREVMOC$|ESURB$"
    r"|INSTITUTO MUNICIPAL DE PREVIDENCIA"
    r"|EMPRESA MUNICIPAL DE\b"
    r"|SECRETARIA MUNICIPAL\b"
    r"|COMISSAO\b"
    r"|CONSELHO MUNICIPAL\b"
    r"|PROCURADORIA\b)"
)
# Sem negrito, só o cabeçalho dos decretos conta como órgão sozinho; as demais linhas
# (Secretaria…, Gerência…) só valem logo abaixo de outro cabeçalho de órgão.
_ORGAO_SIMPLES = re.compile(r"^Município de Montes Claros\s*[-–]\s*MG$")
_SUBORGAO = re.compile(
    r"^(Procuradoria|Secretaria|Gerência|Coordenadoria|Superintendência|Diretoria"
    r"|Empresa Municipal|Comissão|Gabinete|Controladoria)\b"
)

_TITULO_DESTAQUE = re.compile(
    r"^(DECRETO\b(?!S)"
    r"|PORTARIA"
    r"|LEI (N|COMPLEMENTAR|MUNICIPAL)"
    r"|RESOLUCAO\b"
    r"|EXTRATO"
    r"|AVISO"
    r"|EDITAL"
    r"|TERMOS? DE\b|TERMO ADITIVO"
    r"|ADJUDICAC|HOMOLOGAC"
    r"|DECISAO"
    r"|PROCESSO (N|LICITATORIO|ADMINISTRATIVO|SELETIVO)"
    r"|PREGAO"
    r"|CONCORRENCIA"
    r"|CHAMAMENTO"
    r"|ERRATA|LEIA-SE|RETIFICAC"
    r"|ATA DE\b"
    r"|CONVOCAC"
    r"|NOTIFICAC"
    r"|RATIFICAC"
    r"|INSTRUCAO NORMATIVA"
    r"|DELIBERAC"
    r"|CONTRATO N"
    r"|RESULTADO)"
)

_DATA = r"\d{1,2}º?\s+de\s+[a-zç]+\s+de\s+\d{4}"
_N = r"n[º°o.]\s*\.?\s*"
_TITULO_UMA_PALAVRA = {
    "DECRETO",
    "PORTARIA",
    "RESOLUCAO",
    "HOMOLOGACAO",
    "DECISAO",
    "ERRATA",
    "LEIA-SE",
}
_TITULO_SIMPLES = [
    re.compile(r"^(Aviso|AVISO) (d[eo]s?|D[EO]S?)\s+[A-ZÀ-Ú]"),
    re.compile(rf"^(Extrato|EXTRATO)\s+(d[eoa]s?\s+\w|D[EOA]S?\s+\w|{_N}\d|N[º°]\.?\s*\d)"),
    # atos normativos sem negrito: só a linha inteira "Tipo nº N, [de] DD de mês de AAAA"
    re.compile(rf"^Decreto\s+(Municipal\s+)?{_N}[\d.]+\s*,\s*(de\s+)?{_DATA}\.?$", re.I),
    re.compile(
        rf"^Lei\s+(Complementar\s+)?(Municipal\s+)?({_N})?[\d.]+\s*,\s*(de\s+)?{_DATA}\.?$",
        re.I,
    ),
    re.compile(rf"^Resolução\s+{_N}[\d.]+\s*,\s*(de\s+)?{_DATA}\.?$", re.I),
    # "PORTARIA/SMSI n° 10, de 27 de novembro de" (o ano às vezes cai na linha de baixo)
    re.compile(
        rf"^Portaria(/\w+)?\s+{_N}[\d.]+\s*,\s*de\s+\d{{1,2}}º?\s+de\s+[a-zç]+(\s+de(\s+\d{{4}})?)?\.?$",
        re.I,
    ),
    re.compile(r"^(Errata|ERRATA)\b"),
]
_MAX_TITULO_SIMPLES = 100


_CONECTOR_FINAL = re.compile(r"(\b(DE|DA|DO|DAS|DOS|E|EM)|[,\-–])$")
_CONECTOR_INICIAL = re.compile(r"^(DE|DA|DO|DAS|DOS|E|EM)\b")


def eh_orgao(linha: Linha, anterior: Linha | None, anterior_orgao: bool) -> bool:
    if linha.destaque:
        alvo = normalizar(linha.texto)
        if _ORGAO_DESTAQUE.match(alvo):
            return True
        # nome do órgão quebrado em duas linhas ("…PREVIDÊNCIA" / "DOS SERVIDORES…")
        return (
            anterior_orgao
            and anterior is not None
            and anterior.destaque
            and bool(
                _CONECTOR_FINAL.search(normalizar(anterior.texto)) or _CONECTOR_INICIAL.match(alvo)
            )
        )
    if _ORGAO_SIMPLES.match(linha.texto):
        return True
    return anterior_orgao and bool(_SUBORGAO.match(linha.texto)) and len(linha.texto) < 90


def eh_titulo(linha: Linha) -> bool:
    if linha.destaque:
        alvo = normalizar(linha.texto)
        if " " not in alvo and alvo not in _TITULO_UMA_PALAVRA:
            # palavra solta em negrito no meio do texto justificado ("## PREGÃO")
            return False
        return bool(_TITULO_DESTAQUE.match(alvo))
    if len(linha.texto) > _MAX_TITULO_SIMPLES:
        return False
    return any(p.match(linha.texto) for p in _TITULO_SIMPLES)


def _eh_cola(linha: Linha) -> bool:
    """Linha curta sem ponto final entre um cabeçalho de órgão e o título (ex.: o resto
    do nome da empresa quebrado em duas linhas)."""
    return not linha.destaque and len(linha.texto) < 80 and not linha.texto.endswith((".", ":"))


# --- tipo, número, ano, órgão --------------------------------------------------------------

_REGRAS_TIPO_INICIO = [
    ("decreto", re.compile(r"^DECRETO\b")),
    ("portaria", re.compile(r"^PORTARIA")),
    ("lei", re.compile(r"^LEI\b")),
    ("resolucao", re.compile(r"^RESOLUC")),
]
_REGRAS_TIPO = [
    ("errata", re.compile(r"ERRATA|LEIA-SE|^(EXTRATO DE |- )?RETIFICAC")),
    ("aditivo", re.compile(r"ADITIV|ADITAMENTO")),
    ("ata_registro_precos", re.compile(r"ATA DE REGISTRO|EXTRATO DE ATA")),
    ("contrato", re.compile(r"^EXTRATO D[OE] CONTRATO|^CONTRATO")),
    ("ratificacao", re.compile(r"RATIFICAC")),
    (
        "resultado_licitacao",
        re.compile(r"HOMOLOGAC|ADJUDICAC|HABILITAC|RESULTADO"),
    ),
    ("decisao", re.compile(r"DECISAO|DECISOES")),
    ("notificacao", re.compile(r"NOTIFICAC")),
    (
        "licitacao",
        re.compile(
            r"^AVISO|^PROCESSO (N|LICITATORIO|ADMINISTRATIVO)|^PREGAO|^CONCORRENCIA"
            r"|^CHAMAMENTO|LICITAC|DISPENSA|INEXIGIBILIDADE"
        ),
    ),
    ("edital", re.compile(r"^EDITAL|^PROCESSO SELETIVO|^CONVOCAC")),
    ("termo", re.compile(r"^TERMO|TERMOS? DE EXECUCAO")),
    ("extrato", re.compile(r"^EXTRATO")),
]


TIPOS = tuple(dict.fromkeys(t for t, _ in [*_REGRAS_TIPO_INICIO, *_REGRAS_TIPO, ("outro", None)]))


def classificar_tipo(titulo: str) -> str:
    alvo = normalizar(titulo)
    for tipo, padrao in _REGRAS_TIPO_INICIO:
        if padrao.search(alvo):
            return tipo
    for tipo, padrao in _REGRAS_TIPO:
        if padrao.search(alvo):
            return tipo
    return "outro"


# Depois de ``normalizar``, "Nº" vira "NO" (o º se decompõe em "o"); "N°" mantém o grau.
_NUMERO_BARRA = re.compile(r"\bN(?:\.?[º°O])?\.?\s*(\d[\d.]*)\s*/\s*(\d{4}|\d{2})\b")
_NUMERO_SOLTO = re.compile(r"\bN(?:\.?[º°O]|\.)\.?\s*(\d[\d.]*)")
_BARRA = re.compile(r"(?<![\d/])(\d[\d.]*)\s*/\s*(\d{4})\b")
_ANO = re.compile(r"\bDE ((?:19|20)\d{2})\b")
# "LEI 6.049, DE 11 DE…", "DECRETO Nº 5419, 09 DE…": número logo depois do tipo, antes da data
_NUMERO_COM_DATA = re.compile(
    r"^(?:LEI|DECRETO|PORTARIA|RESOLUCAO)(?:/\w+)?(?: COMPLEMENTAR| MUNICIPAL)*"
    r"\s+(?:N(?:\.?[º°O])?\.?\s*)?(\d[\d.]*)\s*,"
)
# linha seguinte ao título que ainda identifica o ato ("Processo Licitatório Nº. 465/2026")
_LINHA_PROCESSO = re.compile(
    r"^(PROCESSO|PREGAO|CONCORRENCIA|DISPENSA|INEXIGIBILIDADE|EDITAL|MODALIDADE)\b"
)


def _limpar_numero(bruto: str) -> str:
    return bruto.replace(".", "").lstrip("0") or "0"


def _ano(bruto: str) -> int | None:
    ano = int(bruto)
    if len(bruto) == 2:
        ano += 2000
    return ano if 1950 <= ano <= 2100 else None


def extrair_numero_ano(titulo: str) -> tuple[str | None, int | None]:
    """Número e ano do ato a partir do título (``Nº 1157/2026``, ``nº 5419, 09 de…``)."""
    alvo = normalizar(titulo)
    m = _NUMERO_COM_DATA.match(alvo)
    if m:
        ano = _ANO.search(alvo, m.end())
        return _limpar_numero(m.group(1)), int(ano.group(1)) if ano else None
    for padrao in (_NUMERO_BARRA, _BARRA):
        m = padrao.search(alvo)
        if m:
            return _limpar_numero(m.group(1)), _ano(m.group(2))
    m = _NUMERO_SOLTO.search(alvo)
    if m:
        ano = _ANO.search(alvo, m.end())
        return _limpar_numero(m.group(1)), int(ano.group(1)) if ano else None
    return None, None


def identificar_orgao(linhas_orgao: Iterable[str]) -> str | None:
    """Entidade emissora a partir das linhas de cabeçalho de órgão do ato."""
    alvo = " ".join(normalizar(t) for t in linhas_orgao)
    if not alvo:
        return None
    if "CAMARA" in alvo:
        return "Câmara Municipal"
    if "MCTRANS" in alvo or "EMPRESA MUNICIPAL DE PLANEJAMENTO" in alvo:
        return "MCTRANS"
    if "PREVMOC" in alvo or "INSTITUTO MUNICIPAL DE PREVIDENCIA" in alvo:
        return "PREVMOC"
    if "ESURB" in alvo:
        return "ESURB"
    return "Prefeitura Municipal"


# --- segmentação ---------------------------------------------------------------------------


def _abre_por_cabecalho(linhas: list[Linha], orgao: list[bool], i: int) -> bool:
    """Linha em negrito logo abaixo de um cabeçalho de órgão, mesmo sem tipo conhecido
    (``PREFEITURA… / MARCO REGULATÓRIO DA SOCIEDADE CIVIL``): vira ato do tipo ``outro``."""
    return i > 0 and orgao[i - 1] and linhas[i].destaque and " " in normalizar(linhas[i].texto)


def _continua_titulo(linha: Linha, distancia: int) -> bool:
    """Título sem negrito quebrado em várias linhas de caixa alta."""
    texto = linha.texto
    return (
        distancia <= 4
        and len(texto) < 80
        and any(c.isalpha() for c in texto)
        and texto == texto.upper()
    )


def segmentar(linhas: list[Linha], paginas_ignoradas: Iterable[int] = ()) -> Segmentacao:
    ignoradas = sorted(set(paginas_ignoradas))
    linhas = remover_expediente([ln for ln in linhas if ln.pagina not in set(ignoradas)])

    orgao: list[bool] = []
    for i, linha in enumerate(linhas):
        anterior = linhas[i - 1] if i > 0 else None
        orgao.append(eh_orgao(linha, anterior, i > 0 and orgao[i - 1]))
    titulo = [
        not orgao[i] and (eh_titulo(linha) or _abre_por_cabecalho(linhas, orgao, i))
        for i, linha in enumerate(linhas)
    ]

    # inícios: índice da primeira linha do ato e índice da linha de título
    inicios: list[tuple[int, int]] = []
    fim_cabecalho = -1  # última linha do cabeçalho do ato corrente
    for i in range(len(linhas)):
        if not titulo[i]:
            continue
        if i <= fim_cabecalho:
            continue
        inicio = i
        limite = max(fim_cabecalho + 1, i - _JANELA_ORGAO)
        for j in range(i - 1, limite - 1, -1):
            if orgao[j]:
                inicio = j
            elif not _eh_cola(linhas[j]):
                break
        # sobe por linhas de órgão contíguas (cabeçalhos de 2–3 linhas)
        while inicio - 1 >= limite and orgao[inicio - 1]:
            inicio -= 1
        inicios.append((inicio, i))
        fim_cabecalho = i
        while fim_cabecalho + 1 < len(linhas) and (
            linhas[fim_cabecalho + 1].destaque or titulo[fim_cabecalho + 1]
        ):
            fim_cabecalho += 1

    atos: list[Ato] = []
    orgao_corrente: str | None = None
    for ordem, (inicio, i_titulo) in enumerate(inicios, start=1):
        fim = inicios[ordem][0] if ordem < len(inicios) else len(linhas)
        trecho = linhas[inicio:fim]
        cabecalho = [linhas[j].texto for j in range(inicio, i_titulo) if orgao[j]]
        orgao_corrente = identificar_orgao(cabecalho) or orgao_corrente

        partes_titulo = [linhas[i_titulo].texto]
        j = i_titulo + 1
        while (
            j < fim
            and not orgao[j]
            and (linhas[j].destaque or titulo[j] or _continua_titulo(linhas[j], j - i_titulo))
        ):
            partes_titulo.append(linhas[j].texto)
            j += 1
        texto_titulo = " ".join(partes_titulo)[:_MAX_TITULO]
        numero, ano = extrair_numero_ano(" ".join(partes_titulo))
        if numero is None:
            # "Aviso de Licitação" + "Processo Licitatório Nº. 465/2026" sem negrito
            for seguinte in linhas[j : min(j + 2, fim)]:
                alvo = normalizar(seguinte.texto)
                achado_n = _NUMERO_BARRA.search(alvo) if _LINHA_PROCESSO.match(alvo) else None
                if achado_n:
                    numero, ano = _limpar_numero(achado_n.group(1)), _ano(achado_n.group(2))
                    break
        if numero is not None and ano is None:
            # "PORTARIA/SME N° 29, DE 24 DE NOVEMBRO" + "DE 2026" na linha de baixo
            proxima = linhas[j].texto if j < fim else ""
            achado = _ANO.search(normalizar(" ".join([*partes_titulo[:2], proxima])))
            ano = int(achado.group(1)) if achado else None
        atos.append(
            Ato(
                ordem=ordem,
                tipo=classificar_tipo(texto_titulo),
                numero=numero,
                ano=ano,
                orgao=orgao_corrente,
                titulo=texto_titulo,
                texto="\n".join(ln.texto for ln in trecho),
                pagina_inicial=trecho[0].pagina,
                linha_titulo=linhas[i_titulo].texto,
                pagina_titulo=linhas[i_titulo].pagina,
            )
        )
    linhas_sem_ato = inicios[0][0] if inicios else len(linhas)
    return Segmentacao(atos=atos, paginas_ignoradas=ignoradas, linhas_sem_ato=linhas_sem_ato)


def segmentar_arquivo(caminho_txt: Path) -> Segmentacao:
    """Segmenta um ``.txt`` extraído, pulando as páginas ilegíveis listadas no ``.json``."""
    caminho_json = caminho_txt.with_suffix(".json")
    ilegiveis: list[int] = []
    if caminho_json.exists():
        ilegiveis = json.loads(caminho_json.read_text(encoding="utf-8"))["paginas_ilegiveis"]
    segmentacao = segmentar(ler_texto(caminho_txt.read_text(encoding="utf-8")), ilegiveis)
    if not segmentacao.atos:
        log.warning("%s: nenhum ato encontrado", caminho_txt.name)
    return segmentacao
