# Para o projeto padrão (AMS) — o que copiar, e para onde

Esta pasta existe para quem leva o **projeto padrão do curso** (o AMS) para
dentro do stack. Ela espelha a raiz do repositório.

| Arquivo | Vai para | Para que serve |
|---|---|---|
| `src/ams/demo_banco.py` | `src/ams/demo_banco.py` | o programa que escreve e lê no banco pelo NOME DO SERVIÇO — é o que o laboratório prova |

```powershell
robocopy .\para-o-projeto-padrao <caminho-do-seu-repositorio> /E
```

```bash
cp -r ./para-o-projeto-padrao/. <caminho-do-seu-repositorio>/
```

Duas coisas que vêm com ele:

1. **o comando do serviço `app` muda de pacote.** O arquivo de orquestração
   do esqueleto chama `python -m oficina.demo_banco`, que é o pacote do
   módulo de exemplo. No AMS o pacote é `ams`, e a linha fica
   `python -m ams.demo_banco`. É uma palavra, e é a mesma troca em qualquer
   projeto de qualquer domínio — o nome do SEU pacote.
2. **`psycopg[binary]` entra no seu `requirements.txt`** (seção 1 do
   enunciado): este programa fala com o banco, e a biblioteca viaja na
   imagem. Sem ela a construção passa e o container morre com
   `ModuleNotFoundError: No module named 'psycopg'`.

**Se o seu projeto não é o AMS**, esta pasta não é para você: o enunciado
traz o modelo do programa, e você o escreve em `src/<seu_pacote>/demo_banco.py`.
