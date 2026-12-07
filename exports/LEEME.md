# Exports — dicionário de colunas

Gerados por `radar exportar` a partir das consultas em [`sql/`](../sql) (cada arquivo diz no
topo a pergunta que responde). Só a pasta [`amostra/`](amostra) — as 15 primeiras linhas de
cada arquivo, `radar exportar --amostra 15` — fica no git; os CSVs completos são gerados de
novo a cada execução.

Formato de todos os arquivos:

- UTF-8 sem BOM, separador vírgula, aspas só quando preciso, quebra de linha `\n`;
- datas em ISO (`AAAA-MM-DD`); `mes` é o primeiro dia do mês (`2026-11-01`);
- célula vazia = sem valor (nulo); booleanos como `true`/`false`;
- ordem fixa (a do `ORDER BY` da consulta): rodar de novo sobre o mesmo banco dá o mesmo arquivo;
- nenhum arquivo traz o texto integral dos atos nem o título.

## `atos.csv` — um ato por linha

| coluna | tipo | descrição |
|---|---|---|
| `data` | data | data da edição em que o ato saiu |
| `edicao` | inteiro | número da edição (lido do cabeçalho do PDF; vazio se não achado) |
| `ordem` | inteiro | posição do ato na edição (1, 2, …); `data` + `edicao` + `ordem` identificam o ato |
| `pagina_inicial` | inteiro | página do PDF onde o ato começa |
| `tipo` | texto | tipo tirado do título; valores em `docs/DECISOES.md`, D013 |
| `numero` | texto | número do ato sem pontos e sem zeros à esquerda (`1157`); vazio se o título não traz |
| `ano` | inteiro | ano do número do ato (pode ser diferente do ano da edição) |
| `orgao` | texto | entidade que publica: Prefeitura Municipal, Câmara Municipal, MCTRANS, PREVMOC, ESURB |
| `caracteres` | inteiro | tamanho do ato no texto extraído |

## `atos_por_mes_tipo.csv`

| coluna | tipo | descrição |
|---|---|---|
| `mes` | data | primeiro dia do mês da edição |
| `tipo` | texto | tipo do ato |
| `atos` | inteiro | quantidade de atos (só aparecem combinações com pelo menos 1) |

## `atos_por_orgao_ano.csv`

| coluna | tipo | descrição |
|---|---|---|
| `ano` | inteiro | ano da edição |
| `orgao` | texto | um dos 15 órgãos com mais atos no período todo |
| `atos` | inteiro | quantidade de atos |

## `termos_por_mes.csv`

| coluna | tipo | descrição |
|---|---|---|
| `mes` | data | primeiro dia do mês da edição |
| `posicao` | inteiro | 1 a 30, por `atos` e depois `ocorrencias` |
| `termo` | texto | palavra em minúsculas, com acento, sem stopwords e com 3+ letras |
| `ocorrencias` | inteiro | quantas vezes aparece no mês |
| `atos` | inteiro | em quantos atos diferentes aparece no mês |

## `edicoes.csv`

| coluna | tipo | descrição |
|---|---|---|
| `data` | data | data da edição |
| `edicao` | inteiro | número da edição |
| `extra` | booleano | edição extra |
| `paginas` | inteiro | páginas do PDF |
| `paginas_ilegiveis` | inteiro | páginas com texto mal decodificado ou sem texto, que ficaram fora (D012) |
| `atos` | inteiro | atos encontrados na edição |

## O que não está aqui

Valores de contratos. Os extratos trazem "Valor: R$ …", mas um extrato pode listar vários
contratos, valor mensal e global, e tabelas lidas coluna a coluna; sem uma amostra conferida
que mostre a extração confiável, o número ficaria fora (`docs/DECISOES.md`).
