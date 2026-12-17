# O stack de referência — como subir

Seis serviços no perfil completo: banco com busca vetorial, armazenamento de
objetos, modelo de linguagem, automação de fluxos, coletor de rastros e a API
do projeto. Os nomes de serviço são os endereços na rede interna — `banco`,
`objetos`, `modelo`, `automacao`, `rastros`, `api`.

## Antes de subir

1. **Docker** rodando (`docker --version` responde).
2. Copie o arquivo de exemplo e preencha:

   ```
   cp infra/.env.example infra/.env      # macOS/Linux
   copy infra\.env.example infra\.env    # Windows
   ```

   No perfil completo, o mínimo para subir é escolher uma senha do banco
   (`POSTGRES_PASSWORD`), um par de credenciais do MinIO (`OBJETOS_ACCESS_KEY`
   e `OBJETOS_SECRET_KEY` — qualquer par de palavras suas) e uma
   `N8N_ENCRYPTION_KEY`. Nenhum desses valores é segredo de provedor; a única
   chave externa do projeto, `GEMINI_API_KEY`, só é usada com
   `MODELO_ORIGEM=api`.

3. O serviço de modelo **não baixa nada na subida**. O stack sobe sem o
   modelo; o download é feito no intervalo (rota do laboratório do E3).

## Perfil completo (Docker local)

A partir da raiz do projeto:

```
docker compose -f infra/docker-compose.yml --env-file infra/.env up -d --build --wait
```

Em outra janela, o relatório item a item — **de dentro da rede do stack**:

```
docker compose -f infra/docker-compose.yml --env-file infra/.env exec api python scripts/verifica_stack.py
```

Saída `0` e nenhum ❌: o stack está de pé.

**O `--wait` do comando acima não é enfeite.** A API tem verificação de saúde,
e o `--wait` só devolve o terminal quando ela responde. Sem ele, o terminal
volta assim que o container está *rodando* — e a subida ainda está criando a
extensão de vetores, a tabela e os cinco prefixos do bucket. O verificador
executado nessa janela acusa três falhas que não existem. Para acompanhar os
registros depois, `docker compose … logs -f`.

**Por que de dentro, e não `python scripts/verifica_stack.py` no seu terminal.**
O banco, o armazenamento de objetos e o modelo não publicam porta, de propósito:
eles existem só pelos nomes de serviço, dentro da rede do Compose (D4-E2 slide
6). Do seu terminal, `banco` não é um endereço, e o verificador acusaria seis
falhas num stack perfeitamente saudável. Ele detecta essa situação e diz o que
fazer, com código de saída `2` — que significa "não foi possível verificar", e
não "o stack está quebrado".

Portas publicadas, e só estas quatro: a API (8000, configurável em
`API_PORT`), o coletor de rastros (6006), a interface da automação (5678) e o
**banco** (5432, configurável em `PORTA_BANCO`). A console do armazenamento de
objetos fica de fora de propósito — o curso conversa com ele por programa, não
pela tela.

A do banco é a única ligada **só** à interface local (`127.0.0.1`), e existe
para as ferramentas que rodam fora do conjunto: o `rodar-sql.py` do
laboratório 03 (que carrega os vetores da Atividade Orientada) e o
`teste-lab03.py`. Quem fala com o banco de dentro continua usando o nome do
serviço — publicar a porta não muda isso. Se a 5432 já estiver ocupada na sua
máquina, o `up` falha com `port is already allocated`: ponha `PORTA_BANCO=5433`
no `.env` e use essa porta na `BANCO_URL` que você passar às ferramentas de
fora.

## Perfil leve (serviços gerenciados)

O arquivo do perfil leve sobe **só a API**; banco (Neon), objetos (Supabase
Storage), modelo (Gemini Flash) e observabilidade (hospedada) vêm do `.env`:

```
docker compose -f infra/docker-compose.leve.yml --env-file infra/.env up -d --build --wait
python scripts/verifica_stack.py
```

No perfil leve o verificador roda do seu terminal mesmo: os serviços são
externos e têm endereço público. É a única diferença de uso entre os dois
perfis.

O código da aplicação é o mesmo arquivo, sem uma linha de diferença. Se algo
em `src/` ou `api/` precisar mudar para o perfil leve funcionar, a
configuração não está saindo do ambiente — pare e reporte.

## API

- `GET /health` — verifica as dependências e reporta uma a uma, em **três**
  estados: `ok`, `falhou`, e o texto da escolha documentada, para o que ficou
  de fora de propósito (a automação vazia no perfil leve, a observabilidade
  hospedada). `"pronto": false` só quando algo **falhou** — uma escolha
  documentada não derruba a prontidão do serviço.
- `POST /decidir` — recebe o caso do domínio e chama o adaptador.
- `GET /docs` — a documentação nasce sozinha, a partir dos modelos.
- `/tools` — o roteador que a disciplina seguinte preenche; chega ligado e
  vazio.

## Os dois perfis não se misturam

Cada arquivo declara o próprio nome de projeto — `d4-stack` e `d4-stack-leve`.
Sem isso o Compose daria a ambos o nome da pasta (`infra`), e subir o perfil
leve depois do completo trocaria a API do stack de pé em vez de criar um
conjunto novo: os outros cinco containers continuariam rodando, comendo memória,
enquanto você acharia que tinha trocado de perfil.

## Derrubar e conservar o dado

```
docker compose -f infra/docker-compose.yml --env-file infra/.env down
```

O dado sobrevive: banco, objetos, fluxos e rastros estão em volumes nomeados.
`down -v` apaga os volumes — é o que faz o dado MORRER, use só de propósito.
