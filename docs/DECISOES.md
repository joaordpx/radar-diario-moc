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
