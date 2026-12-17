# -*- coding: utf-8 -*-
"""Executa um arquivo .sql contra o banco do laboratório — sem psql instalado.

Por que este arquivo existe: o laboratório 03 é o único da disciplina que não
precisa de container nenhum, e exigir o cliente `psql` instalado na máquina
(ou um container só para executá-lo) desfaria justamente isso. Este executor
fala com o banco pelo `psycopg`, que o laboratório já exige para o teste —
nenhuma instalação nova, e o mesmo comando nos dois perfis.

Ele entende, além do SQL comum, o comando que é DO psql e o servidor não
conhece — o que carrega os CSVs do pacote:

    \\copy <tabela> FROM 'arquivo.csv' WITH (FORMAT csv, HEADER true)

O caminho do CSV é resolvido a partir da PASTA DO ARQUIVO .sql, e não da
pasta em que você está (o psql faz o contrário, e é por isso que ele exige
`cd vetores` antes).

Uso — os três arquivos do laboratório, nesta ordem:
  python rodar-sql.py esqueleto-lab03/01-criar-a-tabela.sql
  python rodar-sql.py vetores/carregar.sql
  python rodar-sql.py esqueleto-lab03/02-indexar-e-buscar.sql
  (e, quando não quiser definir variável: … --banco postgresql://usuario:senha@host:5432/projeto)

De onde sai a BANCO_URL, nesta ordem: o `--banco`, a variável de ambiente
`BANCO_URL`, um arquivo `.env` ou `infra/.env` desta pasta ou das de cima.
A senha nunca é impressa.

Códigos de saída: 0 executou tudo; 1 o banco recusou algum comando (a
mensagem dele aparece inteira); 2 não foi possível executar — falta o
psycopg, falta a BANCO_URL, o arquivo não existe ou o banco não respondeu.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

for canal in (sys.stdout, sys.stderr):
    if hasattr(canal, "reconfigure"):
        canal.reconfigure(encoding="utf-8", errors="replace")

try:
    import psycopg
except ImportError:
    print("❌ o pacote psycopg não está instalado")
    print('   o que fazer: `pip install "psycopg[binary]"` e rode de novo')
    raise SystemExit(2)


# --------------------------------------------------------------------------
# de onde vem a URL do banco
# --------------------------------------------------------------------------

def _mascarar(url: str) -> str:
    """Troca a senha por *** — esta saída costuma ser colada na entrega."""
    return re.sub(r"://([^:/@]+):([^@]*)@", r"://\1:***@", url)


def _da_linha_de_um_env(caminho: Path) -> str:
    for linha in caminho.read_text(encoding="utf-8", errors="replace").splitlines():
        linha = linha.strip()
        if linha.startswith("#") or "=" not in linha:
            continue
        nome, valor = linha.split("=", 1)
        if nome.strip() == "BANCO_URL":
            return valor.strip().strip('"').strip("'")
    return ""


def _achar_banco(argumento: str, arquivo_sql: Path) -> tuple[str, str]:
    """Devolve (url, de onde ela veio). Url vazia = não achei em lugar nenhum."""
    if argumento:
        return argumento, "do argumento --banco"

    do_ambiente = os.environ.get("BANCO_URL", "").strip()
    if do_ambiente:
        return do_ambiente, "da variável de ambiente BANCO_URL"

    pastas = [Path.cwd(), *Path.cwd().parents[:3],
              arquivo_sql.parent, *arquivo_sql.parent.parents[:3]]
    vistas: list[Path] = []
    for pasta in pastas:
        for nome in (".env", "infra/.env"):
            candidato = pasta / nome
            if candidato in vistas:
                continue
            vistas.append(candidato)
            if candidato.is_file():
                valor = _da_linha_de_um_env(candidato)
                if valor:
                    return valor, f"do arquivo {candidato}"
    return "", ""


# --------------------------------------------------------------------------
# quebrar o arquivo em comandos
# --------------------------------------------------------------------------

def _so_espaco_ou_comentario(texto: str) -> bool:
    sem_comentario = re.sub(r"--[^\n]*", "", texto)
    sem_comentario = re.sub(r"/\*.*?\*/", "", sem_comentario, flags=re.S)
    return not sem_comentario.strip()


def _comandos(texto: str) -> list[tuple[str, str]]:
    """Devolve [("sql"|"meta", comando), …] respeitando aspas e comentários.

    Cada comando sai com tantas linhas em branco na frente quantas as que o
    precedem no arquivo: assim o `LINE n` que o banco imprime no erro é a
    linha DO ARQUIVO, e não a linha do pedaço.
    """
    achados: list[tuple[str, str]] = []
    atual: list[str] = []
    inicio_do_pedaco = 0
    i, n = 0, len(texto)
    inicio_de_linha = True

    def fechar() -> None:
        pedaco = "".join(atual)
        if not _so_espaco_ou_comentario(pedaco):
            antes = texto.count("\n", 0, inicio_do_pedaco)
            achados.append(("sql", "\n" * antes + pedaco.rstrip()))
        atual.clear()

    while i < n:
        c = texto[i]

        # comando de barra invertida (do psql), só no começo de uma linha
        if inicio_de_linha and c == "\\" and _so_espaco_ou_comentario("".join(atual)):
            fim = texto.find("\n", i)
            fim = n if fim == -1 else fim
            achados.append(("meta", texto[i:fim].strip()))
            atual.clear()
            i = fim + 1
            inicio_do_pedaco = i
            continue

        inicio_de_linha = c == "\n"

        if texto.startswith("--", i):                      # comentário de linha
            fim = texto.find("\n", i)
            fim = n if fim == -1 else fim
            atual.append(texto[i:fim])
            i = fim
            continue
        if texto.startswith("/*", i):                      # comentário de bloco
            fim = texto.find("*/", i + 2)
            fim = n if fim == -1 else fim + 2
            atual.append(texto[i:fim])
            i = fim
            continue
        if c in "'\"":                                     # literal ou nome citado
            j = i + 1
            while j < n:
                if texto[j] == c:
                    if j + 1 < n and texto[j + 1] == c:    # a aspa dobrada escapa
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            atual.append(texto[i:j])
            i = j
            continue
        casa = re.match(r"\$[A-Za-z_0-9]*\$", texto[i:])   # bloco $$…$$
        if casa:
            marca = casa.group(0)
            fim = texto.find(marca, i + len(marca))
            fim = n if fim == -1 else fim + len(marca)
            atual.append(texto[i:fim])
            i = fim
            continue
        if c == ";":
            fechar()
            i += 1
            inicio_do_pedaco = i
            continue

        atual.append(c)
        i += 1

    fechar()
    return achados


# --------------------------------------------------------------------------
# imprimir o que o banco devolve
# --------------------------------------------------------------------------

def _texto(valor: object) -> str:
    return "" if valor is None else str(valor)


def _mostrar(colunas: list[str], linhas: list[tuple]) -> None:
    if not linhas:
        print("  (nenhuma linha)")
        return

    celulas = [[_texto(v) for v in linha] for linha in linhas]
    comprida = any(len(c) > 60 for linha in celulas for c in linha)

    if comprida:
        # uma linha por bloco: é o caso dos trechos, que você precisa LER
        largura = max(len(c) for c in colunas)
        for numero, linha in enumerate(celulas, start=1):
            print(f"  — linha {numero}")
            for coluna, valor in zip(colunas, linha):
                print(f"      {coluna.ljust(largura)} : {valor}")
    else:
        larguras = [max(len(c), *(len(linha[i]) for linha in celulas))
                    for i, c in enumerate(colunas)]
        print("  " + " | ".join(c.ljust(larguras[i]) for i, c in enumerate(colunas)))
        print("  " + "-+-".join("-" * l for l in larguras))
        for linha in celulas:
            print("  " + " | ".join(v.ljust(larguras[i]) for i, v in enumerate(linha)))

    print(f"  ({len(linhas)} linha(s))")


# --------------------------------------------------------------------------
# executar
# --------------------------------------------------------------------------

_COPIA = re.compile(
    r"^\\copy\s+(?P<tabela>[^\s(]+)\s*(?P<colunas>\([^)]*\))?\s+"
    r"FROM\s+'(?P<arquivo>[^']+)'\s*(?P<opcoes>.*)$",
    re.I,
)


def _executar_copia(conexao, comando: str, pasta: Path) -> None:
    casa = _COPIA.match(comando)
    if casa is None:
        raise SystemExit(
            f"❌ não entendi este comando do psql: {comando}\n"
            "   este executor só conhece o \\copy … FROM 'arquivo' …"
        )
    origem = (pasta / casa.group("arquivo")).resolve()
    if not origem.is_file():
        raise SystemExit(
            f"❌ o \\copy pede um arquivo que não está lá: {origem}\n"
            "   o que fazer: rode o .sql da pasta onde ele veio, com os CSVs ao lado"
        )
    destino = casa.group("tabela") + (casa.group("colunas") or "")
    sql = f"COPY {destino} FROM STDIN {casa.group('opcoes')}".strip()
    with conexao.cursor() as cursor:
        with cursor.copy(sql) as copia:
            with open(origem, "rb") as arquivo:
                while bloco := arquivo.read(65536):
                    copia.write(bloco)
        print(f"  ✅ {cursor.rowcount} linha(s) de {origem.name} → {casa.group('tabela')}")


def _resumo(comando: str) -> str:
    """A primeira linha útil do comando, para dizer o que está rodando."""
    for linha in comando.splitlines():
        limpa = linha.strip()
        if limpa and not limpa.startswith("--"):
            return limpa[:70] + ("…" if len(limpa) > 70 else "")
    return comando.strip()[:70]


def main(argumentos: list[str]) -> int:
    if not argumentos or argumentos[0] in ("-h", "--help"):
        print(__doc__)
        return 2

    caminho = Path(argumentos[0])
    url_do_argumento = ""
    if "--banco" in argumentos:
        posicao = argumentos.index("--banco")
        if posicao + 1 >= len(argumentos):
            print("❌ o --banco pede a URL logo depois dele")
            return 2
        url_do_argumento = argumentos[posicao + 1]

    if caminho.is_dir():
        print(f"❌ {caminho} é uma pasta, e eu espero um arquivo .sql")
        print("   o que fazer: passe UM arquivo .sql. A ordem do laboratório é")
        print("     1) o que cria a extensão e a tabela  (01-criar-a-tabela.sql)")
        print("     2) o que carrega os vetores          (carregar.sql)")
        print("     3) o que indexa e busca              (02-indexar-e-buscar.sql)")
        return 2
    if not caminho.is_file():
        print(f"❌ não achei o arquivo {caminho.resolve()}")
        print("   o que fazer: rode da pasta do laboratório 03, com o .sql ao lado")
        return 2

    url, de_onde = _achar_banco(url_do_argumento, caminho.resolve())
    if not url:
        print("⚠️  não foi possível executar — falta a BANCO_URL")
        print("   o que fazer: defina a variável do seu perfil e rode de novo.")
        print('   PowerShell: $env:BANCO_URL = "postgresql://postgres:<senha>@localhost:5432/projeto"')
        print("   Git Bash:   export BANCO_URL=postgresql://postgres:<senha>@localhost:5432/projeto")
        print("   ou passe direto:  python rodar-sql.py <arquivo.sql> --banco <URL>")
        return 2

    comandos = _comandos(caminho.read_text(encoding="utf-8"))
    print(f"arquivo : {caminho.resolve()}")
    print(f"banco   : {_mascarar(url)}   ({de_onde})")
    print(f"comandos: {len(comandos)}")
    print("-" * 62)

    try:
        conexao = psycopg.connect(url, connect_timeout=10, autocommit=True)
    except Exception as erro:  # noqa: BLE001
        print("⚠️  o banco não respondeu — nada foi executado")
        print(f"   {str(erro).splitlines()[0]}")
        maquina = re.search(r"@([^:/?]+)", url)
        if maquina and "." not in maquina.group(1) and maquina.group(1) != "localhost":
            print(f"   repare no endereço: `{maquina.group(1)}` é o nome de um SERVIÇO do")
            print("   Compose, e ele só existe DENTRO do conjunto. Este executor roda na")
            print("   sua máquina, que está fora: aqui o endereço é localhost:5432, e a")
            print("   porta precisa estar publicada (a seção 0 do enunciado mostra como).")
        else:
            print("   o que fazer: suba o banco do seu perfil (container no completo, "
                  "serviço gerenciado no leve) e confira a BANCO_URL")
        return 2

    pasta = caminho.resolve().parent
    try:
        for numero, (tipo, comando) in enumerate(comandos, start=1):
            print(f"[{numero}/{len(comandos)}] {_resumo(comando)}")
            try:
                if tipo == "meta":
                    _executar_copia(conexao, comando, pasta)
                    continue
                with conexao.cursor() as cursor:
                    cursor.execute(comando)
                    if cursor.description:
                        _mostrar([d.name for d in cursor.description], cursor.fetchall())
                    else:
                        print(f"  ✅ {cursor.statusmessage}")
            except psycopg.Error as erro:
                print("  ❌ o banco recusou este comando:")
                for linha in str(erro).strip().splitlines():
                    print(f"     {linha}")
                print("-" * 62)
                print("❌ parei aqui — os comandos anteriores já valeram")
                return 1
    finally:
        conexao.close()

    print("-" * 62)
    print("✅ arquivo executado até o fim")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
