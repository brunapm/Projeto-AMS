# Folha de observação — Laboratório 01

**As quatro perguntas do slide 33, cada uma com o número que a sustenta.**
Respondidas por escrito, fazem parte da entrega.

**1. Quanto tempo levou a primeira construção? E a segunda?**

Primeira: 165 s · Segunda: 1,6 s

A diferença entre as duas é um conceito, não sorte. Qual?

Cache de camadas do Docker - o Docker reaproveita uma camada já gerada quando nem a instrução nem os arquivos que ela usa mudaram desde o último build.

**2. Qual o tamanho final da imagem, em megabytes?**

(`docker images lab01`)

1730 MB

&nbsp;

**3. O que aconteceu quando você alterou uma linha do código?**

Altere uma linha em `src/`, construa de novo e anote o tempo: 1,8 s.
O que NÃO foi refeito nessa construção?

A cópia dos requisitos e instalação das dependências.

**4. E quando alterou o arquivo de dependências?**

Acrescente uma linha em `requirements.txt` (pode ser `rich`), construa de novo
e anote o tempo: 163,7 s.
O que essa construção refez que a anterior não refez?

Copiou requirements.txt, instalou todas as dependências do zero, cópia das ferramentas e bibliotecas instaladas pelo pip e exportação da imagem.

&nbsp;

&nbsp;

---

**E, se você usou uma das camadas de apoio** (o esqueleto ou a solução), ou a
rota gravada da pasta `gravado/`, registre aqui qual — sem penalidade nenhuma;
é informação para o professor, não nota:

exemplo.py e esqueleto
