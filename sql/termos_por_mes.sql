-- Pergunta: de que mais se fala nos atos de cada mês?
-- As 30 palavras presentes em mais atos de cada mês, em minúsculas, sem stopwords do
-- português (stopword = to_tsvector('portuguese', palavra) vazio) e sem palavras de 1–2
-- letras. A ordem é por "atos" (em quantos atos a palavra aparece) e depois "ocorrencias":
-- contar só ocorrências põe no topo códigos de tabela repetidos mil vezes num ato só (os
-- autos "MCZ…" do MCTRANS). Palavras de cabeçalho ("montes", "claros", "municipal") ficam:
-- dominam o topo, e quem consome filtra.
WITH palavras AS (
    SELECT date_trunc('month', e.data)::date AS mes, a.id AS ato_id, p.palavra
    FROM atos a
    JOIN edicoes e ON e.id = a.edicao_id
    CROSS JOIN LATERAL regexp_split_to_table(lower(a.texto), '[^[:alpha:]]+') AS p(palavra)
    WHERE length(p.palavra) >= 3
),
contagem AS (
    SELECT mes, palavra, count(*) AS ocorrencias, count(DISTINCT ato_id) AS atos
    FROM palavras
    GROUP BY mes, palavra
),
ranqueado AS (
    SELECT mes, palavra, ocorrencias, atos,
           row_number() OVER (
               PARTITION BY mes ORDER BY atos DESC, ocorrencias DESC, palavra
           ) AS posicao
    FROM contagem
    WHERE to_tsvector('portuguese', palavra) <> ''::tsvector
)
SELECT mes, posicao, palavra AS termo, ocorrencias, atos
FROM ranqueado
WHERE posicao <= 30
ORDER BY mes, posicao;
