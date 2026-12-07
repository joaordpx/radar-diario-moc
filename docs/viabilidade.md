# Marco 0 — Teste de viabilidade

> **Status: preliminar.** Números reais medidos em 06/12/2026. Itens marcados como *pendente* ainda não foram medidos.

## Amostra

- 20 edições mais recentes do índice (07/11/2026 a 05/12/2026), baixadas com 5 s de pausa: 41 requisições, 0 erros, 18 MB.
- Índice: 1.492 edições listadas desde 2021.

## Fonte

| Achado | Detalhe |
|---|---|
| Datas divergentes | 9 links do índice têm data na URL ≠ data no texto (D005) |
| Edições extras | 43 links com "Edição Extra", em vários formatos |
| Redirecionamento | Feito por JavaScript, não por HTTP (D006) |
| Layout | **4 colunas**, não 3; margens espelhadas; caixas de 2+ colunas (D009) |

## Extração com PyMuPDF (resultado de `python -m radar.extracao`)

| Métrica | Valor |
|---|---|
| Páginas | 186 (mín. 2, máx. 22 por edição) |
| Linhas de texto (após limpeza) | 78.396 |
| Linhas de cabeçalho/rodapé removidas | 724 (~3,9 por página) |
| Páginas sem texto após a limpeza | 1 de 186 (0,5%) — um auto de infração escaneado, colado como imagem (24/11/2026, pág. 8) |
| Tempo total / por página | 14,5 s / 0,078 s (notebook pessoal, Windows; inclui limpeza e ordenação) |
| Linhas candidatas a título (negrito + caixa alta) | 3.198 |

**Atenção ao número de títulos:** 3.198 são *linhas*, não atos. Um título pode ocupar 2–3 linhas, e linhas como "PREFEITURA MUNICIPAL DE" (nome do órgão) também são negrito + caixa alta. A precisão só pode ser medida com rótulos (Marco 1).

## Ordem de leitura

- Verificada por teste automatizado na página 2 da edição de 05/12/2026 (coluna 1 → coluna 2 → caixa larga → coluna 3 → coluna 4).
- Inspeção visual de tabela densa (17/11/2026, pág. 4): lida coluna a coluna da tabela — limitação registrada em D009.

## Pendente

- [ ] Comparação com pdfplumber (tempo, texto extraído, tabelas).
- [ ] Inspeção visual de mais páginas para estimar erros de ordem de leitura.
- [ ] Decisão final da biblioteca.
