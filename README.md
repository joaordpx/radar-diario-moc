# Radar do Diário Oficial de Montes Claros

> O Diário Oficial de Montes Claros (MG) sai todo dia num PDF de 4 colunas, sem busca decente.
> Este projeto baixa cada edição, separa os atos, guarda tudo num banco pesquisável e gera os
> dados de um painel.

[![CI](https://github.com/joaordpx/radar-diario-moc/actions/workflows/ci.yml/badge.svg)](https://github.com/joaordpx/radar-diario-moc/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python%203.12-3776AB?style=flat&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL%2016-4169E1?style=flat&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)
![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green?style=flat)
![Status](https://img.shields.io/badge/status-em%20desenvolvimento-yellow?style=flat)

O diário publica licitações, contratos, nomeações, exonerações, decretos e editais da
prefeitura. Quem precisa acompanhar isso (jornalistas, vereadores, fornecedores, escritórios de
contabilidade e cidadãos) hoje abre o PDF do dia e lê tudo. A ideia é que cada ato vire um
registro pesquisável, com tipo, número, órgão e data, e que dê para receber um aviso quando
aparecer, por exemplo, "pavimentação" ou o nome de um bairro.

## Painel no Tableau Public

O [painel](https://public.tableau.com/app/profile/jo.o.pedro.rodrigues8466/viz/RadardoDirioOficialdeMontesClaros/Painel)
mostra os 482 atos das 20 edições coletadas, separados por tipo, por órgão e por edição. Ele lê
os CSVs gerados por `radar exportar`. As edições em laranja têm páginas ilegíveis no PDF, então a
contagem delas está incompleta. O passo a passo da montagem está em [`docs/painel.md`](docs/painel.md).

[![Painel do Radar do Diário Oficial no Tableau Public](docs/img/painel-tableau.png)](https://public.tableau.com/app/profile/jo.o.pedro.rodrigues8466/viz/RadardoDirioOficialdeMontesClaros/Painel)

## O que já funciona e o que falta

| Parte | Situação |
|---|---|
| Coleta das edições (pausa de 5 s, User-Agent identificado, manifesto com SHA-256) | feito |
| Extração do texto em ordem de leitura, sem cabeçalhos e rodapés | feito |
| Separação de cada edição em atos, com tipo, número, ano e órgão (por regras) | feito, com taxa de acerto medida |
| PostgreSQL com migrações em SQL puro e carga idempotente | feito |
| Busca em português, com e sem acento, com ranking, trecho e filtros (`radar buscar`) | feito |
| Consultas do painel em `sql/` e exportação para CSV (`radar exportar`) | feito |
| Valor dos contratos | ainda não extraído ([D017](docs/DECISOES.md)) |
| Painel no Tableau Public ([link](https://public.tableau.com/app/profile/jo.o.pedro.rodrigues8466/viz/RadardoDirioOficialdeMontesClaros/Painel)) | feito |
| Páginas com texto ilegível no PDF (recuperar por OCR) | planejado |
| API (FastAPI) | planejado |
| Site (React + TypeScript) | planejado |
| Classificação temática e resumo por LLM, avaliados contra atos rotulados à mão | planejado |
| Alertas por e-mail e Telegram | planejado |
| Hospedagem na AWS | planejado |

## Tecnologias

| Área | Tecnologias |
|---|---|
| Coleta e extração | Python 3.12, uv, httpx, selectolax, PyMuPDF (pdfplumber para comparação) |
| Banco e busca | PostgreSQL 16, psycopg 3, migrações em SQL puro, `tsvector` com `unaccent`, índice GIN |
| Qualidade | pytest, ruff, mypy (strict), GitHub Actions com PostgreSQL em contêiner |
| Ambiente | Docker, docker compose |

## Resultados medidos

Tudo abaixo vem de execuções sobre 20 edições reais (07/11 a 05/12/2026, 186 páginas).

### Extração

Detalhes, edição por edição, em [`docs/viabilidade.md`](docs/viabilidade.md).

| Métrica | Valor |
|---|---|
| Tempo de extração (texto + limpeza + ordem de leitura) | 0,078 s por página |
| Cabeçalhos e rodapés removidos | 724 linhas (~3,9 por página) |
| Páginas com o texto do PDF ilegível (fonte sem mapa de caracteres) | **32 de 186, em 7 edições**, ainda não recuperadas |
| Texto igual entre PyMuPDF e pdfplumber (edições sem páginas ilegíveis) | 99,1% em média |

### Separação em atos

As 20 edições viraram **482 atos**, sem nenhuma edição com falha na carga. Por órgão:
Prefeitura 397, Câmara 43, MCTRANS 26, PREVMOC 12, ESURB 4. Os tipos mais comuns são
licitação (72), aditivo (60), decreto (57), portaria (49) e resultado de licitação (40).

Para medir o acerto, anotei à mão 12 páginas sorteadas (uma por edição, 50 atos) em
[`avaliacao/segmentacao/rotulos.json`](avaliacao/segmentacao/rotulos.json). A primeira medição
foi feita antes de qualquer ajuste. Depois corrigi as regras que a amostra apontou, então o
segundo número é otimista: a mesma amostra mediu e guiou a correção ([D014](docs/DECISOES.md)).

| Métrica | Antes do ajuste | Depois do ajuste |
|---|---|---|
| Precisão (atos encontrados que são atos de verdade) | 86% | 88% (46/52) |
| Cobertura (atos anotados que foram encontrados) | 88% | 92% (46/50) |
| Tipo certo | 89% | 100% (46/46) |
| Número e ano certos | 84% (37/44) | 96% (44/46) |
| Órgão certo | 100% | 100% (46/46) |

Os erros que sobraram, por tipo:

- **Atos grudados:** três contratos da ESURB não têm título próprio, só o nome da empresa em
  texto normal ("ESURB – Empresa Municipal de Serviços…"), e ficaram dentro do ato anterior.
- **Atos partidos:** itens de uma mesma publicação viraram atos separados: dois termos de
  execução cultural de um extrato, a linha "PREGÃO Nº 36/2026" em negrito dentro de um extrato de contrato e dois anexos de um edital de
  processo seletivo que repetem o título. Pela regra da anotação, cada publicação é um ato só.
- **Colunas misturadas:** dois blocos de título em negrito, lado a lado, foram lidos
  intercalados linha a linha. O termo de homologação saiu com o título
  "NOS TERMOS DA LEI Nº 14.399/2022 (PNAB),", e conta ao mesmo tempo como não encontrado e
  como encontrado a mais.
- **Número não achado:** dois atos em que o número vem abaixo do título numa forma que as
  regras não leem ("Acordo de Cooperação 02/2026", "Processo 489/2026").

### Busca

`radar buscar` usa a busca textual do PostgreSQL com as análises `portuguese` e sem acento no
mesmo índice, título com peso maior que o corpo ([D018](docs/DECISOES.md)). Contagens reais nas
20 edições:

| Termo | Atos |
|---|---|
| `licitação` | 168 |
| `licitações` | 150 |
| `licitacao` (sem acento) | 103 |
| `dispensa de licitação` | 26 |
| `fomento` | 35 |
| `nomeação` | 7 |
| `nomeação or nomeado or nomeada` | 57 |

A busca sem acento ainda perde plurais e flexões, porque o radical sai diferente. "nomeação" e
"nomeado" também têm radicais diferentes, por isso a busca com `or` acha muito mais.

Saída real (trechos encurtados):

```
$ uv run radar buscar "dispensa de licitação" --limite 2
26 ato(s) encontrado(s) para "dispensa de licitação" (mostrando 2)

1. 2026-11-18 · edição 3179 · p. 1 · licitacao 494/2026 · Prefeitura Municipal
   Aviso de Dispensa Eletrônica de Licitação
   PREFEITURA MUNICIPAL DE MONTES CLAROS Aviso de «Dispensa» Eletrônica de «Licitação» Processo nº. 494/2026 …

2. 2026-11-24 · edição 3182 · p. 6 · licitacao 496/2026 · Prefeitura Municipal
   Aviso de Dispensa Eletrônica de Licitação
   PREFEITURA MUNICIPAL DE MONTES CLAROS Aviso de «Dispensa» Eletrônica de «Licitação» Processo nº. 496/2026 …
```

```
$ uv run radar buscar "nomeação" --limite 2
7 ato(s) encontrado(s) para "nomeação" (mostrando 2)

1. 2026-11-24 · edição 3182 · p. 6 · portaria 11/2026 · Prefeitura Municipal
   PORTARIA/SMDS Nº 11, DE 23 DE NOVEMBRO DE 2026 DISPÕE SOBRE A NOMEAÇÃO DOS
   PORTARIA/SMDS Nº 11, DE 23 DE NOVEMBRO DE 2026 DISPÕE SOBRE A «NOMEAÇÃO» DOS …

2. 2026-11-28 · edição 3186 · p. 2 · portaria 12/2026 · Prefeitura Municipal
   PORTARIA/SMDS Nº 12, DE 26 DE NOVEMBRO DE 2026 DISPÕE SOBRE A NOMEAÇÃO DOS REPRESENTANTES …
   … DISPÕE SOBRE A «NOMEAÇÃO» DOS REPRESENTANTES DA SOCIEDADE CIVIL PARA O CONSELHO MUNICIPAL …
```

O primeiro resultado de `fomento` é justamente o termo de homologação com título errado
(veja os erros acima): o erro de separação aparece na busca.

### Dados do painel

Cada pergunta do painel é uma consulta comentada em [`sql/`](sql) (atos por mês e tipo, por
órgão e ano, termos mais frequentes por mês, edições e atos). `radar exportar` grava os CSVs em
`exports/`. Só uma amostra de 15 linhas por arquivo fica no git, em
[`exports/amostra/`](exports/amostra), e as colunas estão descritas em
[`exports/LEEME.md`](exports/LEEME.md).

O projeto tem 127 testes automatizados. Os de banco rodam contra um PostgreSQL 16 no CI.

## Como rodar do zero

Requer Python 3.12, [uv](https://docs.astral.sh/uv/) e Docker.

```bash
git clone https://github.com/joaordpx/radar-diario-moc.git
cd radar-diario-moc
cp .env.example .env              # troque a senha nas três linhas que a usam
docker compose up -d              # PostgreSQL 16 com os bancos radar e radar_test

cd backend
uv sync
uv run python -m radar.coleta --limite 20   # baixa as 20 edições mais recentes (5 s entre requisições)
uv run python -m radar.extracao             # extrai o texto para data/extraido
uv run radar migrar                         # cria as tabelas e o índice de busca
uv run radar carregar                       # separa os atos e grava no banco (pode rodar de novo)
uv run radar buscar "dispensa de licitação" --tipo licitacao --de 2026-11-01
uv run radar exportar                       # CSVs em exports/ (--amostra 15 para a amostra do git)
uv run python -m radar.segmentacao.avaliacao  # taxa de acerto contra a amostra anotada
```

Os números da seção anterior dependem das edições baixadas: com outras datas, os resultados
mudam. Filtros da busca: `--tipo`, `--orgao`, `--de`, `--ate` e `--limite`.

Lint, tipos e testes, os mesmos que rodam no CI a cada push:

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

Sem `RADAR_TEST_DATABASE_URL` no `.env`, os testes de banco são pulados. O banco precisa ter
locale UTF-8 (o do `docker compose` tem): com locale `C`, títulos em maiúsculas acentuadas
somem da busca, e `radar migrar` avisa disso.

## Decisões

As escolhas de projeto, com as alternativas descartadas, estão em
[`docs/DECISOES.md`](docs/DECISOES.md). As da separação em atos, da busca e do painel são as
D013 a D018.

## Fonte dos dados e coleta responsável

Os dados vêm do [Diário Oficial Eletrônico de Montes Claros](https://diariooficial.montesclaros.mg.gov.br),
que é público. A coleta se identifica pelo User-Agent, com o nome do projeto e o link deste
repositório. Ela espera pelo menos 5 s entre requisições, baixa cada PDF uma única vez e, no
uso diário, só busca a edição nova. Os PDFs não ficam no repositório, com exceção de uma edição
usada nos testes.

## Licença

O código está sob a licença [MIT](LICENSE).
