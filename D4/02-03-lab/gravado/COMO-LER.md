# Como ler as gravações — Laboratório 02

**A máquina que produziu estes arquivos:**

| | |
|---|---|
| Sistema | Windows 10 Pro, build 19045 |
| Processador | Intel Core i7-12700KF (12 núcleos) |
| Memória | 64 GB |
| Motor | Docker 29.7.2 (Linux/amd64) |
| Perfil gravado | o COMPLETO — banco em container, solução do laboratório sem alteração |

O perfil leve não precisou de gravação própria: o que muda entre os perfis é
uma linha do `.env`, e os tempos de subida são os da aplicação — o banco não é
seu nesses tempos.

**Qual arquivo responde qual pergunta do slide 16:**

1. *O banco responde pelo nome do serviço?* → `subida-do-zero.txt`: a
   `BANCO_URL` da aplicação aponta para `banco` — o nome do serviço — e a
   aplicação conectou. E leia a nota do professor: testar de FORA do container
   é outra rota de acesso.
2. *Quantos segundos entre subir e aceitar conexão?* → `subida-do-zero.txt`, na
   linha com marca de tempo `ready to accept connections` dos registros do
   banco. Nesta máquina foram poucos segundos; a razão para a verificação de
   saúde existir é que na máquina lenta do colega esse intervalo passa de dez.
3. *Derrube e suba de novo: o dado continua lá?* → `derruba-e-sobe.txt`: a
   contagem SEGUIU do número anterior (visita numero 2).
4. *Agora derrube apagando volumes (`down -v`)?* →
   `derruba-apagando-volumes.txt`: a contagem RECOMEÇOU (visita numero 1).
   A diferença entre as duas gravações é a letra `-v`.

Cada arquivo traz o comando que o produziu na primeira linha e a saída real,
intacta.

---

**Se você usou esta rota** (a máquina que não executa container nenhum),
registre isso na entrega, junto com a folha de observação respondida sobre
estes dados. É entrega como qualquer outra, **com nota igual e sem penalidade**
— e, antes de decidir por ela, leia o documento *As três rotas* do pacote de
abertura, que resolve a maioria dos casos de máquina bloqueada.
