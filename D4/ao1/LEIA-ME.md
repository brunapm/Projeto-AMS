# Pacote para começar a Atividade Orientada 1

Este documento tem duas metades, e a ordem é de propósito: **primeiro você
executa o stack de referência inteiro**, com a aplicação de exemplo que vem
nele; **depois você copia para o seu projeto** os arquivos que a entrega pede.
Executar primeiro não é perda de tempo — é como você descobre se o problema,
quando aparecer, é do seu projeto ou da sua máquina.

## O que está neste pacote

| Arquivo | Para quê |
|---|---|
| `AO1-enunciado.pdf` | os cinco itens, os dois caminhos, o prazo e o critério de aceite |
| `projeto-referencia/` | o stack de referência: seis serviços e uma aplicação de exemplo, que sobe de fábrica |
| `conferir-ao1.py` | roda o critério de aceite sobre o **clone limpo** e diz o que faltou |
| `vetores/` | os 50 trechos e vetores já calculados, para o item 5 |
| `rodar-sql.py` | o executor de SQL do laboratório 03 — executa `.sql` sem `psql` instalado |
| `BAIXAR-O-MODELO.txt` | o comando de baixar o modelo pequeno: dois minutos, e evita a fila da segunda sexta |

## Onde descompactar este pacote — e onde NÃO

**Descompacte em uma pasta só dele**, fora do seu projeto ou numa subpasta
dele; **nunca sobre a raiz do seu projeto**. O `projeto-referencia/` é um
projeto COMPLETO — tem `Dockerfile`, `src/`, `api/`, `tests/` e `infra/`
próprios —, e descarregado na sua raiz ele cai sobre os arquivos de mesmo nome
que VOCÊ escreveu nos laboratórios.

```
C:\CEDAGI\meu-projeto-integrador\                          ← o SEU projeto, intocado
C:\CEDAGI\meu-projeto-integrador\D4-04-comecar-a-ao1\      ← aqui (ou fora)
```

**Se descompactar dentro do seu projeto, ponha a pasta no `.gitignore`.** Ela
não é sua entrega, e o critério de aceite é sobre o clone limpo do SEU
repositório — pacote de aula embarcado nele só atrapalha a correção. (O teste
do laboratório 01 também avisa quando encontra um projeto dentro do outro.)

## A aplicação de exemplo: o que você vai executar

O stack não sobe vazio. Dentro dele há uma aplicação de exemplo completa — o
domínio da oficina mecânica, o mesmo dos laboratórios — e é ela que faz os seis
serviços demonstrarem o que fazem:

| Arquivo em `src/exemplo/` | O que faz, e o que você vê por causa dele |
|---|---|
| `config.py` | lê as variáveis de ambiente, com padrão. É o que faz "trocar de perfil" ser configuração, e não código |
| `objetos.py` | fala com o armazenamento compatível com S3: cria o compartimento e os cinco prefixos **na subida** |
| `dados.py` | valida os registros do domínio antes de entrarem no banco |
| `rastros.py` | manda cada chamada ao modelo para o destino de observabilidade escolhido |
| `cliente_llm.py` | o cliente com **duas origens** — modelo local ou API —, trocadas por variável |

E em `api/`: `principal.py` (as rotas, mais a preparação da subida — é ela que
cria a extensão de vetores e a tabela `documentos`) e `adaptador_baseline.py`
(a linha de base de fábrica, uma regra trivial, **sem modelo**, para o stack
subir funcional desde o primeiro dia).

É esse conjunto que você vai executar nos seis passos abaixo. Depois, a
entrega troca a aplicação de exemplo pela do SEU projeto — e a última seção
diz, arquivo por arquivo, o que copiar.

---

# Primeira metade: executar o exemplo

Os comandos saem **da pasta `projeto-referencia/`**, exceto os do passo 5, que
saem da pasta onde você descompactou o pacote (a de cima).

## Passo 1 — criar o arquivo de variáveis

