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

## D005 — Data da edição vem do texto do link, não da URL

- **Contexto:** no índice (06/12/2026, 1.493 links de edição), 9 links têm data na URL diferente da data no texto. Ex.: URL `/2024/outubro/diario-oficial-eletronico-16112023` com texto "16/10/2024". Há também 43 edições extras e formatos antigos ("25-10-22- Edição Extra").
- **Decisão:** a data e a marca de "edição extra" vêm do texto do link; a URL é só um identificador (e dá nome ao arquivo no cache).
- **Alternativas:** extrair da URL (errado nos 9 casos); conferir com a data impressa no PDF (fica para a extração — será a validação final).

## D006 — URL do PDF lida da página da edição, não montada a partir da data

- **Contexto:** o link da edição responde 200 com HTML; o "redirecionamento" é um `window.location = '...pdf'` em JavaScript.
- **Decisão:** baixar a página da edição e extrair a URL do PDF com regex.
- **Alternativas:** montar a URL pelo padrão `.../{AAAA}/{mes3}-{AA}/DiarioOficialEletronico{DD-MM-AA}.pdf` — economiza 1 requisição por edição, mas quebra nas extras e nos nomes com carimbo de hora. Como o cache faz essa requisição acontecer uma única vez por edição, a robustez vale mais.

## D007 — Coleta educada: pausa, User-Agent, cache e escrita atômica

- **Decisão:** cliente HTTP próprio (`ClienteEducado`) com pausa mínima entre o fim de uma resposta e a próxima requisição (padrão 5 s; na primeira versão a pausa contava de início a início, e o log da coleta real mostrou uma requisição saindo 0,3 s depois do índice, cujo download levou ~5 s), User-Agent com nome do projeto e contato, até 3 tentativas em erros temporários. PDF existente no disco = nenhuma requisição. Download grava em `.parcial` e renomeia no fim. Manifesto JSONL com URL, SHA-256 e tamanho.
- **Por quê:** o `robots.txt` do portal bloqueia `/upload`; os PDFs ficam em outro host, mas respeitamos a intenção. O relógio e o `sleep` são injetáveis para testar a pausa sem esperar de verdade.

## D008 — Unidade de extração: linha do PyMuPDF (não bloco, não palavra)

- **Contexto:** `page.get_text("dict")` devolve bloco → linha → span, cada um com bbox. Na edição de 05/12/2026 alguns blocos juntam células de tabela de colunas diferentes (ex.: número da etapa e descrição numa caixa só).
- **Decisão:** trabalhar com linhas; cada `Linha` guarda bbox, texto, negrito (flag 16 ou "Bold" no nome da fonte) e tamanho. Só `leitor_pymupdf.py` importa o PyMuPDF.
- **Alternativas:** blocos (menos itens, mas agrupamento errado em tabelas); palavras (`"words"`, granular demais e sem informação de fonte).

## D009 — Ordem de leitura por XY-cut recursivo com detecção de "vales"

- **Contexto:** o briefing falava em 3 colunas, mas o PDF real tem **4 colunas** de ~155 pt, margens espelhadas (ímpares começam em x≈71, pares em x≈57) e caixas que ocupam 2+ colunas.
- **Decisão:** XY-cut: corta na vertical onde não há nenhuma linha; se uma caixa larga atravessa a calha, acha a calha como *vale* da cobertura no eixo x (menos da metade do pico dos dois lados), separa as linhas largas e lê a região em faixas de cima para baixo.
- **Alternativas:** posições fixas de coluna (quebram nas páginas pares e nas caixas largas); `sort=True` do PyMuPDF (ordena por y e x, mistura colunas); limiar fixo de 25% da cobertura máxima para achar calhas (primeira versão — falhou no teste sintético com caixa grande).
- **Limitação conhecida:** tabelas densas (ex.: lista de autuações do MCTRANS, 17/11/2026) são lidas coluna por coluna da tabela, perdendo a associação por linha. Para busca textual serve; para extração de campos de tabela, não.

## D010 — Cabeçalho/rodapé = texto repetido na mesma altura, em faixas estreitas

- **Decisão:** texto normalizado (dígitos → `#`) que se repete em ≥ metade das páginas, na mesma altura (±4 pt), nos 7,5% de cima ou 6% de baixo; mais número de página e o padrão conhecido do cabeçalho (necessário na página 1, onde ele fica sob o logotipo).
- **Por quê das faixas estreitas:** com 20%, "EXTRATO DE TERMO ADITIVO" foi removido por engano — dois atos começavam na mesma altura nas páginas 2 e 4.

## D011 — PyMuPDF como biblioteca principal; pdfplumber fica só como comparação

