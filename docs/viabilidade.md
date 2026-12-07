# Marco 0 — Teste de viabilidade

> Números reais medidos em 06/12/2026, num notebook pessoal com Windows. Tempos variam entre execuções; as proporções são o que importa.

## Conclusão

**Viável, com duas ressalvas sérias.**

1. A extração com PyMuPDF + XY-cut funciona bem nas páginas com texto bom: rápida (0,07 s/página), ordem de leitura correta nos casos testados, cabeçalhos removidos.
2. **Ressalva 1 — 16,8% das páginas com texto têm a camada de texto quebrada** (fontes sem mapeamento Unicode correto). Sem OCR ou correção, esse conteúdo não entra na busca. Isso contradiz a premissa inicial "PDF digital, sem necessidade de OCR".
3. **Ressalva 2 — tabelas sem linhas de grade** são lidas coluna por coluna, perdendo a associação por linha. Nenhuma das duas bibliotecas resolve isso com a configuração padrão.
4. **Biblioteca escolhida: PyMuPDF** (D011). O pdfplumber dá praticamente o mesmo texto, ~8× mais devagar, e não resolve nenhuma das ressalvas.

## Amostra

- 20 edições mais recentes do índice (07/11/2026 a 05/12/2026), baixadas com 5 s de pausa: 41 requisições, 0 erros, 18 MB, 186 páginas.
- Índice: 1.492 edições listadas desde 2021.

## Fonte

| Achado | Detalhe |
|---|---|
| Datas divergentes | 9 links do índice têm data na URL ≠ data no texto (D005) |
| Edições extras | 43 links com "Edição Extra", em vários formatos |
| Redirecionamento | Feito por JavaScript, não por HTTP (D006) |
| Layout | **4 colunas**, não 3; margens espelhadas; caixas de 2+ colunas (D009) |

## Extração com PyMuPDF (`python -m radar.extracao`)

| Métrica | Valor |
|---|---|
| Páginas | 186 (mín. 2, máx. 22 por edição) |
| Linhas de texto (após limpeza) | 78.396 |
| Linhas de cabeçalho/rodapé removidas | 724 (~3,9 por página) |
| Páginas sem nenhum texto após a limpeza | 1 de 186 (0,5%) — auto de infração escaneado, colado como imagem (24/11, pág. 8) |
| Tempo total / por página | 14,5 s / 0,078 s (inclui limpeza e ordenação) |
| Linhas candidatas a título (negrito + caixa alta) | 3.198 |

**Sobre os títulos:** 3.198 são *linhas*, não atos. Um título pode ocupar 2–3 linhas, e linhas como "PREFEITURA MUNICIPAL DE" também são negrito + caixa alta. A precisão só pode ser medida com rótulos (Marco 1).

## Texto mal decodificado (`python -m radar.extracao.qualidade`)

Taxa de palavras suspeitas por página (heurística em `qualidade.py`, D012), nas 185 páginas com texto:

| Taxa | Páginas |
|---|---|
| < 1% | 154 |
| 1% – 10% | **0** |
| 10% – 20% | 3 |
| 20% – 50% | 5 |
| ≥ 50% | 23 |

A distribuição é bimodal; o limiar de 5% separa os dois grupos sem ambiguidade nesta amostra. **31 páginas (16,8%) em 6 edições** (28/11: 14 págs.; 14/11: 7; 13/11: 5; 17/11: 3; 12/11: 1; 03/12: 1). Inspecionei visualmente 28/11 pág. 4 (tabela de candidatos de processo seletivo — legível na imagem, embaralhada no texto) e conferi as palavras das 4 páginas de taxa mais baixa: todas realmente embaralhadas, inclusive números.

## PyMuPDF × pdfplumber (`python -m radar.extracao.comparar`)

Mesmo pipeline (limpeza + XY-cut) para os dois; muda só o leitor. Para o pdfplumber, as linhas são montadas a partir de `extract_words` porque `extract_text_lines` mistura colunas.

- **vocab.**: palavras em comum (multiconjunto) ÷ maior total.
- **ordem**: `SequenceMatcher` sobre a sequência de palavras de cada página, média ponderada.