```
copy infra\.env.example infra\.env          (Windows)
cp   infra/.env.example infra/.env          (Git Bash, WSL, macOS)
```

**O lugar importa:** o `.env` fica em `projeto-referencia\infra\`, ao lado do
arquivo de orquestração. Na **raiz** do `projeto-referencia/` ele é
**ignorado** — o comando é `docker compose -f infra/docker-compose.yml …`, e o
Compose lê o `.env` da pasta do arquivo que você aponta. O sintoma de errar
isto: um aviso por variável, seis containers `healthy` do mesmo jeito, e o
armazenamento de objetos respondendo `403`.

Agora preencha. O `.env` que você criou no laboratório 02 tem **duas** linhas;
este pede **dezenove nomes** — então o sentido é trazer os seus dois valores
para cá, e não o contrário:

| Variável | Perfil completo | Perfil leve | De onde vem |
|---|---|---|---|
| `POSTGRES_PASSWORD` | a MESMA senha do seu laboratório 02 | vazia | o seu `infra/.env` antigo |
| `BANCO_URL` | **vazia** — a API a monta a partir do serviço `banco` | a linha `postgresql://…` do painel | o seu `.env` antigo, ou o painel |
| `PORTA_BANCO` | vazia (vale 5432); `5433` se a 5432 estiver ocupada na sua máquina | vazia | — |
| `OBJETOS_URL` | **vazia** — a API usa `http://objetos:9000` | a rota S3 do painel (termina em `/s3`) | painel |
| `OBJETOS_ACCESS_KEY` e `OBJETOS_SECRET_KEY` | **você escolhe agora** — são as credenciais do servidor local. Vazias, o bucket responde `403` | as duas chaves do painel | você / painel |
| `OBJETOS_BUCKET` | `projeto` (já vem preenchido) | `projeto` | — |
| `MODELO_ORIGEM` | `local` | `api` | sua decisão |
| `MODELO_URL` / `MODELO_NOME` | `http://modelo:11434/v1` e `qwen2.5:3b-instruct-q4_K_M` | vazias | — |
| `GEMINI_API_KEY` | vazia (ou a sua chave, se escolheu `api`) | a sua chave | **Como criar as contas**, §1 |
| `GEMINI_MODEL` | vazia — o código usa `gemini-3.5-flash-lite`, nome fixado | vazia | — |
| `N8N_ENCRYPTION_KEY` | **obrigatória**: qualquer cadeia longa que você invente | vazia | você |
| `RASTROS_DESTINO` e as `LANGFUSE_*` | o `.env.example` explica rota por rota | idem | **Como criar as contas**, §4 |

**Use senha só com letras e números.** Ela entra dentro de uma URL, e `@ : / #`
quebram o endereço — o sintoma é o banco recusar a conexão com uma mensagem
que não fala de senha.

## Passo 2 — subir o conjunto, com um comando

```
docker compose -f infra/docker-compose.yml up --wait --build
```

O `--wait` não é enfeite: ele só devolve o terminal quando as verificações de
saúde passam. Sem ele o terminal volta antes de a subida criar a extensão de
vetores, a tabela e os cinco prefixos do compartimento — e o passo 3,
executado nessa janela, acusa falhas que não existem.

**Se você já tinha subido antes de preencher o `.env`**, derrube com `-v`
primeiro: `docker compose -f infra/docker-compose.yml down -v`. Senha de banco
e credencial de servidor de objetos **só valem na primeira subida do volume** —
sem o `-v`, o volume velho recusa as novas e a mensagem não fala nem de senha
nem de volume.

No perfil leve o arquivo é o `infra/docker-compose.leve.yml`, e ele sobe **só a
API**: banco, objetos, modelo e observabilidade vêm dos serviços que você
cadastrou. **Quatro variáveis do `.env` deixam de ser opcionais ali**, porque
nada neste perfil tem valor padrão: `BANCO_URL` (a conexão do banco
gerenciado — no curso, o Neon), `OBJETOS_URL` (a rota compatível com S3 do
seu projeto, que termina em `/s3` — no curso, o Supabase) e o par
`OBJETOS_ACCESS_KEY` / `OBJETOS_SECRET_KEY`. Sem elas a API sobe e não
alcança nada, e a `POSTGRES_PASSWORD` fica vazia — não há banco em container
para ela.

