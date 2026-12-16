# Como ler as gravações — Laboratório 01

**A máquina que produziu estes arquivos:**

| | |
|---|---|
| Sistema | Windows 10 Pro, build 19045 |
| Processador | Intel Core i7-12700KF (12 núcleos) |
| Memória | 64 GB |
| Motor | Docker 29.7.2 (Linux/amd64) |
| Imagens base na primeira construção | **AUSENTES** — a descarga está na gravação, e é por isso que ela vale |

Um tempo sem a máquina que o produziu não ensina nada: a sua primeira construção
pode levar dezenas de vezes mais (disco lento, rede lenta, base a baixar). **O
número que ensina não é o valor absoluto — é a RAZÃO entre as linhas.** Compare
as gravações entre si, não com o seu relógio.

**Qual arquivo responde qual pergunta do slide 33:**

1. *Quanto tempo levou a primeira construção? E a segunda?* →
   `construcao-primeira.txt` (com a descarga das duas bases na saída) e
   `construcao-segunda.txt`. Na máquina da gravação: **11 s contra 2 s**.
2. *Qual o tamanho final da imagem?* → o comando `docker images lab01` está no
   fim de `construcao-segunda.txt`: **188 MB** naquele momento (e 206 MB depois
   de a gravação 4 acrescentar uma dependência).
3. *O que aconteceu quando você alterou uma linha do código?* →
   `construcao-apos-mudar-codigo.txt`: a instalação NÃO foi refeita — **2 s**.
4. *E quando alterou o arquivo de dependências?* →
   `construcao-apos-mudar-dependencias.txt`: a instalação foi refeita a partir
   daquela camada — **7 s** na máquina da gravação (a sua pode ser muito maior;
   a razão entre as duas construções é o que importa).

Cada arquivo tem o comando que o produziu na primeira linha e a saída real,
intacta — tempos, avisos e linhas de cache como saíram.

---

**Se você usou esta rota** (a máquina que não executa container nenhum), registre
isso na entrega, junto com a folha de observação respondida sobre estes dados.
É entrega como qualquer outra, **com nota igual e sem penalidade** — e, antes de
decidir por ela, leia o documento *As três rotas* do pacote de abertura, que
resolve a maioria dos casos de máquina bloqueada.
