# Como subir a stack do AMS

O arquivo `infra/docker-compose.yml` sobe seis serviços:

1. o banco com busca vetorial (`banco`): armazena 50 descrições de ordens de serviço e faz busca por similaridade para achar ordens parecidas.
2. o armazenamento de objetos (`objetos`): atualmente não utilizado pelo AMS - armazena objetos como arquivos de texto (.txt) em um bucket.
3. o modelo de linguagem (`modelo`): atualmente não utilizado pelo AMS - gera texto para a recomendação do agente.
4. a automação de fluxos (`automacao`): atualmente não utilizado pelo AMS - estabelece um fluxo (flow) automático que segue uma ordem de execução.
5. o coletor de rastros (`rastros`): atualmente não utilizado pelo AMS -  registra o caminho de cada chamada da aplicação e exibe numa tela em localhost:6006 (para observabilidade).
6. a API do AMS (`api`): expõe a API do AMS com os comandos /avaliar (recebe uma ordem de serviço e retorna nível de risco, normas aplicáveis e se exige bloqueio) e /saude (verifica se as dependências estão funcionando corretamente).

## Antes de subir a stack

1. Cheque se o Docker está rodando.
2. Crie o arquivo de variáveis a partir do exemplo:

   ```powershell
   copy infra\.env.example infra\.env      # Windows
   ```

   ```bash
   cp infra/.env.example infra/.env        # Git Bash, WSL, macOS, Linux
   ```

3. Preencha os seguintes valores em `infra/.env` com valores escolhidos por você:

   | Variável | O que é |
   |---|---|
   | `POSTGRES_PASSWORD` | a senha do banco |
   | `OBJETOS_ACCESS_KEY` | o usuário do servidor de objetos |
   | `OBJETOS_SECRET_KEY` | a senha do servidor de objetos |
   | `N8N_ENCRYPTION_KEY` | a chave com que a automação cifra as credenciais dela |

   **Use só letras e números.** A senha do banco entra dentro de uma URL, então
   `@ : / #` quebrariam o endereço.

   `OBJETOS_URL` pode ficar vazia: no perfil completo o padrão é
   `http://objetos:9000`.

O `.env` fica em `infra/`, ao lado do arquivo de orquestração. Na raiz do projeto
ele é ignorado, e a stack sobe com todas as variáveis vazias.

## Subir a stack

```powershell
docker compose -f infra/docker-compose.yml --env-file infra/.env up -d --build --wait
```

O `--wait` só devolve o terminal quando as verificações de saúde passam. Sem ele, o
terminal volta antes de a subida criar a extensão de vetores, a tabela e os
prefixos do bucket, e o verificador acusa falhas que não existem.

## Verificar

```powershell
docker compose -f infra/docker-compose.yml --env-file infra/.env exec api python scripts/verifica_stack.py
```

O verificador roda **de dentro do conjunto**. O banco, o armazenamento e o modelo
não publicam porta, e do seu terminal `banco` não é um endereço. Rodado de fora,
ele sai com código `2` ("não foi possível verificar"), e não `1`.

**Deu certo** quando a última linha não traz ❌. O item do modelo aparece como ➖
enquanto ele não foi baixado. Para baixar (1,9 GB):

```powershell
docker compose -f infra/docker-compose.yml exec modelo ollama pull qwen2.5:3b-instruct-q4_K_M
```

A API também responde de fora, na porta publicada:

```powershell
curl http://localhost:8000/saude
```

## A busca por similaridade

A pasta `vetores/` traz 50 descrições de ordens de serviço do AMS
(`ams-trechos.csv`) e um vetor de cada uma (`ams-vetores.csv`).

| Origem | Quantidade | Modelo de vetor | Dimensão | Normalização | Quando |
|---|---|---|---|---|---|
| descrições de ordens de serviço de manutenção industrial, escritas para o projeto | 50 | `gemini-embedding-001`, pela rota API do `gerar-vetores.py` | 384 | sim, norma 1 | 12/2026 |

O `rodar-sql.py` executa arquivos `.sql` da sua máquina, sem `psql` instalado. Ele
fala com o banco **de fora** do conjunto, pela porta publicada em `127.0.0.1`, e
por isso usa `localhost` (troque `<senha>` pela `POSTGRES_PASSWORD` do `.env`):

```powershell
$env:BANCO_URL = "postgresql://postgres:<senha>@localhost:5432/projeto"
python scripts/rodar-sql.py vetores/carregar.sql
python scripts/rodar-sql.py vetores/buscar.sql
```

**Importante**: não esqueça de mudar a senha na variável acima!!!

A última linha da carga confere: `documentos_carregados | 50`. A busca cria o
índice vetorial e devolve as 5 ordens mais próximas da `brutos/os-001.txt`, uma
queixa informal sobre a prensa, primeiro sem filtro e depois só com ordens de 2026.

