# Radar do Diário Oficial de Montes Claros

> O Diário Oficial de Montes Claros (MG) sai todo dia num PDF de 4 colunas, sem busca decente.
> Este projeto baixa cada edição, separa os atos e vai permitir buscar e receber alertas sobre eles.

[![CI](https://github.com/joaordpx/radar-diario-moc/actions/workflows/ci.yml/badge.svg)](https://github.com/joaordpx/radar-diario-moc/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python%203.12-3776AB?style=flat&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL%2016-4169E1?style=flat&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)
![Status](https://img.shields.io/badge/status-em%20desenvolvimento-yellow?style=flat)

O diário publica licitações, contratos com valores, nomeações, exonerações, decretos e editais
da prefeitura. Quem precisa acompanhar isso (jornalistas, vereadores, fornecedores, escritórios
de contabilidade e cidadãos) hoje abre o PDF do dia e lê tudo. A ideia é que cada ato vire um
registro pesquisável, com tipo, órgão, valor e empresa, e que dê para receber um aviso quando
aparecer, por exemplo, "pavimentação" ou o nome de um bairro.

**Situação atual:** a coleta e a extração do texto funcionam e foram medidas em 20 edições reais
(Marco 0). Ainda não há site no ar. O roteiro completo está em [Próximos passos](#próximos-passos).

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

A separação em atos e a acurácia da IA ainda não foram medidas. Elas entram aqui quando
forem, com os números reais, mesmo que ruins.

## A premissa que não se confirmou

O plano partia de que o PDF é digital, com texto extraível, e não precisaria de OCR. Isso vale
para a maior parte das páginas, mas não para todas.

Em 6 das 20 edições, algumas páginas têm fontes embutidas **sem o mapeamento para Unicode**. O
PDF desenha as letras certas, e a página aparece perfeita na tela. Só que o texto extraído sai
trocado:

| Na tela | PyMuPDF extrai | pdfplumber extrai |
|---|---|---|
| DEFERIDA | `V]^]paVS` | `+(cid:25)4(cid:25).,+(cid:2)(cid:1)` |

É uma substituição letra a letra (V=D, ]=E, ^=F, p=R...), e os números também saem trocados.
Sem tratamento, essas páginas nunca apareceriam numa busca. Na edição de 28/11/2026, foram 14
das 16 páginas, entre elas tabelas de candidatos de um processo seletivo.

Para medir o tamanho do problema, escrevi um detector ([`qualidade.py`](backend/src/radar/extracao/qualidade.py))
que marca palavras suspeitas: letras misturadas com símbolos, minúscula seguida de maiúscula ou
códigos `(cid:N)`. A distribuição por página saiu bem separada:

| Palavras suspeitas na página | Páginas |
|---|---|
| menos de 1% | 154 |
| entre 1% e 10% | **0** |
| 10% ou mais | 31 |

Como não há nada no meio, o limiar de 5% separa os dois grupos sem ambiguidade. Conferi as
páginas mais perto do limite à mão, e todas estavam de fato embaralhadas. O próximo passo é
testar OCR só nessas páginas.

## Outras coisas que os dados mostraram

- **São 4 colunas, não 3.** Elas têm ~155 pt cada, e as margens mudam entre páginas pares e
  ímpares. Algumas caixas, como tabelas e avisos, ocupam 2 colunas.
- **A data da URL nem sempre é a data da edição.** Em 9 dos 1.492 links do índice, a data da
  URL não bate com a do texto do link. Por exemplo, `.../2024/outubro/...-16112023` é a edição
  de 16/10/2024. A data vem do texto.
- **O link da edição não redireciona de verdade.** Ele responde com uma página HTML que troca de
  endereço por JavaScript (`window.location`). A URL do PDF é lida de dentro dessa página.
- **A pausa entre downloads estava errada na primeira versão.** Ela contava a partir do início
  da requisição anterior. Como o índice leva ~5 s para baixar, a requisição seguinte saía 0,3 s
  depois. O log da coleta real mostrou isso, e agora a pausa conta a partir do fim da resposta.
- **Uma regra de limpeza apagava títulos de atos.** Dois atos começavam na mesma altura nas
  páginas 2 e 4, e a regra os tratou como cabeçalho repetido. O teste com um PDF real pegou o
  erro. Agora só textos repetidos na faixa estreita do topo e do rodapé contam como cabeçalho.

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

## PyMuPDF ou pdfplumber?

As duas bibliotecas passaram pelo mesmo pipeline de limpeza e ordem de leitura. Só mudou quem
lê o PDF.

| | PyMuPDF | pdfplumber |
|---|---|---|
| Leitura por página | **0,072 s** | 0,574 s (~8× mais lento) |
| Fontes sem Unicode | letras trocadas | códigos `(cid:N)` |
| Tabela sem linhas de grade (17/11, pág. 4) | não separa as linhas | não acha a tabela |

Nas 14 edições sem páginas ilegíveis, 99,1% das palavras saem iguais nas duas. A diferença vem
da pontuação: o pdfplumber separa a vírgula quando a fonte muda no meio da palavra. Escolhi o
PyMuPDF: o texto é praticamente o mesmo, ele é bem mais rápido, e o pdfplumber não resolve
nenhum dos dois problemas reais.

## Como rodar

Requer Python 3.12 e [uv](https://docs.astral.sh/uv/). Docker só será necessário a partir do
banco de dados (Marco 2).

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
  viabilidade.md     números do Marco 0, edição por edição
  ARQUITETURA.md
docker-compose.yml   PostgreSQL 16 para desenvolvimento
```

As decisões técnicas, com as alternativas consideradas, estão em
[`docs/DECISOES.md`](docs/DECISOES.md).

## Limitações

- **31 páginas ilegíveis** (16,8% das que têm texto) ficam fora da busca até eu tratar as
  fontes sem Unicode.
- **Tabelas sem linhas de grade** são lidas coluna por coluna (todas as placas, depois todas as
  notificações), o que desfaz a correspondência entre os campos de uma mesma linha. Para a busca
  por texto isso funciona, mas para extrair campos não.
- **A ordem de leitura** tem teste automático em uma página real e foi conferida visualmente em
  poucas outras. Ainda não sei a taxa de erro numa amostra maior.

## Próximos passos

- [x] **Marco 0:** viabilidade da coleta e da extração ([relatório](docs/viabilidade.md))
- [ ] OCR só nas páginas ilegíveis, com medição do ganho
- [ ] **Marco 1:** separar cada edição em atos, com precisão e cobertura medidas em edições rotuladas à mão
- [ ] **Marco 2:** PostgreSQL com busca textual em português, API FastAPI e histórico de 2025–2026
- [ ] **Marco 3:** site em React + TypeScript, deploy na AWS e coleta diária automática
- [ ] **Marco 4:** classificação e extração de campos com LLM, comparadas com regras simples em ~150 atos rotulados (acurácia, F1, custo e latência)
- [ ] **Marco 5:** alertas por e-mail com confirmação de cadastro, respeitando a LGPD

## Fonte dos dados e coleta responsável

Os dados vêm do [Diário Oficial Eletrônico de Montes Claros](https://diariooficial.montesclaros.mg.gov.br),
que é público. A coleta se identifica pelo User-Agent, com o nome do projeto e o link deste
repositório. Ela espera pelo menos 5 s entre requisições, baixa cada PDF uma única vez e, no
uso diário, só busca a edição nova. Os PDFs não ficam no repositório, com exceção de uma edição
usada nos testes.

Montes Claros ainda não está coberta pelo [Querido Diário](https://github.com/okfn-brasil/querido-diario),
da Open Knowledge Brasil. Contribuir com o raspador de lá está nos planos.

## Licença

O código está sob a licença [MIT](LICENSE).
