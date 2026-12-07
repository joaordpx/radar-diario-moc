# Painel no Tableau Public

Publicado em <https://public.tableau.com/app/profile/jo.o.pedro.rodrigues8466/viz/RadardoDirioOficialdeMontesClaros/Painel>.

O painel é montado no editor web do Tableau Public a partir dos CSVs de `radar exportar`
(colunas descritas em [`exports/LEEME.md`](../exports/LEEME.md)). O Tableau não lê o banco
direto: o que vai para o painel é exatamente o que está nos CSVs.

## Dados

1. Gere os CSVs completos sobre o banco carregado:

   ```bash
   cd backend
   uv run radar exportar
   ```

2. No Tableau Public, crie uma pasta de trabalho, envie `exports/atos.csv` (um ato por linha)
   e, na mesma fonte de dados, arraste `exports/edicoes.csv` (uma edição por linha) para o
   lado dele. O Tableau cria uma relação; confira que ela liga `edicao` a `edicao`.

Tudo o que for publicado no Tableau Public fica público. Os CSVs não trazem o texto dos
atos nem o título, só data, edição, tipo, número, órgão e tamanho.

## O que o painel mostra

| Planilha | Fonte | Pergunta |
|---|---|---|
| Números gerais | `edicoes.csv` | quantas edições, páginas, páginas ilegíveis e atos entraram |
| Atos por tipo | `atos.csv` | o que a prefeitura mais publica (contagem de linhas por `tipo`) |
| Atos por órgão | `atos.csv` | quem publica (contagem por `orgao`) |
| Atos por edição | `edicoes.csv` | quantos atos saíram em cada dia, marcando as edições com páginas ilegíveis |

Campos calculados usados:

| Campo | Fórmula |
|---|---|
| Nº de atos | `COUNT([Ordem])` (de `atos.csv`) |
| Edições | `COUNTD([Edicao (Edicoes.Csv)])` |
| Situação do texto | `IF [Paginas Ilegiveis] > 0 THEN "Páginas ilegíveis no PDF" ELSE "Edição toda legível" END` |

No gráfico por edição, a cor vem de "Situação do texto" (laranja para as edições com
páginas ilegíveis) e a data aparece no formato `dd/mm`.

Os nomes dos tipos aparecem legíveis pelo campo "Tipo de ato":

```
CASE [Tipo]
WHEN "licitacao" THEN "Licitação"
WHEN "aditivo" THEN "Aditivo"
WHEN "decreto" THEN "Decreto"
WHEN "portaria" THEN "Portaria"
WHEN "resultado_licitacao" THEN "Resultado de licitação"
WHEN "contrato" THEN "Contrato"
WHEN "decisao" THEN "Decisão"
WHEN "termo" THEN "Termo"
WHEN "extrato" THEN "Extrato"
WHEN "notificacao" THEN "Notificação"
WHEN "ratificacao" THEN "Ratificação"
WHEN "ata_registro_precos" THEN "Ata de registro de preços"
WHEN "resolucao" THEN "Resolução"
WHEN "edital" THEN "Edital"
WHEN "lei" THEN "Lei"
WHEN "errata" THEN "Errata"
ELSE "Outro"
END
```

## O que ficou de fora e por quê

- **Atos por mês:** com as 20 edições de 07/11 a 05/12/2026, dezembro tem só 5 dias. Um
  gráfico mensal mostraria uma queda que não existe; o painel usa a data de cada edição.
  `atos_por_mes_tipo.csv` continua sendo exportado para quando houver meses completos.
- **Termos mais frequentes:** o topo de `termos_por_mes.csv` é todo de palavras de
  expediente ("montes", "claros", "municipal", "novembro", "processo"). Sem uma lista de
  palavras a descartar, o gráfico não diz nada; fica para quando essa lista existir.
- **Valores de contratos:** não são extraídos ainda (`docs/DECISOES.md`, D017).

## Limites que o painel herda

- A separação em atos é por regras. Numa amostra de 50 atos anotados à mão, 88% dos atos
  encontrados eram atos de verdade e 92% dos atos anotados foram encontrados (README).
- 32 das 186 páginas têm o texto do PDF ilegível e ainda não foram recuperadas. Os atos
  dessas páginas faltam ou estão incompletos.
