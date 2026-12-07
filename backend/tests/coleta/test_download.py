import json
from datetime import date
from pathlib import Path

import httpx
import pytest

from radar.coleta.cliente import ClienteEducado, montar_user_agent
from radar.coleta.download import NOME_MANIFESTO, baixar_edicoes
from radar.coleta.indice import EdicaoIndice

URL_ED = "https://diariooficial.example/2026/dezembro/diario-oficial-eletronico-05122026"
URL_PDF = "https://admin.example/edicoes/2026/dez-26/DiarioOficialEletronico05-12-26.pdf"
PDF_FALSO = b"%PDF-1.3\nconteudo de teste\n%%EOF"


class Relogio:
    """Relógio falso: `dormir` só avança o tempo, sem esperar de verdade."""

    def __init__(self) -> None:
        self.agora = 0.0
        self.esperas: list[float] = []

    def __call__(self) -> float:
        return self.agora

    def dormir(self, s: float) -> None:
        self.esperas.append(s)
        self.agora += s


class Site:
    """Servidor falso que registra cada requisição recebida."""

    def __init__(self, pdf: bytes = PDF_FALSO) -> None:
        self.pdf = pdf
        self.pedidos: list[httpx.Request] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.pedidos.append(req)
        if str(req.url) == URL_ED:
            return httpx.Response(200, text=f"<script>window.location = '{URL_PDF}'</script>")
        if str(req.url) == URL_PDF:
            return httpx.Response(200, content=self.pdf)
        return httpx.Response(404)


def _cliente(site: Site, relogio: Relogio) -> ClienteEducado:
    return ClienteEducado(
        pausa_segundos=5,
        contato="https://github.com/exemplo/radar-diario-moc",
        transport=httpx.MockTransport(site),
        relogio=relogio,
        dormir=relogio.dormir,
    )


EDICAO = EdicaoIndice(date(2026, 12, 5), URL_ED, extra=False, texto="...")


def test_baixa_e_registra_no_manifesto(tmp_path: Path) -> None:
    site, relogio = Site(), Relogio()
    resumo = baixar_edicoes(_cliente(site, relogio), [EDICAO], tmp_path)

    assert (resumo.novas, resumo.em_cache, resumo.erros) == (1, 0, [])
    pdf = tmp_path / "2026" / "diario-oficial-eletronico-05122026.pdf"
    assert pdf.read_bytes() == PDF_FALSO
    registro = json.loads((tmp_path / NOME_MANIFESTO).read_text(encoding="utf-8"))
    assert registro["url_pdf"] == URL_PDF
    assert registro["bytes"] == len(PDF_FALSO)
    assert len(registro["sha256"]) == 64


def test_cache_evita_qualquer_requisicao_na_segunda_vez(tmp_path: Path) -> None:
    site, relogio = Site(), Relogio()
    cliente = _cliente(site, relogio)
    baixar_edicoes(cliente, [EDICAO], tmp_path)
    pedidos_antes = len(site.pedidos)

    resumo = baixar_edicoes(cliente, [EDICAO], tmp_path)

    assert resumo.em_cache == 1
    assert len(site.pedidos) == pedidos_antes


def test_respeita_pausa_e_envia_user_agent(tmp_path: Path) -> None:
    site, relogio = Site(), Relogio()
    baixar_edicoes(_cliente(site, relogio), [EDICAO], tmp_path)

    # página da edição + PDF = 2 requisições, separadas por uma espera de 5 s
    assert len(site.pedidos) == 2
    assert relogio.esperas == [pytest.approx(5)]
    ua = site.pedidos[0].headers["user-agent"]
    assert ua.startswith("radar-diario-moc/")
    assert "github.com/exemplo/radar-diario-moc" in ua


def test_conteudo_que_nao_e_pdf_vira_erro_sem_gravar_arquivo(tmp_path: Path) -> None:
    site, relogio = Site(pdf=b"<html>erro</html>"), Relogio()
    resumo = baixar_edicoes(_cliente(site, relogio), [EDICAO], tmp_path)

    assert resumo.novas == 0
    assert len(resumo.erros) == 1
    assert not list(tmp_path.rglob("*.pdf"))


def test_tenta_de_novo_em_erro_temporario() -> None:
    relogio = Relogio()
    respostas = iter([httpx.Response(503), httpx.Response(200, text="ok")])
    cliente = ClienteEducado(
        pausa_segundos=5,
        transport=httpx.MockTransport(lambda _req: next(respostas)),
        relogio=relogio,
        dormir=relogio.dormir,
    )
    assert cliente.get("https://x.example/").text == "ok"
    assert cliente.requisicoes == 2


def test_user_agent_sem_contato() -> None:
    assert montar_user_agent() == "radar-diario-moc/0.1.0 (projeto pessoal de portfolio)"


def test_pausa_conta_a_partir_do_fim_de_um_download_lento() -> None:
    relogio = Relogio()

    def lento(_req: httpx.Request) -> httpx.Response:
        relogio.agora += 10  # a resposta demora 10 s (mais que a pausa)
        return httpx.Response(200, text="ok")

    cliente = ClienteEducado(
        pausa_segundos=5,
        transport=httpx.MockTransport(lento),
        relogio=relogio,
        dormir=relogio.dormir,
    )
    cliente.get("https://x.example/a")
    cliente.get("https://x.example/b")
    assert relogio.esperas == [pytest.approx(5)]
