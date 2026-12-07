-- Busca com e sem acento no mesmo índice.
--
-- A configuração pt_sem_acento (001) tira o acento ANTES do radical, e o stemmer do português
-- depende do acento: com ela, "licitação" vira 'licitaca' e "licitações" vira 'licitaco',
-- então singular e plural deixam de se encontrar. A configuração 'portuguese' junta os dois
-- ('licit'), mas não acha quem digita "licitacao".
--
-- Solução: o tsvector guarda as duas análises. A busca (radar.busca) junta as duas consultas
-- com OR: quem digita com acento tem singular/plural; quem digita sem acento ainda acha.
-- PostgreSQL 16 não altera a expressão de coluna gerada, então a coluna é recriada.

ALTER TABLE atos DROP COLUMN texto_tsv;

ALTER TABLE atos ADD COLUMN texto_tsv tsvector GENERATED ALWAYS AS (
    setweight(to_tsvector('portuguese', titulo), 'A') ||
    setweight(to_tsvector('pt_sem_acento', titulo), 'A') ||
    setweight(to_tsvector('portuguese', texto), 'B') ||
    setweight(to_tsvector('pt_sem_acento', texto), 'B')
) STORED;

CREATE INDEX atos_texto_tsv_idx ON atos USING gin (texto_tsv);
