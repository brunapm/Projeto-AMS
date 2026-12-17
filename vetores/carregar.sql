-- carregar.sql — carrega os 50 trechos do AMS e os 50 vetores na tabela `documentos`.
--
--     python scripts/rodar-sql.py vetores/carregar.sql
--
-- Adaptado do `carregar.sql` do pacote da AO1: só os nomes dos CSVs mudam.
-- Os trechos são descrições de ordens de serviço (ams-trechos.csv); os vetores
-- (ams-vetores.csv) foram gerados com `gerar-vetores.py --rota api`, modelo
-- gemini-embedding-001, 384 dimensões, normalizados.
--
-- O `\copy` é um comando do CLIENTE: ele lê os CSVs da sua máquina, a partir
-- da pasta deste arquivo. A tabela `documentos` é criada pela API na subida
-- do stack (src/ams/saude.py).

CREATE TEMP TABLE trechos_carregados (
    id        integer PRIMARY KEY,
    caminho   text,
    trecho    text,
    criado_em date
);

CREATE TEMP TABLE vetores_carregados (
    id     integer PRIMARY KEY,
    vetor  text
);

\copy trechos_carregados FROM 'ams-trechos.csv' WITH (FORMAT csv, HEADER true)
\copy vetores_carregados FROM 'ams-vetores.csv' WITH (FORMAT csv, HEADER true)

-- Rodar duas vezes não dobra a tabela: apaga antes o que este arquivo carregou.
DELETE FROM documentos WHERE caminho IN (SELECT caminho FROM trechos_carregados);

INSERT INTO documentos (caminho, trecho, criado_em, vetor)
SELECT t.caminho, t.trecho, t.criado_em::timestamptz, v.vetor::vector
FROM trechos_carregados t
JOIN vetores_carregados v USING (id);

SELECT count(*) AS documentos_carregados FROM documentos;
