-- Pergunta: quais atos saíram, de que tipo, de quem e onde? (catálogo para o painel)
-- Uma linha por ato, só com colunas analíticas: sem título nem texto. A chave é
-- (data, edicao, ordem) — o id interno muda quando a edição é recarregada. "caracteres" mede
-- o tamanho do ato no texto extraído.
SELECT e.data,
       e.numero AS edicao,
       a.ordem,
       a.pagina_inicial,
       a.tipo,
       a.numero,
       a.ano,
       a.orgao,
       length(a.texto) AS caracteres
FROM atos a
JOIN edicoes e ON e.id = a.edicao_id
ORDER BY e.data, e.numero, a.ordem;
