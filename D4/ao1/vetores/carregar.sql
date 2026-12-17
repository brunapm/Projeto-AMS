-- carregar.sql — carrega os cinquenta trechos e os cinquenta vetores do pacote
-- na tabela `documentos`. É a etapa 2 de 3 do laboratório: rode DEPOIS do
-- 01-criar-a-tabela.sql e ANTES do 02-indexar-e-buscar.sql.
--
--     python rodar-sql.py vetores/carregar.sql
--
-- Não há nada a preencher aqui — o arquivo já vem pronto.
--
-- Duas tabelas temporárias recebem os CSVs; a junção por `id` alimenta a
-- tabela do projeto. As temporárias morrem no fim desta execução.
--
-- O `\copy` abaixo é um comando DO CLIENTE (o servidor não o conhece): é ele
-- que lê um arquivo da SUA máquina e manda o conteúdo pela conexão. Por isso
-- este arquivo não funciona colado no editor de consultas do navegador — e
-- por isso o rodar-sql.py existe. Ele resolve os nomes abaixo a partir da
-- pasta deste .sql, então não há `cd` a fazer antes.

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

\copy trechos_carregados FROM 'oficina-trechos.csv' WITH (FORMAT csv, HEADER true)
\copy vetores_carregados FROM 'oficina-vetores.csv' WITH (FORMAT csv, HEADER true)

-- Rodar este arquivo duas vezes não pode dobrar a tabela: antes de inserir,
-- apaga-se o que ESTE mesmo arquivo carregou (os caminhos que estão no CSV).
-- Linha que o aluno não escreve, mas que vale ler: carga que não se pode
-- repetir é carga que dá errado na segunda vez que a aula precisa dela.
DELETE FROM documentos WHERE caminho IN (SELECT caminho FROM trechos_carregados);

INSERT INTO documentos (caminho, trecho, criado_em, vetor)
SELECT t.caminho, t.trecho, t.criado_em::timestamptz, v.vetor::vector
FROM trechos_carregados t
JOIN vetores_carregados v USING (id);

SELECT count(*) AS documentos_carregados FROM documentos;
