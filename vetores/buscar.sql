-- buscar.sql — o índice vetorial e os 5 trechos mais próximos de uma ordem.
--
--     python scripts/rodar-sql.py vetores/buscar.sql
--
-- Rode DEPOIS do carregar.sql: índice criado sobre tabela vazia não indexa nada.

-- O índice HNSW com a medida de cosseno, a mesma que as consultas usam.
-- Nome declarado e IF NOT EXISTS: o arquivo pode rodar quantas vezes precisar.
CREATE INDEX IF NOT EXISTS documentos_vetor_hnsw
    ON documentos USING hnsw (vetor vector_cosine_ops);

-- A consulta: as 5 ordens mais parecidas com a queixa informal da prensa
-- (brutos/os-001.txt: "A prensa 3 tá dando uns trancos no fim do curso...").
-- A os-002 diz a mesma coisa em linguagem técnica: ela aparece entre os 5?
SELECT caminho,
       trecho,
       vetor <=> (SELECT vetor FROM documentos WHERE caminho = 'brutos/os-001.txt') AS distancia
FROM   documentos
ORDER BY vetor <=> (SELECT vetor FROM documentos WHERE caminho = 'brutos/os-001.txt')
LIMIT 5;

-- A mesma consulta, só com ordens de 2026 em diante: o filtro entra na mesma consulta.
SELECT caminho,
       trecho,
       vetor <=> (SELECT vetor FROM documentos WHERE caminho = 'brutos/os-001.txt') AS distancia
FROM   documentos
WHERE  criado_em >= '2026-01-01'
ORDER BY vetor <=> (SELECT vetor FROM documentos WHERE caminho = 'brutos/os-001.txt')
LIMIT 5;
