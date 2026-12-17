-- 01-criar-a-tabela.sql — Laboratório 03 (D4-E2 slides 41 e 42), etapa 1 de 3.
--
-- A ordem das três etapas é a aula deste laboratório, e é por isso que elas
-- são três arquivos e não um:
--   1. criar       este arquivo         (extensão e tabela)
--   2. carregar    vetores/carregar.sql (os cinquenta vetores do pacote)
--   3. indexar e buscar                 (02-indexar-e-buscar.sql)
--
-- Rode assim, depois de preencher — é o mesmo comando nos dois perfis, e
-- não precisa de psql instalado nem de container nenhum:
--
--     python rodar-sql.py esqueleto-lab03/01-criar-a-tabela.sql
--
-- As marcações ┌ PREENCHER ┐ dizem o que falta. A tabela é a do slide 36 —
-- campo por campo. ANTES DE COMEÇAR, leia a armadilha no enunciado: se a
-- tabela `documentos` já existir com a forma ERRADA, CREATE TABLE IF NOT
-- EXISTS não conserta — o remédio é DROP TABLE e criar de novo.

-- ┌ PREENCHER 1 ┐ A extensão de vetores (o nome dela tem 6 letras):
CREATE EXTENSION IF NOT EXISTS vector;

-- ┌ PREENCHER 2 ┐ A tabela `documentos` do slide 36, campo por campo:
-- id (bigserial, chave primária), caminho (text, NOT NULL — a chave no
-- armazenamento), trecho (text, NOT NULL), criado_em (timestamptz com padrão
-- now()), vetor (vector de 384 dimensões — a dimensão que os vetores do
-- pacote trazem; errar aqui o banco recusa a inserção com mensagem clara).
CREATE TABLE IF NOT EXISTS documentos (
    id BIGSERIAL PRIMARY KEY,
    caminho TEXT NOT NULL,
    trecho TEXT NOT NULL,
    criado_em TIMESTAMPTZ DEFAULT now(),
    vetor VECTOR(384) NOT NULL
);
