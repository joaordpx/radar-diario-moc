# Radar do Diário Oficial de Montes Claros

> O Diário Oficial de Montes Claros (MG) sai todo dia num PDF de 4 colunas, sem busca decente.
> Este projeto baixa cada edição, separa os atos e vai permitir buscar e receber alertas sobre eles.

[![CI](https://github.com/joaordpx/radar-diario-moc/actions/workflows/ci.yml/badge.svg)](https://github.com/joaordpx/radar-diario-moc/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python%203.12-3776AB?style=flat&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL%2016-4169E1?style=flat&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)
![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green?style=flat)
![Status](https://img.shields.io/badge/status-em%20desenvolvimento-yellow?style=flat)

O diário publica licitações, contratos com valores, nomeações, exonerações, decretos e editais
da prefeitura. Quem precisa acompanhar isso (jornalistas, vereadores, fornecedores, escritórios
de contabilidade e cidadãos) hoje abre o PDF do dia e lê tudo. A ideia é que cada ato vire um
registro pesquisável, com tipo, órgão, valor e empresa, e que dê para receber um aviso quando
aparecer, por exemplo, "pavimentação" ou o nome de um bairro.

**Situação atual:** a coleta e a extração do texto funcionam e foram medidas em 20 edições reais.
Ainda não há site no ar.

## Tecnologias

| Área | Tecnologias | Situação |
|---|---|---|
| Coleta e extração | Python 3.12, uv, httpx, selectolax, PyMuPDF (pdfplumber para comparação) | em uso |
| Qualidade | pytest, ruff, mypy (strict), GitHub Actions | em uso |
| Banco de dados | PostgreSQL 16 com busca textual em português (`tsvector`, `unaccent`), SQLAlchemy 2, Alembic | planejado |
| API | FastAPI, Pydantic, documentação OpenAPI | planejado |
| Site | React, TypeScript, Vite, Vitest | planejado |
| IA | LLM via API com saída JSON validada por Pydantic, avaliada contra atos rotulados à mão | planejado |
| Infraestrutura | Docker, docker compose, AWS (EC2, RDS, S3, IAM), HTTPS com Let's Encrypt | planejado |
| Alertas | e-mail com confirmação de cadastro, bot do Telegram | planejado |

## Resultados até agora

Medidos em 20 edições (07/11 a 05/12/2026, 186 páginas). Os detalhes, edição por edição,
estão em [`docs/viabilidade.md`](docs/viabilidade.md).

| Métrica | Valor |
|---|---|
| Tempo de extração (texto + limpeza + ordem de leitura) | 0,078 s por página |
| Cabeçalhos e rodapés removidos | 724 linhas (~3,9 por página) |
| Páginas com o texto do PDF ilegível | **31 de 185 (16,8%)**, ainda não recuperadas |
| Páginas que são só uma imagem escaneada | 1 de 186 |
| Texto igual entre PyMuPDF e pdfplumber (edições sem páginas ilegíveis) | 99,1% em média |
| Testes automatizados | 61 |

## Como funciona

```
índice do diário  →  página da edição  →  PDF  →  linhas com coordenadas  →  sem cabeçalhos  →  ordem de leitura
   coleta/indice.py   coleta/pagina_edicao.py       extracao/leitor_pymupdf.py  extracao/cabecalho.py  extracao/colunas.py
```

1. **Coleta** ([`coleta/`](backend/src/radar/coleta/)): lê o índice com todas as edições desde
   2021, acha a URL de cada PDF e baixa só o que ainda não está no disco. Toda requisição se
   identifica pelo User-Agent e espera pelo menos 5 s depois da anterior. O arquivo é gravado
   num temporário e renomeado no fim, para que uma interrupção não deixe um PDF pela metade.
   Um manifesto guarda a origem, o SHA-256 e o tamanho de cada arquivo.
2. **Leitura do PDF** ([`leitor_pymupdf.py`](backend/src/radar/extracao/leitor_pymupdf.py)): cada
   linha de texto vem com a posição na página, o tamanho da fonte e se está em negrito.
3. **Limpeza** ([`cabecalho.py`](backend/src/radar/extracao/cabecalho.py)): remove os textos que
   se repetem na mesma altura em várias páginas, como data, número da edição, número da página
   e o aviso de assinatura digital.
4. **Ordem de leitura** ([`colunas.py`](backend/src/radar/extracao/colunas.py)): usa um *XY-cut*
   recursivo. Ele procura faixas verticais sem texto (os espaços entre colunas) e corta ali.
   Quando uma caixa larga atravessa esse espaço, ele não fica vazio, mas fica bem mais "baixo"
   que as colunas dos dois lados. O algoritmo acha esse vale, lê a caixa e depois as colunas
   que continuam abaixo dela.

### Arquitetura planejada

```
[coletor diário] → [PDFs (disco/S3)] → [extração + separação em atos]
      → [PostgreSQL] → [IA: tipo, resumo, valor, órgão, CNPJ — com avaliação medida]
      → [API FastAPI] → [site React + TypeScript]  → [alertas por e-mail/Telegram]
```

## Como rodar

Requer Python 3.12 e [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/joaordpx/radar-diario-moc.git
cd radar-diario-moc/backend
uv sync

uv run pytest                                    # testes (não acessam a internet)
uv run python -m radar.coleta --limite 5         # baixa as 5 edições mais recentes para data/raw
uv run python -m radar.extracao                  # extrai o texto para data/extraido
uv run python -m radar.extracao.qualidade        # páginas com texto ilegível
uv run python -m radar.extracao.comparar         # PyMuPDF × pdfplumber
```

A coleta espera 5 s entre requisições, então 5 edições levam cerca de 1 minuto. O contato do
User-Agent e a pausa podem ser mudados por variáveis de ambiente (veja [`.env.example`](.env.example)).

Lint, tipos e testes, os mesmos que rodam no CI a cada push:

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

## Estrutura

```
backend/
  src/radar/
    coleta/          índice, página da edição, download com cache e pausa
    extracao/        leitura do PDF, cabeçalhos, ordem de leitura, qualidade e comparação
    config.py        variáveis de ambiente
  tests/
    fixtures/        HTML do índice e uma edição real (nº 3191, 05/12/2026)
docs/
  DECISOES.md        cada decisão técnica e o porquê
  viabilidade.md     números da extração, edição por edição
  ARQUITETURA.md
docker-compose.yml   PostgreSQL 16 para desenvolvimento
```

As decisões técnicas, com as alternativas consideradas, estão em
[`docs/DECISOES.md`](docs/DECISOES.md).

## Fonte dos dados e coleta responsável

Os dados vêm do [Diário Oficial Eletrônico de Montes Claros](https://diariooficial.montesclaros.mg.gov.br),
que é público. A coleta se identifica pelo User-Agent, com o nome do projeto e o link deste
repositório. Ela espera pelo menos 5 s entre requisições, baixa cada PDF uma única vez e, no
uso diário, só busca a edição nova. Os PDFs não ficam no repositório, com exceção de uma edição
usada nos testes.

## Licença

O código está sob a licença [MIT](LICENSE).
