# Decisões técnicas

Registro das decisões do projeto e do porquê de cada uma. Formato curto: contexto → decisão → alternativas → consequências.

---

## D001 — Monorepo com `backend/`, `frontend/`, `avaliacao/`, `infra/`

- **Contexto:** projeto individual com pipeline Python, API e front.
- **Decisão:** um único repositório; cada parte em sua pasta.
- **Alternativas:** repositórios separados (mais burocracia de versão e CI para uma pessoa só).
- **Consequências:** um CI com jobs por pasta; o README da raiz é a porta de entrada.

## D002 — `uv` para dependências Python

- **Contexto:** precisamos de ambiente reprodutível no CI e no Docker.
- **Decisão:** `uv` com `uv.lock` versionado; `uv sync --locked` no CI.
- **Alternativas:** pip + requirements.txt (sem lock de transitivas), Poetry (mais lento, mais configuração).
- **Consequências:** instalação rápida e lockfile único; quem clona precisa instalar o `uv`.

## D003 — Layout `src/` e mypy em modo `strict`

- **Contexto:** queremos tipagem como rede de segurança desde o primeiro arquivo.
- **Decisão:** pacote em `backend/src/radar`, `mypy --strict`, ruff para lint e formatação.
- **Alternativas:** pyright (equivalente; escolhi mypy por ser o padrão mais citado em vagas Python), black + isort + flake8 (três ferramentas no lugar de uma).
- **Consequências:** bibliotecas sem tipos (PyMuPDF, pdfplumber) ficam isoladas atrás de funções nossas tipadas.

## D004 — Testes que usam a internet ficam marcados com `@pytest.mark.rede`

- **Contexto:** o CI não deve depender do site da prefeitura nem gerar tráfego para ele.
- **Decisão:** testes de rede são opt-in; o CI roda `pytest -m "not rede"`. O resto usa HTML/PDF salvos em `tests/fixtures/`.
- **Consequências:** precisamos manter fixtures pequenas e reais.