- **Contexto:** as duas bibliotecas passaram pelo mesmo pipeline (limpeza + XY-cut) nas 20 edições; muda só o leitor. Números em `docs/viabilidade.md`.
- **Decisão:** PyMuPDF.
- **Por quê:**
  - é ~8× mais rápido na leitura (0,072 s × 0,574 s por página);
  - nas edições com texto bom, o conteúdo é praticamente o mesmo (diferenças de 1–2% são tokenização da pontuação e um cabeçalho que o meu adaptador do pdfplumber partiu);
  - o pdfplumber não resolve nenhum dos dois problemas reais encontrados: fontes sem ToUnicode (ele devolve `(cid:N)`) e tabelas sem grade (nenhuma das duas extrai linha a linha com a configuração padrão).
- **O que o pdfplumber faria melhor:** o modelo dele (caracteres + `extract_words` + depuração visual) é mais transparente para tabelas. Se as tabelas virarem prioridade, reavaliar.

## D012 — Detectar páginas com texto mal decodificado em vez de confiar na premissa "PDF com texto"

- **Contexto:** 31 de 185 páginas com texto (16,8%), em 6 das 20 edições, têm fontes embutidas sem mapeamento Unicode correto. Visualmente a página está perfeita; o texto extraído sai trocado (`V]^]paVS` = "DEFERIDA"; dígitos também).
- **Decisão:** heurística por palavra (`qualidade.py`) marca a página como ilegível se mais de 5% das palavras forem suspeitas. O limiar veio da distribuição real, que é bimodal: 154 páginas < 1%, nenhuma entre 1% e 10%, 31 páginas ≥ 10%.
- **Próximo passo (a decidir):** OCR (Tesseract, `por`) só nas páginas marcadas, ou reconstruir o mapeamento das fontes. Sem isso, essas páginas não entram na busca.
- **Limitação:** a heurística mede a página, não o trecho; e um embaralhamento só com letras (sem símbolos) pode escapar.

## D013 — Separar atos por regras sobre o título, não por modelo

- **Contexto:** cada ato começa com um título que diz o tipo (`DECRETO`, `EXTRATO DE CONTRATO`, `Aviso de Licitação`…), muitas vezes logo abaixo de um cabeçalho de órgão (`PREFEITURA MUNICIPAL DE / MONTES CLAROS – MG`, `MCTRANS`, `Município de Montes Claros – MG / Procuradoria-Geral`). Nem todo título está em negrito: `Extrato de Ratificação nº. 1157/2026` e `Decreto nº 5419, 09 de novembro de 2026` vêm em texto normal.
- **Decisão:** módulo `radar.segmentacao` com regras:
  - título em negrito vale por prefixo (`EXTRATO…`, `PORTARIA…`); título sem negrito só com padrão estrito (`Decreto nº N, DD de mês de AAAA` na linha inteira), porque o corpo dos atos cita outros atos (`…constituída pela Portaria nº 044/2026…`);
  - um título só abre ato novo fora do cabeçalho do ato anterior (título em várias linhas);
  - as linhas de órgão logo acima do título entram no ato; cabeçalho de órgão sem título embaixo não abre ato (o `MCTRANS` se repete no topo das páginas de lista);
  - palavra solta em negrito no meio do texto justificado (`## PREGÃO`) não é título, salvo `DECRETO`, `HOMOLOGAÇÃO` etc., que aparecem sozinhos de verdade;
  - o sumário e o quadro de expediente da página 1 saem antes, porque o quadro cai no meio do primeiro ato.
- **tipo** sai do título, numa taxonomia de 17 valores (`decreto`, `portaria`, `lei`, `resolucao`, `contrato`, `aditivo`, `ata_registro_precos`, `ratificacao`, `licitacao`, `resultado_licitacao`, `decisao`, `notificacao`, `edital`, `termo`, `extrato`, `errata`, `outro`). Nomeação não é tipo: aparece dentro de decretos e portarias e se acha pela busca.
- **número e ano:** primeiro número identificador do bloco de título (`EXTRATO 244/2026`, `Nº 1157/2026`, `LEI 6.049, DE … DE 2026`).
- **órgão:** a entidade que publica (Prefeitura, Câmara, MCTRANS, PREVMOC, ESURB), tirada do cabeçalho; ato sem cabeçalho herda o órgão do ato anterior. Secretarias não são separadas: o nome delas está no corpo, sem posição fixa.
- **Alternativas:** classificador treinado ou LLM (planejado para a classificação temática, não para achar fronteiras: precisaria de rótulos que não existem); separar só por negrito (perderia os títulos em texto normal).

## D014 — Medir a separação numa amostra anotada à mão, antes e depois do ajuste

