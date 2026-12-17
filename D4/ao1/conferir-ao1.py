# -*- coding: utf-8 -*-
"""`conferir-ao1` — o critério de aceite da Atividade Orientada, executável.

Rode isto sobre **o clone limpo**, e não sobre a sua pasta de trabalho:

    git clone <o seu repositório> conferencia
    python conferir-ao1.py conferencia

Ele responde uma pergunta só: *o que você entregou tem a forma que a atividade
pede?* Ele NÃO sobe o stack e NÃO fala com serviço nenhum — quem faz isso é o
seu `verifica_stack.py`, que é o item 4 da entrega. São programas diferentes de
propósito: um confere a ENTREGA, o outro confere o STACK.

Três estados, como o verificador do stack: ✅ passa, ❌ falha, ➖ não é falha
nem passagem — é o que este programa não tem como decidir sozinho, e que o
professor olha.

Código de saída: 0 se nada falhou, 1 se algo falhou, 2 se o caminho recebido
não é uma pasta. Só biblioteca padrão: ele roda em qualquer máquina com Python,
sem instalar nada.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TITULO = "Conferência da Atividade Orientada 1"

# Um caminho absoluto de máquina dentro de arquivo de configuração é a terceira
# das três coisas que só aparecem no clone limpo.
#
# A lookbehind não é enfeite: sem ela, `dados_banco:/var/lib/...` (nome de
# volume, correto) e `http://banco:5432` (rota, correta) casavam com a letra
# antes dos dois-pontos, e o programa acusava as duas coisas mais comuns de
# um arquivo certo. Só conta letra de unidade que começa um valor.
CAMINHO_ABSOLUTO = re.compile(
    r"(?<![A-Za-z0-9_.-])[A-Za-z]:[\\/]{1,2}[A-Za-z0-9_.]"
    # `(?<!:)` porque `dados_n8n:/home/node/.n8n` é o caminho DENTRO do
    # container, e está certo; o que interessa é `/home/...` como valor.
    r"|(?<!:)/home/[a-z]"
    r"|(?<!:)/Users/"
)

# Variáveis cujo valor no exemplo seria segredo. `OBJETOS_BUCKET=projeto` ou
# `API_PORT=8000` são padrões sem segredo nenhum, e proibi-los seria trocar
# uma regra de segurança por uma regra de arrumação.
NOME_DE_SEGREDO = re.compile(
    r"SENHA|PASSWORD|SECRET|_KEY|TOKEN|CREDENCIAL|DSN|BANCO_URL|DATABASE_URL",
    re.I,
)


class Item:
    """Uma verificação em três estados. Só `falhou` derruba o conjunto."""

    def __init__(self, titulo: str, estado: str, detalhe: str = "", fazer: str = ""):
        self.titulo = titulo
        self.estado = estado  # "ok", "falhou" ou "neutro"
        self.detalhe = detalhe
        self.fazer = fazer

    def imprimir(self) -> None:
        marca = {"ok": "✅", "falhou": "❌", "neutro": "➖"}[self.estado]
        print(f"{marca} {self.titulo}")
        if self.detalhe:
            print(f"      {self.detalhe}")
        if self.fazer and self.estado != "ok":
            print(f"      o que fazer: {self.fazer}")


def _ler(caminho: Path) -> str:
    """O conteúdo, ou cadeia vazia se o arquivo não existe ou não abre."""
    try:
        return caminho.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _achar(raiz: Path, *nomes: str) -> Path | None:
    """O primeiro dos nomes que existir, relativo à raiz."""
    for nome in nomes:
        alvo = raiz / nome
        if alvo.exists():
            return alvo
    return None


# ── as verificações, uma função cada ─────────────────────────────────────────


def confere_compose(raiz: Path) -> list[Item]:
    arquivo = _achar(raiz, "infra/docker-compose.yml", "infra/docker-compose.yaml",
                     "docker-compose.yml", "docker-compose.yaml")
    if arquivo is None:
        return [Item(
            "O arquivo de orquestração existe", "falhou",
            "nenhum docker-compose.yml encontrado",
            "o item 1 pede `infra/docker-compose.yml`; confira se ele foi para o "
            "repositório, e não só para a sua pasta",
        )]

    texto = _ler(arquivo)
    onde = arquivo.relative_to(raiz).as_posix()
    itens = [Item("O arquivo de orquestração existe", "ok", onde)]

    # Os três serviços mínimos. A busca é por evidência no texto, e não por
    # nome fixo: o serviço do SEU projeto tem o nome que você quis.
    tem_vetor = "pgvector" in texto or "vector" in texto.lower()
    itens.append(Item(
        "Banco com busca vetorial", "ok" if tem_vetor else "falhou",
        "imagem com `pgvector`" if tem_vetor else "nenhuma menção a `pgvector`",
        "o item 1 pede Postgres com a extensão `pgvector` — a imagem "
        "`pgvector/pgvector` já vem com ela",
    ))

    tem_objetos = bool(re.search(r"minio|s3|storage|objeto", texto, re.I))
    itens.append(Item(
        "Armazenamento de objetos", "ok" if tem_objetos else "falhou",
        "" if tem_objetos else "nenhum serviço de armazenamento reconhecido",
        "é a peça a mais desta atividade: o armazenamento demonstrado no "
        "primeiro sábado, agora no seu arquivo",
    ))

    tem_app = "build:" in texto or "build :" in texto
    itens.append(Item(
        "A aplicação do seu projeto, construída aqui", "ok" if tem_app else "falhou",
        "" if tem_app else "nenhum serviço com `build:`",
        "a sua aplicação entra por `build:`, apontando para o seu Dockerfile — "
        "uma imagem pronta de terceiro não é o seu projeto",
    ))

    # Verificação de saúde: contada, não interpretada.
    saudes = len(re.findall(r"healthcheck\s*:", texto))
    # Só o que está DENTRO de `services:`. Sem este recorte, os volumes
    # nomeados — que têm o mesmo recuo — entram na conta, e o programa avisa
    # que faltam verificações de saúde num arquivo que não tem falta nenhuma.
    dentro = ""
    partes = re.split(r"^([a-z]+)\s*:\s*$", texto, flags=re.M)
    for k in range(1, len(partes) - 1, 2):
        if partes[k] == "services":
            dentro = partes[k + 1]
    servicos = len(re.findall(r"^\s{2}[a-z0-9_-]+\s*:\s*$", dentro or texto, re.M))
    if saudes == 0:
        itens.append(Item(
            "Verificação de saúde nos serviços", "falhou",
            "nenhum `healthcheck:`",
            "sem ela, `up --wait` devolve o terminal quando o container está "
            "RODANDO, e não quando está PRONTO — é o defeito número um da "
            "devolutiva",
        ))
    elif servicos and saudes < servicos - 1:
        itens.append(Item(
            "Verificação de saúde nos serviços", "neutro",
            f"{saudes} verificações para cerca de {servicos} serviços",
            "confira se falta alguma: quem depende de um serviço sem "
            "verificação sobe antes de ele estar pronto",
        ))
    else:
        itens.append(Item("Verificação de saúde nos serviços", "ok",
                          f"{saudes} encontradas"))

    # Volume nomeado, e não pasta da máquina. Um vínculo com pasta local dentro
    # da lista de volumes de um serviço é a armadilha da unidade sincronizada.
    vinculo_local = re.search(r"^\s*-\s*(\.{1,2}/|[A-Za-z]:[\\/])", texto, re.M)
    tem_bloco_volumes = re.search(r"^volumes\s*:", texto, re.M)
    if vinculo_local:
        itens.append(Item(
            "Volume nomeado, e não pasta da máquina", "neutro",
            f"há vínculo com pasta local: {vinculo_local.group(0).strip()}",
            "confira se é o contexto de construção (aceitável) ou um volume de "
            "dados (não é): pasta em unidade sincronizada nasce sem erro e o "
            "container vê a pasta vazia",
        ))
    elif tem_bloco_volumes:
        itens.append(Item("Volume nomeado, e não pasta da máquina", "ok"))
    else:
        itens.append(Item(
            "Volume nomeado, e não pasta da máquina", "falhou",
            "nenhum bloco `volumes:` no arquivo",
            "sem volume nomeado, os dados do banco somem quando o container é "
            "recriado",
        ))
    return itens


def confere_imagem(raiz: Path) -> list[Item]:
    dockerfile = _achar(raiz, "Dockerfile", "docker/Dockerfile", "infra/Dockerfile")
    if dockerfile is None:
        return [Item("O arquivo de imagem existe", "falhou", "nenhum Dockerfile",
                     "o item 2 pede o Dockerfile da sua aplicação")]

    texto = _ler(dockerfile)
    estagios = len(re.findall(r"^\s*FROM\s", texto, re.M | re.I))
    itens = [Item("O arquivo de imagem existe", "ok",
                  dockerfile.relative_to(raiz).as_posix())]
    itens.append(Item(
        "Construção em dois estágios", "ok" if estagios >= 2 else "falhou",
        f"{estagios} instrução(ões) FROM",
        "o item 2 pede dois estágios, como no laboratório 01: um que constrói "
        "e um que só carrega o resultado",
    ))
    tem_ignore = (raiz / ".dockerignore").exists()
    itens.append(Item(
        "`.dockerignore` ao lado", "ok" if tem_ignore else "falhou",
        "" if tem_ignore else "não encontrado",
        "sem ele, a sua pasta inteira entra no contexto de construção — "
        "inclusive `.env` e `.git`",
    ))
    return itens


def confere_guia_e_verificador(raiz: Path) -> list[Item]:
    itens: list[Item] = []

    guia = _achar(raiz, "infra/README.md", "README.md", "infra/LEIA-ME.md")
    if guia is None:
        itens.append(Item("O guia de infraestrutura existe", "falhou", "",
                          "o item 3 pede `infra/README.md`"))
    else:
        texto = _ler(guia)
        comandos = texto.count("```")
        itens.append(Item(
            "O guia de infraestrutura existe", "ok",
            f"{guia.relative_to(raiz).as_posix()}, {len(texto)} caracteres"))
        itens.append(Item(
            "O guia traz comandos", "ok" if comandos >= 2 else "neutro",
            f"{comandos // 2} bloco(s) de comando",
            "o item 3 pede os comandos de subida e de verificação — e cada um "
            "deles executado por você antes de entregar",
        ))

    verificador = _achar(raiz, "scripts/verifica_stack.py", "verifica_stack.py",
                         "scripts/verificar_stack.py")
    itens.append(Item(
        "O verificador de stack existe", "ok" if verificador else "falhou",
        verificador.relative_to(raiz).as_posix() if verificador else "",
        "o item 4 pede `scripts/verifica_stack.py`, com relatório item a item",
    ))
    return itens


def confere_variaveis(raiz: Path) -> list[Item]:
    itens: list[Item] = []
    exemplo = _achar(raiz, ".env.example", "infra/.env.example", ".env.exemplo")
    if exemplo is None:
        itens.append(Item(
            "O exemplo de variáveis existe", "falhou", "",
            "o critério de aceite diz que o colega cria o `.env` A PARTIR do "
            "exemplo — sem ele, ninguém sobe o seu stack",
        ))
    else:
        texto = _ler(exemplo)
        com_valor = [
            linha.strip() for linha in texto.splitlines()
            if "=" in linha and not linha.strip().startswith("#")
            and linha.split("=", 1)[1].strip()
            and NOME_DE_SEGREDO.search(linha.split("=", 1)[0])
        ]
        itens.append(Item("O exemplo de variáveis existe", "ok",
                          exemplo.relative_to(raiz).as_posix()))
        itens.append(Item(
            "O exemplo não carrega segredo nenhum",
            "ok" if not com_valor else "falhou",
            "" if not com_valor else f"{len(com_valor)} linha(s) com valor, "
            f"a primeira: {com_valor[0].split('=')[0]}=…",
            "senha, chave e token entram no exemplo como NOME e nada mais — "
            "nem o valor real, nem um valor plausível, que é pior porque parece "
            "seguro. Valor padrão sem segredo (uma porta, o nome de um bucket) "
            "pode ficar, e ajuda quem sobe o seu stack",
        ))

    # O `.env` não pode ter viajado no repositório. Se ele está no clone, ele
    # foi versionado — e uma senha versionada continua no histórico depois de
    # apagada.
    env = [p for p in (raiz / ".env", raiz / "infra" / ".env") if p.exists()]
    itens.append(Item(
        "O `.env` NÃO está no repositório", "ok" if not env else "falhou",
        "" if not env else f"encontrado: {env[0].relative_to(raiz).as_posix()}",
        "tire-o do repositório e ponha `.env` no `.gitignore`. Se ele já foi "
        "enviado com senha dentro, troque a senha: apagar o arquivo não o tira "
        "do histórico",
    ))
    return itens


def confere_caminhos_absolutos(raiz: Path) -> list[Item]:
    """A terceira coisa que só aparece no clone limpo."""
    suspeitos: list[str] = []
    for alvo in list(raiz.rglob("*.yml")) + list(raiz.rglob("*.yaml")) + \
            list(raiz.rglob("*.env.example")) + list(raiz.rglob("Dockerfile")):
        if ".git" in alvo.parts:
            continue
        for numero, linha in enumerate(_ler(alvo).splitlines(), 1):
            if linha.strip().startswith("#"):
                continue
            if CAMINHO_ABSOLUTO.search(linha):
                suspeitos.append(f"{alvo.relative_to(raiz).as_posix()}:{numero}")
    return [Item(
        "Nenhum caminho absoluto da sua máquina", "ok" if not suspeitos else "neutro",
        "" if not suspeitos else "; ".join(suspeitos[:3]),
        "confira cada um: caminho da sua máquina dentro de configuração funciona "
        "para você e para mais ninguém. Se for caminho de dentro do container, "
        "está certo e esta linha é só um aviso",
    )]


def confere_busca(raiz: Path) -> list[Item]:
    """O item 5 é o único que este programa não consegue decidir sozinho."""
    pistas = [
        p.relative_to(raiz).as_posix()
        for p in raiz.rglob("*.py")
        if ".git" not in p.parts
        and re.search(r"vizinho|similar|embedding|vetor|busca", p.name, re.I)
    ]
    return [Item(
        "A busca por similaridade, demonstrada", "neutro",
        ("possível arquivo: " + pistas[0]) if pistas else "nada localizado pelo nome",
        "este programa não julga o item 5 — ele precisa de banco de pé e de "
        "domínio seu. Deixe no guia o comando que gera os 50 trechos e "
        "recupera os 5 vizinhos, para o professor rodar",
    )]


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(f"{TITULO}\n\nuso: python conferir-ao1.py <a pasta do clone limpo>")
        print("\nClone o SEU repositório numa pasta nova e vazia antes de rodar:")
        print("    git clone <o seu repositório> conferencia")
        return 2
    raiz = Path(argv[1]).expanduser().resolve()
    if not raiz.is_dir():
        print(f"❌ não é uma pasta: {raiz}")
        return 2

    print(f"{TITULO}\n{raiz}\n")
    itens: list[Item] = []
    for grupo in (confere_compose, confere_imagem, confere_guia_e_verificador,
                  confere_variaveis, confere_caminhos_absolutos, confere_busca):
        itens.extend(grupo(raiz))
    for item in itens:
        item.imprimir()

    falhas = [i for i in itens if i.estado == "falhou"]
    olhar = [i for i in itens if i.estado == "neutro"]
    print()
    if falhas:
        print(f"❌ {len(falhas)} item(ns) a corrigir antes de entregar.")
    else:
        print("✅ a forma da entrega está completa.")
    if olhar:
        print(f"➖ {len(olhar)} item(ns) que este programa não decide — "
              "leia o que fazer em cada um.")
    print("\nIsto conferiu a FORMA da entrega. Que o stack suba e responda é o "
          "seu `verifica_stack.py` que diz, com os serviços de pé.")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
