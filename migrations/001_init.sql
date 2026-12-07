-- 001: edições, atos e busca de texto completo em português sem acentos.

CREATE EXTENSION IF NOT EXISTS unaccent;

-- Configuração de busca: a "portuguese" do PostgreSQL, mas passando cada palavra pelo
-- unaccent antes do stemmer. Assim "nomeação", "nomeacao" e "NOMEAÇÃO" viram o mesmo termo.
CREATE TEXT SEARCH CONFIGURATION pt_sem_acento (COPY = portuguese);
ALTER TEXT SEARCH CONFIGURATION pt_sem_acento
    ALTER MAPPING FOR hword, hword_part, word WITH unaccent, portuguese_stem;

CREATE TABLE edicoes (
    id                bigserial PRIMARY KEY,
    data              date        NOT NULL,
    extra             boolean     NOT NULL DEFAULT false,
    numero            integer,                          -- nº impresso no cabeçalho (ex.: 3191)
    url_edicao        text,
    url_pdf           text        NOT NULL,
    hash_sha256       char(64)    NOT NULL,
    paginas           integer     NOT NULL CHECK (paginas >= 0),
    paginas_ilegiveis integer     NOT NULL DEFAULT 0 CHECK (paginas_ilegiveis >= 0),
    coletada_em       timestamptz,
    carregada_em      timestamptz NOT NULL DEFAULT now(),
    -- O mesmo PDF nunca entra duas vezes: é a chave da carga idempotente.
    CONSTRAINT edicoes_hash_unico UNIQUE (hash_sha256),
    CONSTRAINT edicoes_url_pdf_unica UNIQUE (url_pdf)
);

CREATE INDEX edicoes_data_idx ON edicoes (data);

CREATE TABLE atos (
    id             bigserial PRIMARY KEY,
    edicao_id      bigint  NOT NULL REFERENCES edicoes (id) ON DELETE CASCADE,
    ordem          integer NOT NULL,                    -- posição do ato na edição (1, 2, ...)
    tipo           text    NOT NULL,
    numero         text,                                -- texto: há números como "P0525/25-01"
    ano            integer,
    orgao          text,
    titulo         text    NOT NULL,
    texto          text    NOT NULL,
    pagina_inicial integer NOT NULL,
    -- Título com peso A e corpo com peso B: um termo no título conta mais na relevância.
    texto_tsv      tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('pt_sem_acento', coalesce(titulo, '')), 'A') ||
        setweight(to_tsvector('pt_sem_acento', texto), 'B')
    ) STORED,
    CONSTRAINT atos_edicao_ordem_unica UNIQUE (edicao_id, ordem)
);

CREATE INDEX atos_texto_tsv_idx ON atos USING gin (texto_tsv);
CREATE INDEX atos_tipo_idx ON atos (tipo);
CREATE INDEX atos_orgao_idx ON atos (orgao);
