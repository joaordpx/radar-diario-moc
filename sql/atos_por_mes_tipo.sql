-- Pergunta: quantos atos de cada tipo saem por mês?
-- Uma linha por (mês, tipo) com pelo menos um ato. O mês é o primeiro dia (AAAA-MM-01).
SELECT date_trunc('month', e.data)::date AS mes,
       a.tipo,
       count(*) AS atos
FROM atos a
JOIN edicoes e ON e.id = a.edicao_id
GROUP BY 1, 2
ORDER BY 1, 3 DESC, 2;
