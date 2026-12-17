-- 02-indexar-e-buscar.sql — Laboratório 03 (D4-E2 slides 41 e 42), etapa 3 de 3.
--
-- SÓ DEPOIS da etapa 2 (a carga). Rode assim, depois de preencher:
--
--     python rodar-sql.py esqueleto-lab03/02-indexar-e-buscar.sql
--
-- Se você rodar este arquivo antes da carga, nada dá erro — e é justamente
-- esse o problema: o índice construído sobre tabela vazia não índica nada, e
-- a busca devolve zero linhas sem explicar por quê.

-- ┌ PREENCHER 3 ┐ O índice vetorial HNSW com a medida de cosseno — a MESMA
-- medida que as consultas abaixo usam (medida diferente = índice ignorado,
-- sem aviso). O índice vai com nome e com IF NOT EXISTS para você poder
-- rodar este arquivo quantas vezes quiser enquanto acerta as consultas —
-- sem o nome, cada execução criaria mais um índice, em silêncio:
CREATE INDEX IF NOT EXISTS documentos_vetor_hnsw
    ON documentos USING hnsw (vetor vector_cosine_ops);

-- ┌ PREENCHER 4 ┐ A busca: os cinco trechos mais próximos do registro
-- brutos/os-003.txt (a queixa informal de partida), por DISTÂNCIA DE COSSENO
-- (o operador <=> do slide 37), em ordem CRESCENTE de distância. Compare os
-- vizinhos com o que um humano esperaria — a pergunta 2 do slide 42 mora aí:
SELECT caminho,
       trecho,
       vetor <=> (SELECT vetor FROM documentos WHERE caminho = 'brutos/os-003.txt') AS distancia
FROM   documentos
ORDER BY vetor <=> (SELECT vetor FROM documentos WHERE caminho = 'brutos/os-003.txt')
LIMIT 5;

-- ┌ PREENCHER 5 ┐ A MESMA consulta, agora com filtro por data: só os trechos
-- de 2026 para cá. O filtro entra NA MESMA consulta — antes do ordenar:
SELECT caminho,
       trecho,
       vetor <=> (SELECT vetor FROM documentos WHERE caminho = 'brutos/os-003.txt') AS distancia
FROM   documentos
WHERE  criado_em >= '2026-01-01'
ORDER BY vetor <=> (SELECT vetor FROM documentos WHERE caminho = 'brutos/os-003.txt')
LIMIT 5;
