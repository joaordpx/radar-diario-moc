-- Pergunta: como é cada edição (tamanho, páginas perdidas, quantos atos)?
-- Uma linha por edição carregada.
SELECT e.data,
       e.numero AS edicao,
       e.extra,
       e.paginas,
       e.paginas_ilegiveis,
       count(a.id) AS atos
FROM edicoes e
LEFT JOIN atos a ON a.edicao_id = e.id
GROUP BY e.id
ORDER BY e.data, e.extra, e.numero;