- **Decisão:** `avaliacao/segmentacao/rotulos.json` guarda 12 páginas sorteadas (uma por edição, 12 edições, semente 2026) com os atos anotados lendo o texto extraído; `python -m radar.segmentacao.avaliacao` compara.
- **Honestidade da medida:** a primeira medição foi feita antes de qualquer ajuste guiado pela amostra. Depois corrigi regras que ela apontou (número em linha sem negrito abaixo do título, `LEI 6.049` sem "nº", portaria sem negrito, `EXTRATO DE RETIFICAÇÃO` → errata). O segundo número é otimista, porque a amostra que mediu também guiou a correção. Os dois estão no README.
- **Critério de ato:** uma publicação, do título à assinatura. Itens dentro de uma publicação (vários termos de execução cultural num mesmo extrato) não contam como atos separados — o segmentador às vezes os separa, e isso conta como erro.

## D015 — Consultas do painel como SQL comentado em `sql/`, exportadas para CSV

- **Decisão:** cada pergunta do painel é um `SELECT` em `sql/<nome>.sql`, com a pergunta no comentário do topo; `radar exportar` roda todos e grava `exports/<nome>.csv`. Não criei `VIEW`s no banco: o arquivo é a fonte, roda igual no `psql` e não precisa de migração a cada ajuste.
- **Formato:** UTF-8 sem BOM, vírgula, `\n`, datas ISO, vazio = nulo, ordem fixa. Sem texto integral nem título. Chave do ato = (data, edição, ordem); o `id` interno muda quando a edição é recarregada (D016).
- **Versionamento:** `exports/*.csv` no `.gitignore`; entram só `exports/amostra/` (15 linhas por arquivo) e `exports/LEEME.md` (dicionário de colunas).
- **Termos por mês:** palavras em minúsculas, sem stopwords (`to_tsvector('portuguese', palavra)` vazio) e com 3+ letras, ordenadas por em quantos atos aparecem. Ordenar só por ocorrências punha no topo "mcz", prefixo dos autos do MCTRANS repetido ~1.400 vezes em 7 atos.
- **Órgãos (top 15):** hoje só há 5 entidades (D013); a consulta já corta em 15 para quando as secretarias forem separadas.

## D016 — Carga idempotente: chave no SHA-256 do PDF, regravação dos atos na mesma transação

- **Decisão:** `edicoes` tem `UNIQUE (hash_sha256)` e `UNIQUE (url_pdf)`; `atos` tem `UNIQUE (edicao_id, ordem)`. A carga compara o que já está no banco (metadados + atos) com a separação nova: se é igual, não escreve; se mudou, faz upsert da edição, apaga e regrava os atos dela numa transação só.
- **Por quê:** é a forma mais simples de reprocessar quando a regra de separação muda sem deixar atos órfãos ou duplicados. O custo é o `id` dos atos não ser estável entre recargas — por isso os CSVs usam (data, edição, ordem).
- **Falhas:** cada edição tem seu `try`: sem registro no manifesto da coleta ou JSON quebrado → aviso no log, a edição vai para a lista de falhas e as outras seguem. O comando sai com código 1 se houve falha.

## D017 — Valores de contratos ficam de fora por enquanto

- **Contexto:** os extratos trazem "Valor: R$ …", mas um mesmo extrato lista vários contratos (P0432/26-01, -02, -03), mistura valor mensal e global, repete o valor por extenso, e as tabelas densas são lidas coluna a coluna (D009).
- **Decisão:** não extrair valor agora. A tarefa pedia o valor só se a extração fosse confiável e medida numa amostra; para isso falta anotar uma amostra própria. Prefiro não ter a coluna a ter uma coluna com número errado num painel.

## D018 — Busca com e sem acento no mesmo índice; banco com locale UTF-8

- **Contexto 1:** com `unaccent` antes do radical (`pt_sem_acento`, migração 001), o stemmer do português perde a regra que depende do acento: "licitação" → `licitaca`, "licitações" → `licitaco`. Singular e plural deixam de se achar.
- **Contexto 2:** o PostgreSQL local foi criado primeiro com locale `C`, em que `lower('Ç')` não muda e `to_tsvector('portuguese', 'LICITAÇÃO')` vira `licitaÇÃ`: os títulos em caixa alta saíam da busca.
- **Decisão:** a migração 002 guarda no `texto_tsv` as duas análises (`portuguese` e `pt_sem_acento`); a busca junta as duas consultas com OR. Banco criado com locale UTF-8 (`pt-BR` no Windows; o `docker-compose` usa o padrão da imagem, `en_US.utf8`). `radar migrar` avisa e um teste de banco falha se o locale não converter maiúsculas acentuadas.
- **Medido nas 20 edições:** "licitação" acha 168 atos, "licitações" 150 e "licitacao" (sem acento) 103 — sem acento ainda perde plurais e flexões, porque o radical sai diferente. A tarefa citava `websearch_to_tsquery('portuguese', …)`: a consulta com `portuguese` continua lá, somada à sem acento.
- **Nomeações:** "nomeação" acha 7 atos; "nomeação or nomeado or nomeada" acha 57, porque o radical de "nomeação" (`nomeaçã`) é diferente do de "nomeado" (`nom`).
