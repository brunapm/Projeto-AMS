# Como ler as gravações — Laboratório 03

**A máquina que produziu estes arquivos:**

| | |
|---|---|
| Sistema | Windows 10 Pro, build 19045 |
| Processador | Intel Core i7-12700KF (12 núcleos) |
| Memória | 64 GB |
| Motor | Docker 29.7.2 (Linux/amd64) |
| Banco | `pgvector/pgvector:0.8.6-pg16` em container, extensão de vetores 0.8.6 |
| Dados | os cinquenta trechos e vetores do pacote, sem alteração |

Este laboratório é o que menos precisa desta pasta: o banco gerenciado do perfil
leve é alcançável sem motor de container nenhum, e o `rodar-sql.py` do pacote
executa os três arquivos contra ele. A pasta existe para quem não tiver nem isso.

**Sobre as linhas `$ psql …` que aparecem na gravação:** é assim que ela foi
produzida aqui, com o cliente oficial instalado. **Você não precisa dele** — a
seção 0.2 do enunciado explica por quê, e os comandos que você roda são os
quatro `python` listados lá. As consultas são as mesmas; só o programa que as
entrega ao banco muda.

**Qual parte responde qual pergunta do slide 42:**

1. *Os cinco mais próximos fazem sentido para um humano?* → parte 1, primeira
   consulta. As frases vêm na saída; leia-as e julgue. Atenção: a primeira linha
   é o próprio `os-003` a distância zero, porque a consulta não exclui o
   registro de referência — dos cinco, quatro são vizinhos de fato.
2. *Algum resultado óbvio ficou de fora? Por quê?* → parte 1, terceira consulta.
   Ela pergunta onde foi parar o `os-004`, que diz a mesma coisa que o `os-003`
   com palavras técnicas. Resposta: a 0,648, mais longe que qualquer um dos
   quatro vizinhos. **É o achado do laboratório**, e não um defeito do pacote.
3. *O que muda na ordem quando você troca a medida de distância?* → esta é a
   única que a gravação não responde por você: ela precisa de uma consulta sua,
   com `<->` no lugar de `<=>`. Quem não puder executar responde pelo raciocínio
   — os vetores do pacote têm norma 1, e o comentário do `gerar-vetores.py`
   explica o que isso faz com as duas medidas.
4. *Quanto tempo a consulta leva com e sem índice?* → parte 2, os dois
   `EXPLAIN ANALYZE`. Compare o `Execution Time` das duas saídas, e leia a
   terceira nota do fim do arquivo antes de concluir qualquer coisa.

O arquivo traz o comando que produziu cada bloco na linha acima dele, e a saída
real, intacta.

---

**Se você usou esta rota** (a máquina que não executa container nenhum, e sem
banco gerenciado à mão), registre isso na entrega, junto com a folha de
observação respondida sobre estes dados. É entrega como qualquer outra, **com
nota igual e sem penalidade** — e, antes de decidir por ela, leia o documento
*As três rotas* do pacote de abertura, que resolve a maioria dos casos.
