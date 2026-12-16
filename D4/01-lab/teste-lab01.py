# -*- coding: utf-8 -*-
"""O teste do Laboratório 01 — o mesmo nas três camadas de apoio.

Conferência do critério do slide 32 (palavra por palavra):
  1. a imagem constrói sem erro;
  2. o container executa uma função tipada do módulo do aluno e imprime o
     resultado esperado — a convenção é uma linha começando com `resultado:`;
  3. o teste do pacote passa.
Mais o segundo caso do slide 34: o arquivo de variáveis não viajou na imagem.

Códigos de saída: 0 passou; 1 falhou; 2 não foi possível verificar — o
estado não permitiu testar (o Docker não respondeu, falta estrutura no
projeto ou falta preencher o arquivo de variáveis). O ℹ ou ⚠ impresso
acima diz QUAL dos três, e nenhum deles quer dizer que o seu arquivo
está errado.

Uso:  python teste-lab01.py [caminho-do-projeto]      (sem argumento: pasta atual)
Entrega: python teste-lab01.py . > saida-lab01.txt

AVISO DE TEMPO: a primeira construção leva MINUTOS se a imagem base
(python:3.12 / python:3.12-slim) não estiver na máquina; com a base presente,
dezenas de segundos. O teste avisa em cada etapa — não o interrompa.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

for canal in (sys.stdout, sys.stderr):
    if hasattr(canal, "reconfigure"):
        canal.reconfigure(encoding="utf-8", errors="replace")

IMAGEM = "lab01-verificacao"


def _rodar(args: list[str], cwd: Path | None = None) -> tuple[int, str]:
    """Executa um comando e devolve (código, saída). Nunca levanta exceção."""
    try:
        feito = subprocess.run(
            args,
            cwd=None if cwd is None else str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=900,
        )
        return feito.returncode, (feito.stdout + feito.stderr)
    except FileNotFoundError:
        return 127, f"comando não encontrado: {args[0]}"
    except subprocess.TimeoutExpired:
        return 124, "tempo esgotado (15 min) — veja se o Docker está respondendo"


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


def main() -> int:
    projeto = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()

    # O argumento deste teste é a PASTA do projeto. Receber um arquivo quer
    # dizer, quase sempre, que a pessoa quis rodar o teste de OUTRO
    # laboratório — e o nome deles é parecido. Dizer isso aqui economiza a
    # leitura de um diagnóstico que fala de `src/` quando o problema é outro.
    if projeto.is_file():
        print("ℹ  o argumento é um ARQUIVO, e este teste espera a PASTA do projeto:")
        print(f"     {projeto}")
        print()
        print("   Este é o teste do laboratório 01 (a imagem do seu projeto).")
        print("   Se você quis conferir outro laboratório, o teste dele tem outro")
        print("   nome, e o argumento muda:")
        print("     laboratório 01   python teste-lab01.py <pasta do projeto>")
        print("     laboratório 02   python teste-lab02.py infra/<arquivo-de-orquestracao>.yml")
        print("     laboratório 03   python teste-lab03.py")
        print("     laboratório 04   python teste-lab04.py infra/<arquivo-de-orquestracao>.yml")
        print("     laboratório 05   python teste-lab05.py")
        print("     laboratório 06   python teste-lab06.py <pasta do projeto>")
        return 2
    print("Verificação do Laboratório 01 — o meu projeto em container")
    print(f"projeto: {projeto}")
    print(f"aviso de tempo: a construção pode levar minutos na primeira vez "
          f"(dezenas de segundos com a imagem base já presente).")
    print("-" * 62)

    falhas = 0

    # ── pré-requisitos, que diagnosticam em vez de morrer ───────────────────
    codigo, saida = _rodar(["docker", "version", "--format", "{{.Server.Version}}"])
    if codigo != 0:
        print("⚠️  o Docker não respondeu — não foi possível verificar (não é um erro do seu arquivo)")
        _diagnostico(
            "Docker ausente ou parado",
            "instale o motor (ver As três rotas, do pacote de abertura) e confira "
            "com `docker --version`; depois rode este teste de novo",
        )
        return 2

    # Só DIRETÓRIOS contam como pacote: pastas sincronizadas por nuvem
    # (OneDrive, Google Drive) soltam um arquivo desktop.ini dentro de src/.
    pacotes = sorted(p.name for p in (projeto / "src").iterdir() if p.is_dir()) if (projeto / "src").is_dir() else []
    if not pacotes:
        print("⚠️  não foi possível verificar o restante — falta estrutura")
        _diagnostico(
            f"não achei o pacote em {projeto / 'src'}",
            "o projeto precisa do formato do curso: código em src/<pacote>/ "
            "(o módulo de exemplo do pacote de abertura tem essa forma)",
        )
        return 2
    pacote = pacotes[0]

    if not (projeto / "src" / pacote / "exemplo.py").exists():
        print("⚠️  não foi possível verificar o restante — falta estrutura")
        _diagnostico(
            f"não achei src/{pacote}/exemplo.py",
            "crie o programa de demonstração — o enunciado, seção 0, traz o modelo",
        )
        return 2

    if not (projeto / ".dockerignore").exists():
        _diagnostico(
            ".dockerignore não existe",
            "escreva-o ANTES de construir (slide 32, item 3) — o esqueleto o traz "
            "com as linhas de proteção",
        )
        falhas += 1

    # ── 1. a imagem constrói sem erro ────────────────────────────────────────
    print(f"\n[1/4] construindo a imagem (pode levar minutos; não interrompa)…")
    inicio = time.monotonic()
    codigo, saida = _rodar(["docker", "build", "-t", IMAGEM, "."], cwd=projeto)
    duracao = time.monotonic() - inicio
    if codigo != 0:
        _diagnostico(
            f"a construção falhou ({duracao:.0f} s)",
            "leia as linhas de erro abaixo — o Docker fecha o relatório com "
            "um link, que NÃO é o erro; as linhas do Dockerfile com "
            "┌ PREENCHER ┐ ainda estão lá?",
        )
        print(_linhas_de_erro(saida))
        return 1
    print(f"  ✅ a imagem constrói sem erro — {duracao:.0f} s "
          f"(anote: este é um dos dois tempos da folha)")

    # ── 2. o container executa e imprime o resultado ─────────────────────────
    print("\n[2/4] executando o container…")
    codigo, saida = _rodar(["docker", "run", "--rm", IMAGEM,
                            "python", "-m", f"{pacote}.exemplo"])
    if codigo != 0 or "resultado:" not in saida:
        _diagnostico(
            f"o container não imprimiu o resultado (código {codigo})",
            f"`docker run --rm {IMAGEM} python -m {pacote}.exemplo` deve imprimir "
            "uma linha começando com `resultado:` — veja o enunciado, seção 0",
        )
        falhas += 1
    else:
        linha_resultado = next(
            (l.strip() for l in reversed(saida.splitlines())
             if l.strip().startswith("resultado:")),
            _ultima_linha(saida))
        print(f"  ✅ o container executa a função e imprime: {linha_resultado}")

    # ── 3. o segredo não viajou (slide 34) ───────────────────────────────────
    print("\n[3/4] conferindo que o arquivo de variáveis não viajou na imagem…")
    codigo, saida = _rodar(
        ["docker", "run", "--rm", IMAGEM,
         "python", "-c", "import pathlib; print(pathlib.Path('/app/.env').exists())"]
    )
    if saida.strip().endswith("True"):
        _diagnostico(
            "o .env ENTROU na imagem",
            "o .dockerignore precisa da linha `.env` — segredo nunca viaja na imagem",
        )
        falhas += 1
    else:
        print("  ✅ o .env não está dentro da imagem")

    # Antes de rodar: há OUTRO projeto dentro do seu?
    #
    # Descompactar um pacote da disciplina DENTRO da pasta do projeto deixa
    # ali uma árvore com `tests/` próprio, e o pytest coleta tudo o que acha
    # abaixo da raiz — a sua suíte passa a contar testes que não são seus, e
    # eles PASSAM, o que esconde o problema em vez de acusá-lo. O número que
    # você entrega deixa de ser o do seu projeto.
    intrusos = []
    for pasta in sorted(p for p in projeto.iterdir() if p.is_dir()):
        if pasta.name in {"src", "tests", ".git", ".venv", "__pycache__"}:
            continue
        if (pasta / "pyproject.toml").is_file() or (pasta / "tests").is_dir():
            intrusos.append(pasta.name)
    if intrusos:
        print("  ℹ  achei projeto dentro do seu projeto: " + ", ".join(intrusos))
        print("     Essas pastas têm testes próprios, e o pytest os coleta junto")
        print("     com os seus — o total abaixo não será o do seu projeto.")
        print("     O que fazer: descompacte os pacotes da disciplina FORA da")
        print("     pasta do projeto, e traga de lá só os arquivos que o")
        print("     enunciado manda copiar.")

    # ── 4. o teste do pacote passa ───────────────────────────────────────────
    print("\n[4/4] rodando o teste do pacote (na sua máquina)…")
    # PYTHONPATH=src: o teste não exige o pacote instalado nem instala nada —
    # o mesmo caminho que a imagem usa (ENV PYTHONPATH=/app/src).
    ambiente = dict(os.environ)
    ambiente["PYTHONPATH"] = str(projeto / "src")
    try:
        feito = subprocess.run(
            # `--verbosity=0` e não `-q`: o pytest 9 com `-q` NÃO imprime a
            # linha "N passed", e muitos projetos carregam `-q` no próprio
            # pyproject.toml — a saída que o aluno entrega ficaria sem o
            # número de testes. Esta opção vem depois das do projeto e vence.
            [sys.executable, "-m", "pytest", "--verbosity=0"],
            cwd=str(projeto),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
            env=ambiente,
        )
        codigo, saida = feito.returncode, (feito.stdout + feito.stderr)
    except Exception as erro:  # noqa: BLE001
        codigo, saida = 126, str(erro)
    if codigo != 0:
        _diagnostico(
            "o teste do pacote não passa",
            "rode `python -m pytest` na raiz do projeto, COM o ambiente "
            "virtual do projeto ativo, e leia a primeira falha. Erro de "
            "coleta (`ModuleNotFoundError`) em TODOS os testes costuma ser o "
            "Python errado, e não o seu código",
        )
        print(_linhas_de_erro(saida, 10))
        falhas += 1
    else:
        print(f"  ✅ o teste do pacote passa — {_resumo_do_pytest(saida)}")

    print("-" * 62)
    if falhas:
        print(f"❌ {falhas} verificação(ões) falharam — os ❌ acima dizem o que fazer")
        return 1
    print("✅ critério do slide 32 cumprido — cole esta saída na entrega")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