## Passo 3 — o relatório item a item

```
docker compose -f infra/docker-compose.yml exec api python scripts/verifica_stack.py
```

**Este roda DE DENTRO do conjunto, e não é detalhe.** No perfil completo o
banco, o armazenamento e o modelo não publicam porta de propósito — eles
existem pelos nomes de serviço, dentro da rede do Compose. Do seu terminal,
`banco` não é um endereço. E é lá dentro que as dependências do projeto de
referência estão instaladas: chamado do seu terminal, com o ambiente virtual
do SEU projeto ativo, o verificador para na primeira que falta (costuma ser o
`boto3`) e diz exatamente isto.

Quer mesmo rodá-lo de fora? `pip install -r requirements.txt`, de dentro do
`projeto-referencia/`. **No perfil leve não há essa diferença** — lá os
serviços são externos e o verificador roda do seu terminal:
`python scripts/verifica_stack.py`. E, se preferir não instalar nada na sua
máquina, de dentro do container do perfil leve também funciona:
`docker compose -f infra/docker-compose.leve.yml exec api python scripts/verifica_stack.py`.

Saída esperada: nenhum ❌. O modelo ainda não baixado aparece como ➖ (aviso) e
**não** derruba o conjunto.

## Passo 4 — ver a aplicação de exemplo respondendo

A rota de saúde cabe numa linha de console:

```
curl http://localhost:8000/health
```

O que ela devolve, medido:

```
{"pronto":true,"detalhe":{"api":"ok","banco":"ok","objetos":"ok","automacao":"ok","rastros":"ok"}}
```

**A rota que decide é melhor pelo navegador.** A documentação da API nasce
sozinha a partir dos modelos: abra `http://localhost:8000/docs`, escolha
`POST /decidir`, clique em *Try it out* e envie este corpo:

```json
{"texto": "bomba com vibracao alta", "prioridade": 2}
```

A resposta, medida:

```
{"decisao":{"decisao":"atender agora","fonte":"baseline (regra por prioridade)"}}
```

O campo `fonte` é o que a auditoria vai pedir: quem decidiu. A regra de fábrica
é trivial de propósito — **o seu raciocínio da D2 entra no lugar dela**.

(Por `curl` também dá, mas a linha fica longa e cheia de aspas escapadas: é
`-X POST`, com `-H "Content-Type: application/json"` e o corpo acima em `-d`.
Pelo `/docs` você não escapa nada.)

## Passo 5 — a busca por similaridade (o item 5 da entrega)

Agora **da pasta de cima** (onde estão `rodar-sql.py` e `vetores/`). Estas
ferramentas rodam na SUA máquina, e por isso o stack de referência **já
publica a porta do banco** em `127.0.0.1:5432` — você não edita arquivo nenhum
para isto funcionar.

```
pip install "psycopg[binary]"
set BANCO_URL=postgresql://postgres:<a senha do passo 1>@localhost:5432/projeto
python rodar-sql.py vetores/carregar.sql
```

(no PowerShell, `$env:BANCO_URL = "postgresql://…"`; no Git Bash, `export`.)

A tabela `documentos` **já existe** — quem a criou foi a subida da API, no
passo 2. A última linha da carga é a conferência: `documentos_carregados | 50`.

Falta o índice e a consulta, que são o que você preencheu no **laboratório
03**. O arquivo está no pacote `D4-02`, e o executor aceita caminho de
qualquer lugar:

```
python rodar-sql.py ..\D4-02-laboratorios-E2\esqueleto-lab03\02-indexar-e-buscar.sql
```

