# -*- coding: utf-8 -*-
"""O teste do Laboratório 02 — o mesmo nas três camadas de apoio.

Conferência do critério do slide 15 (palavra por palavra):
  1. os dois serviços sobem;
  2. a aplicação lê e escreve no banco pelo nome do serviço;
  3. o dado continua lá depois de derrubar e subir de novo.

O teste sobe o conjunto pela SUA linha de comando, roda a aplicação, derruba,
sobe de novo e roda de novo: o número da visita tem de crescer de 1 para 2 —
é o dado sobrevivendo ao ciclo de vida do container.

Códigos de saída: 0 passou; 1 falhou; 2 não foi possível verificar — o
estado não permitiu testar (o Docker não respondeu, falta estrutura no
projeto ou falta preencher o arquivo de variáveis). O ℹ ou ⚠ impresso
acima diz QUAL dos três, e nenhum deles quer dizer que o seu arquivo
está errado.

Uso:  python teste-lab02.py infra/docker-compose.completo.yml
      python teste-lab02.py infra/docker-compose.leve.yml
Entrega: python teste-lab02.py infra/… > saida-lab02.txt

AVISO DE TEMPO: construir a imagem e esperar o banco aceitar conexão leva de
dezenas de segundos a alguns minutos. O teste avisa a cada etapa — não o
interrompa.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

for canal in (sys.stdout, sys.stderr):
    if hasattr(canal, "reconfigure"):
        canal.reconfigure(encoding="utf-8", errors="replace")

ESPERA_MAXIMA_S = 180


def _rodar(args: list[str], timeout: int = 600) -> tuple[int, str]:
    """Executa um comando e devolve (código, saída). Nunca levanta exceção."""
    try:
        feito = subprocess.run(
            args, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
        return feito.returncode, (feito.stdout + feito.stderr)
    except FileNotFoundError:
        return 127, f"comando não encontrado: {args[0]}"
    except subprocess.TimeoutExpired:
        return 124, f"tempo esgotado ({timeout} s)"


def _diagnostico(o_que: str, o_que_fazer: str) -> None:
    print(f"  ❌ {o_que}")
    print(f"     o que fazer: {o_que_fazer}")


def _ultima_linha(saida: str) -> str:
    linhas = saida.strip().splitlines()
    return linhas[-1] if linhas else ""


def _linhas_de_erro(saida: str, quantas: int = 8) -> str:
    """As linhas que explicam a falha — nunca só a última.

    O Docker fecha o relatório de construção com um link ("View build
    details…"). Quem imprime a ÚLTIMA linha imprime o link e esconde o erro,
    exatamente quando ele é mais necessário. Esta função prefere as linhas
    que o próprio Docker marca como erro e, se não houver nenhuma, devolve as
    últimas linhas úteis — descartando o link.
    """
    uteis = [linha.rstrip() for linha in saida.splitlines()
             if linha.strip() and "View build details" not in linha]
    marcadas = [linha for linha in uteis
                if "ERROR" in linha
                or "error:" in linha.lower()
                or "failed to" in linha.lower()]
    escolhidas = (marcadas or uteis)[-quantas:]
    return "\n".join("  " + linha for linha in escolhidas)


def _resumo_do_pytest(saida: str) -> str:
    """A linha de contagem do pytest — que não é a última da saída.

    O pytest 9 com `-q` não imprime "N passed", e muitos projetos carregam
    `-q` no próprio `pyproject.toml`; depois do resumo ainda saem linhas de
    aviso. Por isso a contagem se procura pelo conteúdo, e de baixo para
    cima.
    """
    for linha in reversed([l.strip() for l in saida.splitlines() if l.strip()]):
        if "passed" in linha or "failed" in linha or " error" in linha:
            return linha.strip("= ")
    return _ultima_linha(saida)


def _rodar_app(arquivo: Path) -> tuple[int, str, str]:
    """Executa a aplicação (`compose run --rm app`) e devolve (código, saída, log)."""
    codigo, saida = _rodar(
        ["docker", "compose", "-f", str(arquivo), "run", "--rm", "app"]
    )
    log = ""
    if codigo == 0:
        _, log = _rodar(["docker", "compose", "-f", str(arquivo), "logs", "app"])
    return codigo, saida, log or saida


def _esperar_app_terminar(arquivo: Path) -> None:
    """Aguarda o container da app terminar (ela é de uma execução só)."""
    inicio = time.monotonic()
    while time.monotonic() - inicio < ESPERA_MAXIMA_S:
        codigo, saida = _rodar(
            ["docker", "compose", "-f", str(arquivo), "ps", "app", "--format", "json"]
        )
        try:
            entradas = [json.loads(l) for l in saida.strip().splitlines() if l.strip()]
            if entradas and all(e.get("ExitCode") is not None for e in entradas):
                return
        except (ValueError, AttributeError):
            pass
        time.sleep(3)
        print("  … aguardando a aplicação terminar (o banco pode estar aceitando "
              "as primeiras conexões)…", end="\r")
    print()


def _numero_da_visita(log: str) -> int | None:
    """Extrai o número da última linha `visita numero N` do log da aplicação."""
    numero = None
    for linha in log.splitlines():
        trecho = linha.split("visita numero")[-1].strip() if "visita numero" in linha else ""
        if trecho and trecho[0].isdigit():
            numero = int("".join(c for c in trecho if c.isdigit()))
    return numero


def _variaveis_exigidas(texto_compose: str) -> list[str]:
    """As variáveis que o compose lê do ambiente, na ordem em que aparecem."""
    vistas: list[str] = []
    for nome in re.findall(r"\$\{(\w+)\}", texto_compose):
        if nome not in vistas:
            vistas.append(nome)
    return vistas


# ---------------------------------------------------------------------------
# De onde vem o valor de cada variável que o aluno precisa preencher.
#
# Dizer "preencha BANCO_URL" não ajuda quem ainda não criou a conta: o valor
# não se inventa, ele se copia do painel de um provedor que a pessoa precisa
# escolher primeiro. Cada linha abaixo diz ONDE, e nomeia o documento.
# ---------------------------------------------------------------------------
_DE_ONDE_VEM = {
    "BANCO_URL": [
        "esta é a linha de conexão do banco GERENCIADO (perfil leve): ela se",
        "copia do painel do provedor, e começa com postgresql://",
        "Se você ainda não tem o banco:",
        "  1. o documento 'O mapa do gratuito', seção 2, lista as três opções",
        "     sem cartão e diz qual escolher — e a seção 'Onde se faz cada",
        "     cadastro' dá o endereço;",
        "  2. o documento 'Como criar as contas' tem o passo a passo.",
        "  Os dois viajam no pacote de abertura (D4-00).",
        "Se o seu perfil é o COMPLETO, você não precisa desta variável — use",
        "o arquivo do perfil completo, e preencha POSTGRES_PASSWORD.",
    ],
    "POSTGRES_PASSWORD": [
        "esta é a senha do banco em CONTAINER (perfil completo), e quem a",
        "escolhe é você — não há painel nem provedor. Use letras e números:",
        "ela entra dentro de uma URL, e caractere como @ : / # quebra o",
        "endereço, com um erro que não menciona a senha.",
    ],
    "OBJETOS_URL": [
        "o endereço do armazenamento de objetos. No perfil COMPLETO é o nome",
        "do serviço do próprio conjunto; no LEVE, a rota compatível com S3 do",
        "seu provedor — 'O mapa do gratuito', seção 3, lista as opções.",
    ],
    "GEMINI_API_KEY": [
        "a chave do modelo por API, criada por você em aistudio.google.com",
        "('O mapa do gratuito', seção 5, opção 3). Ela nunca vai para arquivo",
        "versionado: vive no .env, que fica fora do repositório.",
    ],
}


def _dizer_de_onde_vem(nomes: list[str]) -> None:
    """Imprime, para cada variável vazia reconhecida, de onde o valor vem."""
    for nome in nomes:
        linhas = _DE_ONDE_VEM.get(nome)
        if not linhas:
            continue
        print()
        print(f"  sobre a {nome}:")
        for linha in linhas:
            print(f"     {linha}")


def _vazias_no_env(caminho_env: Path, exigidas: list[str]) -> list[str]:
    """Quais das exigidas estão AUSENTES ou com valor vazio no .env.

    Vazia e ausente dão no mesmo resultado e por isso são tratadas juntas: o
    Compose entrega `POSTGRES_PASSWORD=` ao container do banco como uma senha
    vazia, e a imagem do PostgreSQL recusa subir sem senha. O container entra
    em laço de reinício, a condição de saúde nunca passa, e a mensagem que o
    Compose devolve fala de dependência insalubre — sem citar o .env em
    momento nenhum. É a armadilha mais cara deste laboratório, e ela não está
    no arquivo que o aluno acabou de escrever.
    """
    valores: dict[str, str] = {}
    for linha in caminho_env.read_text(encoding="utf-8", errors="replace").splitlines():
        limpa = linha.strip()
        if limpa and not limpa.startswith("#") and "=" in limpa:
            nome, _, valor = limpa.partition("=")
            valores[nome.strip()] = valor.strip()
    return [n for n in exigidas if not valores.get(n)]


def _conferir(arquivo: Path) -> int:
    if len(sys.argv) < 2:
        print("uso: python teste-lab02.py infra/docker-compose.completo.yml")
        return 2
    # Este teste espera o ARQUIVO DE ORQUESTRAÇÃO. Receber uma pasta quer
    # dizer, quase sempre, que a pessoa quis o teste de outro laboratório.
    if arquivo.is_dir():
        print("ℹ  o argumento é uma PASTA, e este teste espera o arquivo de")
        print("   orquestração (o .yml da pasta infra/ do projeto):")
        print(f"     {arquivo}")
        print()
        print("   Este é o teste do laboratório 02 (o stack mínimo).")
        print("   Os testes da disciplina, e o argumento de cada um:")
        print("     laboratório 01   python teste-lab01.py <pasta do projeto>")
        print("     laboratório 02   python teste-lab02.py infra/<arquivo-de-orquestracao>.yml")
        print("     laboratório 03   python teste-lab03.py")
        print("     laboratório 04   python teste-lab04.py infra/<arquivo-de-orquestracao>.yml")
        print("     laboratório 05   python teste-lab05.py")
        print("     laboratório 06   python teste-lab06.py <pasta do projeto>")
        return 2

    print("Verificação do Laboratório 02 — o stack mínimo")
    print(f"arquivo: {arquivo}")
    print("aviso de tempo: construir e esperar o banco leva de dezenas de "
          "segundos a minutos. Não interrompa.")
    print("-" * 62)

    if not arquivo.exists():
        _diagnostico(f"não achei o arquivo {arquivo}",
                     "confira o caminho — o compose mora na pasta infra/ do projeto")
        return 2

    codigo, saida = _rodar(["docker", "version", "--format", "{{.Server.Version}}"])
    if codigo != 0:
        print("⚠️  o Docker não respondeu — não foi possível verificar (não é um erro do seu arquivo)")
        _diagnostico(
            "Docker ausente ou parado",
            "instale o motor (ver As três rotas, do pacote de abertura) e confira "
            "com `docker --version`; depois rode este teste de novo",
        )
        return 2

    # Pré-requisito: o .env ao lado do compose (o exercício do item 3 do slide).
    env_local = arquivo.parent / ".env"
    if not env_local.exists():
        print("⚠️  não foi possível verificar — falta estrutura")
        _diagnostico(
            f"não achei {env_local.name} ao lado do compose",
            "crie-o a partir do .env.example e preencha a variável do seu perfil "
            "(slide 15, item 4)",
        )
        return 2

    exigidas = _variaveis_exigidas(arquivo.read_text(encoding="utf-8", errors="replace"))
    vazias = _vazias_no_env(env_local, exigidas)
    if vazias:
        print("⚠️  não foi possível verificar — falta preencher o .env")
        _diagnostico(
            f"o {env_local.name} tem {', '.join(vazias)} sem valor",
            f"abra {env_local} e preencha {vazias[0]} — este compose lê essa "
            "variável do ambiente, e valor vazio NÃO é o mesmo que valor "
            "ausente: o serviço recebe a variável vazia e recusa subir",
        )
        _dizer_de_onde_vem(vazias)
        return 2

    falhas = 0

    # ── 1. os dois serviços sobem ────────────────────────────────────────────
    print("\n[1/3] subindo o conjunto (build + espera de saúde; pode demorar)…")
    codigo, saida = _rodar(
        ["docker", "compose", "-f", str(arquivo), "up", "--build", "-d"]
    )
    if codigo != 0:
        _diagnostico(
            "o conjunto não subiu",
            "leia as linhas de erro abaixo (o Docker fecha o relatório com um "
            "link, que não é o erro); as marcações ┌ PREENCHER ┐ ainda estão "
            "no arquivo?",
        )
        print(_linhas_de_erro(saida))
        return 1
    ps_codigo, ps_saida = _rodar(
        ["docker", "compose", "-f", str(arquivo), "ps", "--format", "json"]
    )
    nomes = []
    try:
        for linha in ps_saida.strip().splitlines():
            if linha.strip():
                nomes.append(json.loads(linha).get("Service", "?"))
    except ValueError:
        pass
    print(f"  ✅ serviços de pé: {', '.join(sorted(nomes)) or '(nenhum?)'}")

    # ── 2. a aplicação lê e escreve pelo nome do serviço ─────────────────────
    print("\n[2/3] rodando a aplicação pela primeira vez…")
    _esperar_app_terminar(arquivo)
    codigo, saida, log = _rodar_app(arquivo)
    if codigo != 0:
        # Esta falha tem TRÊS causas comuns, e duas não têm nada a ver com a
        # BANCO_URL — apontar sempre para ela mandava procurar no lugar
        # errado (achado da reexecução de 10/2026).
        if "No module named" in log and "psycopg" in log:
            _diagnostico(
                "a biblioteca do banco não está DENTRO da imagem "
                "(`ModuleNotFoundError: psycopg`)",
                "acrescente `psycopg[binary]` ao requirements.txt do projeto "
                "(enunciado, seção 1) e suba de novo com `--build`: a "
                "construção passa sem ela, e o container morre na primeira "
                "linha que importa o banco",
            )
        elif "password authentication failed" in log:
            _diagnostico(
                "o banco recusou a senha",
                "a senha do PostgreSQL só vale na PRIMEIRA subida do volume: "
                "um volume que sobrou de outra execução guarda a senha antiga. "
                "Derrube apagando o volume (`down -v`) e suba de novo — é a "
                "aula do slide 16 acontecendo com você",
            )
        else:
            _diagnostico(
                "a aplicação não conseguiu falar com o banco",
                "a BANCO_URL da app usa o NOME DO SERVIÇO (`banco`), não "
                "localhost? A condição de dependência espera a saúde do banco?",
            )
        print("  " + _ultima_linha(log))
        return 1
    if "resultado:" not in log:
        _diagnostico(
            "a aplicação rodou mas não imprimiu o resultado",
            "a `command` do serviço aponta para o seu demo_banco "
            "(enunciado, seção 0), com o nome do SEU pacote?",
        )
        falhas += 1
    else:
        print(f"  ✅ {log.strip().splitlines()[-1]}")
    antes = _numero_da_visita(log)

    # ── 3. o dado sobrevive a derrubar e subir de novo ───────────────────────
    print("\n[3/3] derrubando (SEM apagar volumes) e subindo de novo…")
    _rodar(["docker", "compose", "-f", str(arquivo), "down"])
    codigo, saida = _rodar(["docker", "compose", "-f", str(arquivo), "up", "-d"])
    if codigo != 0:
        _diagnostico("a segunda subida falhou", "veja a saída abaixo")
        print("  " + _ultima_linha(saida))
        return 1
    codigo, saida, log = _rodar_app(arquivo)
    if codigo != 0 or "resultado:" not in log:
        _diagnostico(
            "a aplicação não rodou na segunda subida",
            "veja a saída abaixo; o banco precisa do volume e da verificação de "
            "saúde nas duas subidas",
        )
        print("  " + _ultima_linha(log))
        return 1
    depois = _numero_da_visita(log)
    if antes is None or depois is None or depois <= antes:
        _diagnostico(
            f"o dado NÃO sobreviveu: contagem antes={antes}, depois={depois}",
            "o volume nomeado está declarado no serviço do banco E na seção "
            "`volumes` de cima? `down` preserva volume; `down -v` não",
        )
        falhas += 1
    else:
        print(f"  ✅ a contagem cresceu ({antes} → {depois}) — o dado sobreviveu à derrubada")

    print("-" * 62)
    if falhas:
        print(f"❌ {falhas} verificação(ões) falharam — os ❌ acima dizem o que fazer")
        return 1
    print("✅ critério do slide 15 cumprido — cole esta saída na entrega")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print("uso: python teste-lab02.py infra/docker-compose.completo.yml")
        return 2
    arquivo = Path(sys.argv[1])
    try:
        return _conferir(arquivo)
    finally:
        # A desmontagem fica aqui, e não no fim do caminho feliz, porque é
        # justamente quando a conferência FALHA que sobra container de pé. Um
        # banco que não consegue subir com `restart: unless-stopped` reinicia
        # para sempre, e sobrevive a desligar a máquina: quem rodasse o teste
        # e fosse dormir acordaria com ele ainda tentando.
        if arquivo.exists():
            _rodar(["docker", "compose", "-f", str(arquivo), "down"], timeout=120)


if __name__ == "__main__":
    raise SystemExit(main())
