# Radar do Diário Oficial de Montes Claros

> O Diário Oficial de Montes Claros sai todo dia em PDF de 3 colunas, sem busca decente. Este projeto coleta cada edição, separa os atos (licitações, contratos, nomeações, decretos…) e permite buscar e receber alertas sobre eles.

**Status:** Marco 0 — teste de viabilidade (em andamento). Ainda não há site no ar.

## Arquitetura (planejada)

```
[coletor diário] → [PDFs (local/S3)] → [extração + segmentação em atos]
      → [PostgreSQL] → [IA: classificação/resumo/extração]
      → [API FastAPI] → [front React+TS]  → [alertas: e-mail/Telegram]
```

## Stack

- **Backend/pipeline:** Python 3.12, `uv`, `httpx`, PyMuPDF, pdfplumber (comparação)
- **Banco:** PostgreSQL 16 (busca textual em português)
- **Qualidade:** ruff, mypy (strict), pytest, GitHub Actions

## Como rodar (desenvolvimento)

Pré-requisitos: [uv](https://docs.astral.sh/uv/) e Docker.

```bash
cp .env.example .env          # ajuste a senha
docker compose up -d          # PostgreSQL
cd backend && uv sync         # dependências Python
uv run pytest                 # testes
```

## Métricas

Ainda não há métricas. Elas entram aqui quando forem medidas — os números serão os reais, mesmo que ruins.

## Decisões técnicas

Veja [docs/DECISOES.md](docs/DECISOES.md).

## Fonte dos dados

[Diário Oficial Eletrônico de Montes Claros](https://diariooficial.montesclaros.mg.gov.br). A coleta é identificada por User-Agent, espaçada (uma requisição a cada poucos segundos) e usa cache local para nunca baixar o mesmo PDF duas vezes.
