-- Pergunta: quais órgãos mais publicam, e quanto em cada ano?
-- Os 15 órgãos com mais atos no período todo, quebrados por ano. "órgão" é a entidade que
-- publica (Prefeitura, Câmara, MCTRANS, PREVMOC, ESURB): veja docs/DECISOES.md, D013.
WITH top AS (
    SELECT orgao
    FROM atos
    WHERE orgao IS NOT NULL
    GROUP BY orgao
    ORDER BY count(*) DESC, orgao
    LIMIT 15
)
SELECT extract(year FROM e.data)::int AS ano,
       a.orgao,
       count(*) AS atos
FROM atos a
JOIN edicoes e ON e.id = a.edicao_id
JOIN top USING (orgao)
GROUP BY 1, 2
ORDER BY 1, 3 DESC, 2;