Para gerar os vetores de novo, por exemplo depois de mudar os trechos (a rota API
usa a `GEMINI_API_KEY` do ambiente):

```powershell
python scripts/gerar-vetores.py --rota api --trechos vetores/ams-trechos.csv --saida vetores/ams-vetores.csv
```

A variável `$env:` só vale naquela janela do PowerShell. A mensagem
`password authentication failed for user "postgres"` quase sempre é a senha da
`BANCO_URL` diferente da do `.env`.

## Destruir a stack

```powershell
docker compose -f infra/docker-compose.yml down
```

## Verificações de saúde

Cada serviço tem uma verificação de saúde no `infra/docker-compose.yml`. O Docker
roda o comando a cada intervalo e só declara o serviço `unhealthy` depois de todas
as tentativas falharem seguidas. É por elas que o `--wait` sabe quando devolver o
terminal, e que a `api` só sobe depois de `banco`, `objetos` e `automacao` estarem
saudáveis.

| Serviço | O que roda | A cada | Prazo | Tentativas |
|---|---|---|---|---|
| `banco` | `pg_isready -U postgres -d projeto` | 5 s | 3 s | 12 |
| `objetos` | `curl` em `http://localhost:9000/minio/health/live` | 5 s | 3 s | 12 |
| `modelo` | `ollama list` | 10 s | 5 s | 6 |
| `automacao` | `wget` em `http://localhost:5678/healthz` | 10 s | 5 s | 12 |
| `rastros` | abre `http://localhost:6006/` | 10 s | 5 s | 12 |
| `api` | abre `http://localhost:8000/saude` | 5 s | 5 s | 24, depois de 5 s de partida |

### O que cada uma garante, e o que não garante

- **`banco`.** Garante que o Postgres aceita conexões. **Não** garante que a senha
  de quem conecta está certa, nem que a extensão `vector` e a tabela `documentos`
  existem. No laboratório 03 o banco estava `healthy` e a conexão falhou com
  `password authentication failed for user "postgres"`: a senha da `BANCO_URL` não
  era a do `.env`.
- **`objetos`.** Garante que o servidor MinIO está no ar. **Não** garante que as
  credenciais servem nem que o bucket existe. Na primeira subida na stack de referência, com
  `OBJETOS_ACCESS_KEY` e `OBJETOS_SECRET_KEY` vazias, os seis containers ficaram
  `healthy` e o verificador acusou `as chaves de objetos estão VAZIAS`.
- **`modelo`.** Garante que o Ollama responde. **Não** garante que há um modelo
  baixado: `ollama list` passa com a lista vazia, e o verificador mostra ➖
  `NENHUM modelo baixado`.
- **`automacao`.** Garante que o n8n terminou de subir e responde. Só existe se o
  processo chegar a subir: com a chave de cifragem diferente da gravada no volume,
  o n8n morreu na partida (`Mismatching encryption keys`) e a verificação nunca
  rodou.
- **`rastros`.** Garante que a tela do Phoenix abre. **Não** garante que a
  aplicação está enviando rastros para ele. Com o stack de pé, a tela em
  `localhost:6006` abriu vazia: o AMS ainda não tem código de telemetria. Para
  testar o coletor, um container descartável na rede do stack enviou um rastro
  para `http://rastros:6006/v1/traces`, e ele apareceu no projeto `default` com
  os trechos `teste-do-coletor` e `passo-1`. O coletor recebe; quem ainda não
  envia é a aplicação.
- **`api`.** Garante que a API do AMS responde a pedidos. **Não** garante que as
  dependências estão de pé: a `/saude` devolve 200 mesmo com `pronto: false`. Com
  o `objetos` parado de propósito, o container da API continuou `healthy`, e quem
  acusou a queda foi o campo `pronto` (`pronto=false; caídas: objetos`). A
  verificação do container diz "o processo serve"; o `pronto` diz "a aplicação
  consegue trabalhar".

O `modelo` e o `rastros` entram no `depends_on` da `api` com `service_started`, e
não `service_healthy`: a API sobe sem esperar por eles. O modelo pode estar sem
nada baixado, e a aplicação não deve deixar de subir por isso.

## O que eu vi na execução

Na subida do `ams-stack`, os serviços levaram cerca de **12 s** até `Healthy`. Com
o stack de pé e o modelo baixado, o verificador passou nos **9 itens** em **0,6 s**.