Os cinco vizinhos mais próximos aparecem com o trecho legível de cada um. **É
essa saída que o item 5 pede demonstrada** — com os trechos do SEU domínio,
quando você trocar os vetores pelos seus (a receita `gerar-vetores.py`, do
`D4-02`, gera).

## Passo 6 — derrubar

```
docker compose -f infra/docker-compose.yml down        # o dado sobrevive
docker compose -f infra/docker-compose.yml down -v     # apaga os volumes
```

Banco, objetos, fluxos e rastros estão em volumes nomeados: `down` destrói
containers e o dado fica. O `-v` é o que faz o dado MORRER — use de propósito,
e use quando for trocar senha ou credencial de objetos.

---

# Segunda metade: copiar para o seu projeto

Executado o exemplo, é hora de **copiar** os arquivos que a entrega pede. A
entrega é o SEU repositório, com os cinco itens — não esta pasta.

## O que copiar, e para onde

Os destinos são relativos à raiz do seu projeto
(`C:\CEDAGI\meu-projeto-integrador\`, se você seguiu o nome sugerido):

| Copiar de `projeto-referencia\` | Copiar para | Sobrescreve? | O que editar depois de copiar |
|---|---|---|---|
| `infra\docker-compose.yml` | `infra\docker-compose.yml` | **não** — o seu laboratório 02 criou `docker-compose.completo.yml`, outro nome | o serviço da aplicação: `build.context`, o `command` com o SEU pacote, e o `name:` do projeto. É o **item 1** |
| `infra\.env.example` | `infra\.env.example` | **sim** — o do laboratório 02 tem duas linhas | apague as variáveis que o seu stack não usa. **Sem valores**, nem de exemplo |
| `infra\README.md` | `infra\README.md` | não | reescreva com os comandos que VOCÊ rodou. É o **item 3** |
| `scripts\verifica_stack.py` | `scripts\verifica_stack.py` | não (pasta nova) | as duas linhas `from exemplo…` passam a apontar para o seu pacote. É o **item 4** |
| `src\exemplo\objetos.py` | `src\<o seu pacote>\objetos.py` | **confira antes** — veja o aviso abaixo | nada: ele não importa nada do pacote |

Em uma linha de console, do `projeto-referencia/` (ajuste o nome do seu
pacote):

```powershell
copy infra\docker-compose.yml  C:\CEDAGI\meu-projeto-integrador\infra\
copy infra\.env.example        C:\CEDAGI\meu-projeto-integrador\infra\
copy infra\README.md           C:\CEDAGI\meu-projeto-integrador\infra\
mkdir C:\CEDAGI\meu-projeto-integrador\scripts
copy scripts\verifica_stack.py C:\CEDAGI\meu-projeto-integrador\scripts\
copy src\exemplo\objetos.py    C:\CEDAGI\meu-projeto-integrador\src\<o seu pacote>\
```

**O `objetos.py` existe aqui porque o verificador o importa** — copiado
sozinho, o item 4 não roda no seu projeto. Se preferir escrever um verificador
mais simples, do zero, com `psycopg` e `httpx` direto: **vale igual**, e aí
não copie nem ele.

> **Antes de copiar qualquer arquivo para dentro do SEU pacote, confira se já
> existe um com aquele nome.** Copiar por cima de um módulo seu apaga o que
> estava lá, e o erro aparece longe: no projeto padrão do curso, o
> `src/ams/config.py` traz `Configuracao`, `ErroConfig` e `carregar_config` —
> perdê-lo derruba metade da suíte de testes, com um `ImportError` que fala de
> OUTRO arquivo. É por isso que o `objetos.py` deste pacote **não** depende de
> um `config.py`: ele traz as três linhas de que precisa. Se o seu pacote já
> tiver um `objetos.py`, copie com outro nome (`objetos_nuvem.py`) e ajuste o
> `import` do verificador.

## O que NÃO copiar

| | Por quê |
|---|---|
| `Dockerfile` e `.dockerignore` | o seu é o do **laboratório 01**, feito para o seu projeto. O item 2 é ele |
| `api/principal.py` e `api/adaptador_baseline.py` | o seu `api/` é o do **laboratório 04**, com a sua linha de base |
| `src/exemplo/cliente_llm.py` | **não se copia**: o `medir.py` do laboratório 05 o lê de onde ele está, com `--referencia <a pasta projeto-referencia>` |
| `src/exemplo/config.py` | **nunca** — é o nome mais perigoso da pasta: o seu pacote provavelmente já tem um, com outro conteúdo. O `objetos.py` foi feito para não precisar dele |
| `src/exemplo/dados.py` e `rastros.py` | modelo de leitura, não de cópia — o seu domínio tem os registros dele |
| `tests/` | são os testes da aplicação de exemplo |
| `infra/.env` | **o `.env` nunca se copia** — nem para o seu projeto, nem para o repositório. O que viaja é o `.env.example`, sem valores |
| `vetores/` e `rodar-sql.py` | insumo e ferramenta do item 5; rodam de onde você descompactou |

## E o `requirements.txt` do seu projeto

Ganha o que você passou a importar — a dependência viaja com quem a importa:

```
boto3==1.36.6
psycopg[binary]==3.2.4
httpx==0.28.1
```

**Já está lá? Não acrescente linha nenhuma.** Linha repetida com versão
diferente é conflito de resolução, e o erro aparece na construção da imagem,
longe daqui.

## E então o teste que vale

```
# 1. numa pasta NOVA e VAZIA, fora do seu projeto
git clone <o seu repositório> conferencia
cd conferencia
# 2. o arquivo de variáveis, a partir do exemplo — e em infra/
cp infra/.env.example infra/.env
# 3. um comando
docker compose -f infra/docker-compose.yml up --wait
# 4. o seu verificador, de dentro do conjunto (perfil completo)
docker compose -f infra/docker-compose.yml exec api python scripts/verifica_stack.py
```

O `conferir-ao1.py` deste pacote roda essa sequência de conferências sobre o
clone e diz o que faltou:

```
python conferir-ao1.py <a pasta do clone>
```

---

## A ordem que economiza tempo

1. **Decida o caminho** — padrão ou desafio. Não há nada a avisar antes, e
   trocar depois é permitido: o caminho aparece na entrega.
2. **Execute o stack de referência como ele veio** — os seis passos da
   primeira metade. Se ele não sobe na sua máquina, o problema é de ambiente e
   não do seu projeto, e é melhor descobrir isso agora.
3. **Copie os arquivos** da segunda metade e troque a aplicação de exemplo pela
   sua, **um serviço de cada vez**.
4. **Escreva a explicação enquanto faz**, e não no fim. É nela que entram o
   número que apareceu e a mensagem de erro que você viu — e essas duas coisas
   você não lembra depois.
5. **Rode o teste do clone limpo** antes de entregar.

Experimentar no stack de referência é permitido e recomendado: suba, quebre,
troque a aplicação de exemplo pela sua ali dentro para ver se encaixa. **Nada
disso é entrega** — a entrega é o que está no seu repositório.

## Dois avisos que valem mais que o resto

**O `.env` nunca vai para o repositório.** O que vai é o `.env.example`, com os
nomes e nenhum valor. Se uma senha for enviada por engano, trocar a senha é
obrigatório: apagar o arquivo não a tira do histórico.

**Volume nomeado, e não pasta da sua máquina.** Se o seu projeto mora em unidade
sincronizada, o vínculo com pasta local nasce sem erro e o container vê a pasta
vazia. É a armadilha mais cara do primeiro sábado, e ela volta aqui.

## Se você não conseguiu baixar o modelo

Use os vetores pré-calculados para o item 5, e siga. **Não há prejuízo nenhum** —
o item avalia a busca por similaridade sobre o seu domínio, e não a sua largura
de banda. Diga no guia de infraestrutura que foi por essa rota.
