from pathlib import Path

import psycopg
import pytest

from radar.db import locale_ok
from radar.db.migracoes import aplicadas, listar, migrar


def test_migrar_de_novo_nao_faz_nada(banco: psycopg.Connection) -> None:
    assert "001" in aplicadas(banco)
    assert migrar(banco) == []


def test_busca_ignora_acentos_e_flexoes(banco: psycopg.Connection) -> None:
    linha = banco.execute(
        "SELECT to_tsvector('pt_sem_acento', 'Nomeação dos servidores') "
        "@@ websearch_to_tsquery('pt_sem_acento', 'nomeacao servidor')"
    ).fetchone()
    assert linha is not None and linha[0] is True


def test_migracao_com_erro_e_desfeita(banco: psycopg.Connection, tmp_path: Path) -> None:
    (tmp_path / "001_ok.sql").write_text("CREATE TABLE t_ok (id int);", encoding="utf-8")
    (tmp_path / "002_quebrada.sql").write_text(
        "CREATE TABLE t_quebrada (id int); SELECT * FROM tabela_que_nao_existe;",
        encoding="utf-8",
    )
    banco.execute("DELETE FROM schema_migracoes")
    with pytest.raises(psycopg.errors.UndefinedTable):
        migrar(banco, tmp_path)
    existe = banco.execute("SELECT to_regclass('t_quebrada') IS NOT NULL").fetchone()
    assert existe is not None and existe[0] is False
    assert aplicadas(banco) == {"001"}


def test_nome_fora_do_padrao_e_recusado(tmp_path: Path) -> None:
    (tmp_path / "init.sql").write_text("SELECT 1;", encoding="utf-8")
    with pytest.raises(ValueError, match="fora do padrão"):
        listar(tmp_path)


def test_banco_converte_maiusculas_acentuadas(banco: psycopg.Connection) -> None:
    # falha em banco criado com locale C: os títulos em caixa alta sairiam da busca
    assert locale_ok(banco)
