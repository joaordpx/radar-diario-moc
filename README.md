# Radar do Diário Oficial de Montes Claros

> O Diário Oficial de Montes Claros sai todo dia em PDF de 4 colunas, sem busca decente. Este projeto coleta cada edição, separa os atos (licitações, contratos, nomeações, decretos…) e permite buscar e receber alertas sobre eles.

**Status:** Marco 0 (viabilidade) concluído — ver [docs/viabilidade.md](docs/viabilidade.md). Ainda não há site no ar.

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

Números reais do Marco 0 (20 edições, 186 páginas). Detalhes em [docs/viabilidade.md](docs/viabilidade.md).

| Métrica | Valor |
|---|---|
| Extração (PyMuPDF + ordem de leitura) | 0,078 s por página |
| Páginas com camada de texto quebrada (fontes sem Unicode) | 31 de 185 (16,8%) — ainda **não** recuperadas |
| Páginas só com imagem escaneada | 1 de 186 |
| PyMuPDF × pdfplumber, texto em comum (edições limpas) | 99,1% em média; PyMuPDF ~8× mais rápido |

Segmentação em atos e acurácia da IA: ainda não medidas (Marcos 1 e 4).

## Decisões técnicas

Veja [docs/DECISOES.md](docs/DECISOES.md).

## Fonte dos dados

[Diário Oficial Eletrônico de Montes Claros](https://diariooficial.montesclaros.mg.gov.br). A coleta é identificada por User-Agent, espaçada (uma requisição a cada poucos segundos) e usa cache local para nunca baixar o mesmo PDF duas vezes.