| edição | pág | leitura MuPDF (s) | leitura plumber (s) | total MuPDF (s) | total plumber (s) | caract. MuPDF | caract. plumber | vocab. | ordem | títulos MuPDF | títulos plumber |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 28112026 | 16 | 0.94 | 6.32 | 0.88 | 6.88 | 75599 | 350865 | 0.3333 | 0.3433 | 86 | 86 |
| 27112026 | 4 | 0.22 | 1.83 | 0.33 | 1.71 | 36219 | 36303 | 0.9865 | 0.9487 | 178 | 181 |
| 26112026 | 2 | 0.14 | 1.00 | 0.17 | 0.92 | 21116 | 21202 | 0.9831 | 0.9886 | 104 | 105 |
| 25112026 | 6 | 0.36 | 4.57 | 0.44 | 4.52 | 64259 | 64344 | 0.9803 | 0.9839 | 263 | 264 |
| 24112026 | 8 | 2.20 | 5.31 | 2.24 | 5.93 | 70976 | 71060 | 0.9934 | 0.9939 | 203 | 207 |
| 20112026 | 10 | 0.74 | 7.34 | 1.06 | 8.59 | 110648 | 110736 | 0.9944 | 0.9733 | 234 | 237 |
| 19112026 | 13 | 0.83 | 6.73 | 0.86 | 6.54 | 84373 | 84461 | 0.9962 | 0.9965 | 186 | 188 |
| 18112026 | 4 | 0.25 | 2.46 | 0.32 | 2.46 | 38701 | 38786 | 0.9895 | 0.9919 | 133 | 137 |
| 17112026 | 11 | 1.01 | 11.29 | 1.02 | 12.10 | 104705 | 196659 | 0.8288 | 0.7774 | 58 | 59 |
| 14112026 | 21 | 1.76 | 13.05 | 1.35 | 11.03 | 110149 | 195259 | 0.8401 | 0.7882 | 188 | 189 |
| 13112026 | 12 | 0.67 | 5.76 | 0.85 | 5.58 | 59401 | 96417 | 0.7827 | 0.7044 | 119 | 120 |
| 12112026 | 3 | 0.19 | 1.58 | 0.21 | 1.43 | 27134 | 45747 | 0.9140 | 0.9176 | 139 | 121 |
| 11112026 | 7 | 0.47 | 6.45 | 0.59 | 6.32 | 72790 | 72875 | 0.9951 | 0.9961 | 136 | 137 |
| 10112026 | 22 | 1.22 | 11.31 | 1.31 | 10.62 | 150668 | 150775 | 0.9919 | 0.9929 | 273 | 272 |
| 07112026 | 9 | 0.89 | 4.12 | 0.36 | 3.74 | 81761 | 81846 | 0.9932 | 0.9539 | 185 | 186 |
| 05122026 | 4 | 0.14 | 1.37 | 0.15 | 1.40 | 42476 | 42566 | 0.9812 | 0.9826 | 114 | 115 |
| 04122026 | 10 | 0.31 | 3.28 | 0.37 | 3.48 | 59984 | 60066 | 0.9942 | 0.9885 | 183 | 185 |
| 03122026 | 10 | 0.29 | 2.59 | 0.36 | 3.23 | 64274 | 80561 | 0.9560 | 0.9543 | 162 | 162 |
| 02122026 | 6 | 0.49 | 6.84 | 0.32 | 4.94 | 76220 | 76305 | 0.9956 | 0.9105 | 118 | 121 |
| 01122026 | 8 | 0.29 | 3.62 | 0.34 | 3.72 | 83954 | 84038 | 0.9964 | 0.9972 | 136 | 137 |

Resumo:

| | PyMuPDF | pdfplumber |
|---|---|---|
| Leitura, por página | 0,072 s | 0,574 s (~8×) |
| Concordância de vocabulário nas 14 edições sem páginas quebradas | média 0,9908 (mín. 0,9803) | |
| Concordância de ordem nas mesmas 14 | média 0,9785 (mín. 0,9105) | |
| Fontes sem ToUnicode | devolve caracteres trocados | devolve `(cid:N)` |

Os caracteres "a mais" do pdfplumber nas edições quebradas são os marcadores `(cid:N)`, não texto útil. Nas edições limpas, as diferenças de vocabulário vêm de tokenização (pdfplumber separa a vírgula quando a fonte muda: `Claros ,`) e de um cabeçalho da página 1 que o meu adaptador partiu em pedaços.

## Tabelas (17/11, pág. 4 — lista de autuações do MCTRANS, sem linhas de grade)

| Biblioteca / estratégia | Resultado |
|---|---|
| PyMuPDF `find_tables(strategy="lines")` | 1 tabela 5×11, várias linhas da tabela numa célula; 8,9 s |
| PyMuPDF `strategy="text"` | pega a página inteira (cabeçalho incluído) como tabela; 5,3 s |
| pdfplumber `lines` | nenhuma tabela |
| pdfplumber `text` | igual ao PyMuPDF `text`; 1,8 s |

## Ordem de leitura

- Teste automatizado na pág. 2 de 05/12 (coluna 1 → 2 → caixa larga → 3 → 4), passando com os dois leitores.
- Tabela densa (17/11, pág. 4): lida coluna a coluna (D009).

## Pendente / não verificado

- [ ] Em 02/12 a concordância de ordem entre as bibliotecas foi 0,91: não investiguei qual das duas está certa.
- [ ] Inspeção visual de mais páginas para estimar a taxa de erro de ordem de leitura (só há verificação automática numa página).
- [ ] Decidir o tratamento das páginas quebradas: OCR (Tesseract) só nelas, ou reconstruir o mapeamento das fontes.