| Serviço | O que apareceu |
|---|---|
| `banco` | Itens 1 a 3 do verificador ✅: `SELECT 1 ok`, extensão `vector`, tabela `documentos`. A carga terminou com `documentos_carregados \| 50`. Na busca a partir da `os-001` (queixa informal da prensa), a `os-002`, que diz o mesmo em linguagem técnica, veio em 2º lugar, a distância **0,192**; as outras duas ordens da mesma prensa (`os-003` e `os-004`) ficaram fora dos 5. |
| `objetos` | Item 4 ✅: `projeto/ com brutos/processados/indices/modelos/avaliacao`, criados pela API na subida. Com o serviço parado de propósito: `Could not connect to the endpoint URL: "http://objetos:9000/projeto"`. Antes de a sonda ganhar prazo curto, a rota de saúde estourou os 10 s do verificador (`timed out`). |
| `modelo` | Antes do download, o item 5 mostrava ➖ `NENHUM modelo baixado` com o container `healthy`. Depois do `ollama pull` (1,9 GB): ✅ `modelos carregados: qwen2.5:3b-instruct-q4_K_M`. |
| `automacao` | Com o `name:` ainda igual ao do stack de referência: `Mismatching encryption keys`, e `dependency failed to start: container d4-stack-automacao-1 exited (1)`. Com o nome `ams-stack`, `Healthy` na primeira subida. |
| `rastros` | A tela em `localhost:6006` abriu vazia. Um rastro de teste enviado para `http://rastros:6006/v1/traces` apareceu no projeto `default`, com os trechos `teste-do-coletor` e `passo-1` (~200 ms). |
| `api` | Sem `command:`: `container ams-stack-api-1 exited (0)`, e no registro só `resultado: decisão da linha de base = seguir_operando`. Com o uvicorn: `{"status":"ok","modo":"online"}`, e a `/saude` responde em **0,04 s**. Imagem de **1,8 GB** (418 MB compactada); a reconstrução levou **1,6 s** com o cache e refez o `pip install` quando o `requirements.txt` mudou. |

## Possíveis erros

**Subiu antes de preencher o `.env`, ou trocou uma senha ou chave.** A senha do
banco e as credenciais de objetos só valem na **primeira** subida do volume. Derrube
apagando os volumes e suba de novo:

```powershell
docker compose -f infra/docker-compose.yml down -v
docker compose -f infra/docker-compose.yml --env-file infra/.env up -d --build --wait
```

O `-v` apaga os dados, inclusive os vetores carregados: depois dele, repita a carga
da seção "A busca por similaridade". Sem o `-v`, o `down` derruba os containers e
os dados ficam.

Os sintomas que esse caso produz:

- `dependency failed to start: container …-banco-1 exited (1)`, e no
  `docker logs` do banco: `Database is uninitialized and superuser password is
  not specified` (senha vazia na primeira subida);
- no verificador, `bucket responde ❌ — as chaves de objetos estão VAZIAS`, com
  todos os containers `healthy`.

**`port is already allocated` na subida.** A porta 5432 já está em uso na sua
máquina, por exemplo pelo banco de outro projeto. Acrescente ao `infra/.env`:

```
PORTA_BANCO=5433
```

e use essa porta na `BANCO_URL` da seção "A busca por similaridade".

**`Mismatching encryption keys. The encryption key in the settings file
/home/node/.n8n/config does not match the N8N_ENCRYPTION_KEY env var`**, com
`dependency failed to start: container …-automacao-1 exited (1)`. Dois projetos com
o mesmo `name:` no arquivo de orquestração viram o mesmo projeto para o Docker, e
dividem os volumes. O volume da automação foi criado pelo outro projeto, com outra
chave. Dê ao projeto um `name:` só dele (aqui, `ams-stack`) e não suba dois stacks
ao mesmo tempo: eles publicam as mesmas portas.

**`container …-api-1 exited (0)`.** O serviço `api` sem `command:` roda o `CMD` do
`Dockerfile`, que é a demonstração do laboratório 01: imprime uma linha e termina.
O `command:` do serviço sobe o servidor com `uvicorn ams.api:app --host 0.0.0.0
--port 8000`. Sem o `--host 0.0.0.0`, o servidor só escuta dentro do próprio
container.

**`No matching distribution found for psycopg-binary==3.2.4`** no `pip install` da
sua máquina. A versão 3.2.4 é anterior ao Python 3.14 e não tem pacote para ele. O
`requirements.txt` fixa a `3.2.13`, que serve no Python 3.14 e no 3.12 do container.

**`API responde na rota de saúde ❌ — timed out`** no verificador. A rota de saúde
demorou mais que os 10 s do verificador porque uma sonda ficou tentando reconectar
num serviço fora do ar. As sondas de `src/ams/saude.py` têm prazo curto e não
tentam de novo, justamente para a rota responder quando algo caiu.

**O código novo não aparece no container.** O código e as dependências são
copiados para dentro da imagem na construção. Depois de mudar `src/`, `scripts/` ou
o `requirements.txt`, suba de novo com `--build`.