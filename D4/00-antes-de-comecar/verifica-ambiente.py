"""verifica-ambiente.py — diagnóstico do ambiente da D4, antes da primeira aula.

Roda sem dependência externa (só a biblioteca padrão do Python 3.12).
Não instala nada, não altera arquivo do usuário, não pede chave e não
usa credencial nenhuma. As contas são conferidas por LEITURA de arquivo
de configuração local — nunca por chamada de rede autenticada.

Saída: um relatório ✅/❌ item a item. Cada ❌ traz o que fazer em seguida.
Código de saída: 0 quando o ambiente serve para a primeira aula;
1 quando não serve. Ambiente quebrado é o caso normal de uso deste
programa — nenhuma ausência vira exceção; todas viram diagnóstico.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

VERSAO_ALVO = (3, 12)
TEMPO_LIMITE_S = 180
ARQ_WSLCONFIG = ".wslconfig"
AJUSTES_WSLCONFIG = ("memory=", "swap=0", "autoMemoryReclaim=gradual")

# O arquivo de orquestração mínimo: dois containers sobem ao mesmo tempo,
# imprimem uma linha e param. É exatamente o que o slide 38 da primeira
# sexta pede que a pessoa confirme na véspera.
COMPOSE_DOIS = """\
services:
  um:
    image: busybox
    command: echo container-um-no-ar
  dois:
    image: busybox
    command: echo container-dois-no-ar
"""

COMPOSE_NOMES = {"docker": "docker", "podman": "podman"}


def _subir_dois(motor: str) -> list[str]:
    """Monta o comando que sobe os dois containers, com o arquivo de
    orquestração mínimo numa pasta temporária."""
    pasta = Path(tempfile.mkdtemp(prefix="verifica-ambiente-"))
    arquivo = pasta / "compose.yml"
    arquivo.write_text(COMPOSE_DOIS, encoding="utf-8")
    return ["compose", "-f", str(arquivo), "up",
            "--abort-on-container-exit", "--quiet-pull"]


class Item:
    def __init__(self, nome: str, ok: bool, detalhe: str, remedio: str = "",
                 obrigatorio: bool = True):
        self.nome = nome
        self.ok = ok
        self.detalhe = detalhe
        self.remedio = remedio
        self.obrigatorio = obrigatorio


def _rodar(cmd: list[str]) -> tuple[int, str] | None:
    """Executa um comando e devolve (codigo, saida). None se o executável
    não existe — ausência de motor é diagnóstico, não exceção."""
    executavel = shutil.which(cmd[0])
    if executavel is None:
        return None
    try:
        feito = subprocess.run(
            [executavel, *cmd[1:]],
            capture_output=True, text=True,
            errors="replace", timeout=TEMPO_LIMITE_S,
            shell=False,
        )
    except (OSError, subprocess.TimeoutExpired) as erro:
        return (-1, f"o executável existe mas falhou: {erro}")
    return (feito.returncode, (feito.stdout + feito.stderr).strip())


def conferir_python() -> Item:
    versao = sys.version_info
    bonita = f"{versao.major}.{versao.minor}.{versao.micro}"
    if versao >= VERSAO_ALVO:
        return Item("Versão do Python", True, f"{bonita} — é a do curso")
    return Item(
        "Versão do Python", False,
        f"{bonita} — o curso usa 3.12 ou mais novo",
        "instale de python.org/downloads e, no Windows, marque "
        '"Add python.exe to PATH"; depois rode este programa de novo',
    )


def conferir_motores() -> tuple[Item, str | None]:
    """Procura os dois motores, sem preferir nenhum. Devolve o item e
    o nome do motor achado (ou None)."""
    for nome in ("docker", "podman"):
        resposta = _rodar([nome, "--version"])
        if resposta is None:
            continue
        codigo, saida = resposta
        if codigo == 0:
            return (Item(f"Motor de containers ({nome})", True,
                         saida.splitlines()[0]), nome)
        return (Item(f"Motor de containers ({nome})", False,
                     f"o executável existe mas não responde: {saida[:120]}",
                     f"reinstale o {nome}; se a política da máquina bloqueia "
                     "instalador, veja o documento AS-TRES-ROTAS.md, rota 3"),
                None)
    return (Item(
        "Motor de containers", False,
        "nem docker nem podman respondem neste terminal",
        "instale um dos dois — o roteiro está no COMO-PREPARAR-O-AMBIENTE.md, "
        "seção 2; sem privilégio de administrador, use Podman "
        "(instalador para ambiente restrito)",
    ), None)


def conferir_dois_containers(motor: str | None) -> Item:
    if motor is None:
        return Item("Dois containers ao mesmo tempo", False,
                    "não testado — não há motor de containers",
                    "resolva antes o item do motor", obrigatorio=True)
    resposta = _rodar([motor, *_subir_dois(motor)])
    if resposta is None:
        return Item("Dois containers ao mesmo tempo", False,
                    "o motor não tem o comando de orquestração",
                    "atualize o motor — os laboratórios usam arquivo de "
                    "orquestração, e ele precisa funcionar")
    codigo, saida = resposta
    if codigo == 0:
        return Item("Dois containers ao mesmo tempo", True,
                    "os dois subiram, imprimiram e saíram — o teste da "
                    "véspera passa")
    return Item(
        "Dois containers ao mesmo tempo", False,
        f"o teste falhou: {saida.splitlines()[-1][:160] if saida else 'sem saída'}",
        "na véspera é o momento de descobrir isso — confira memória livre "
        "(item abaixo) e, em Windows, o item do .wslconfig; se persistir, "
        "escreva no canal da turma hoje, e não amanhã às oito",
    )


def COMPOSE_NOMES_STEPS(nome_teste: str) -> list[str]:
    """Monta e roda `docker/podman compose -f <tmp> up --abort-on-container-exit`,
    com o arquivo de orquestração mínimo numa pasta temporária."""
    pasta = Path(tempfile.mkdtemp(prefix="verifica-ambiente-"))
    arquivo = pasta / "compose.yml"
    arquivo.write_text(COMPOSE_DOIS, encoding="utf-8")
    return ["compose", "-f", str(arquivo), "up",
            "--abort-on-container-exit", "--quiet-pull"]


def conferir_memoria() -> Item:
    """Memória física total e livre, com o perfil sugerido. O programa
    SUGERE, não decide — a escolha do perfil é do aluno (docs/08)."""
    try:
        total, livre = _memoria_bytes()
    except OSError as erro:
        return Item("Memória da máquina", False,
                    f"não foi possível medir: {erro}", "",
                    obrigatorio=False)
    gb_total = total / (1024 ** 3)
    gb_livre = livre / (1024 ** 3)
    if gb_total <= 8:
        perfil = "8 GB ou menos → perfil LEVE sugerido (serviços gerenciados)"
    elif gb_total >= 16:
        perfil = "16 GB ou mais → perfil COMPLETO sugerido (stack em container)"
    else:
        perfil = ("entre 8 e 16 GB → os dois perfis são possíveis; o "
                  "documento AS-TRES-ROTAS.md e a Referência de memória "
                  "ajudam a escolher")
    return Item("Memória da máquina", True,
                f"total ≈ {gb_total:.1f} GB, livre ≈ {gb_livre:.1f} GB — {perfil}",
                obrigatorio=False)


def _memoria_bytes() -> tuple[int, int]:
    sistema = platform.system()
    if sistema == "Windows":
        import ctypes

        class _EstadoMemoria(ctypes.Structure):
            # MEMORYSTATUSEX, exatamente na ordem e no tamanho da API:
            # dois DWORD e sete ULONGLONG. Um campo a mais e a chamada
            # falha em silêncio.
            _fields_ = [
                ("tamanho", ctypes.c_ulong),
                ("carga", ctypes.c_ulong),
                ("total_fisica", ctypes.c_ulonglong),
                ("livre_fisica", ctypes.c_ulonglong),
                ("total_pagina", ctypes.c_ulonglong),
                ("livre_pagina", ctypes.c_ulonglong),
                ("total_virtual", ctypes.c_ulonglong),
                ("livre_virtual", ctypes.c_ulonglong),
                ("estendida_virtual", ctypes.c_ulonglong),
            ]

        estado = _EstadoMemoria()
        estado.tamanho = ctypes.sizeof(_EstadoMemoria)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(
                ctypes.byref(estado)):
            raise OSError("GlobalMemoryStatusEx falhou")
        return (estado.total_fisica, estado.livre_fisica)
    if sistema == "Linux" or sistema == "Darwin":
        total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        pagina = os.sysconf("SC_PAGE_SIZE")
        if sistema == "Linux":
            livre = pagina * _paginas_livres_linux()
        else:
            livre = total  # no macOS, o sysconf não devolve livre confiável
        return (total, livre)
    raise OSError(f"sistema {sistema} sem medição implementada")


def _paginas_livres_linux() -> int:
    disponivel = None
    with open("/proc/meminfo", encoding="ascii") as entrada:
        for linha in entrada:
            if linha.startswith("MemAvailable:"):
                disponivel = int(linha.split()[1]) * 1024
                break
    if disponivel is None:
        raise OSError("MemAvailable ausente em /proc/meminfo")
    return disponivel // os.sysconf("SC_PAGE_SIZE")


def conferir_wslconfig() -> Item:
    if platform.system() != "Windows":
        return Item("Limite de memória do Windows (.wslconfig)", True,
                    "não se aplica fora do Windows", "",
                    obrigatorio=False)
    caminho = Path.home() / ARQ_WSLCONFIG
    if not caminho.is_file():
        return Item(
            "Limite de memória do Windows (.wslconfig)", False,
            f"{caminho} não existe — a camada de compatibilidade pode tomar "
            "até metade da memória física e não devolve, nem com "
            "os containers parados",
            "copie o arquivo wslconfig-exemplo deste pacote: "
            "copy wslconfig-exemplo %USERPROFILE%\\.wslconfig — "
            "escolha a linha memory= do tamanho da sua máquina e rode "
            "wsl --shutdown; a cópia é sua, o programa não escreve no "
            "seu perfil",
        )
    texto = caminho.read_text(encoding="utf-8", errors="replace")
    faltando = [a for a in AJUSTES_WSLCONFIG if a not in texto]
    if faltando:
        return Item(
            "Limite de memória do Windows (.wslconfig)", False,
            f"o arquivo existe mas falta(m) o(s) ajuste(s): "
            f"{', '.join(faltando)}",
            "reconferir o wslconfig-exemplo do pacote: cada um dos três "
            "ajustes tem um comentário dizendo o que acontece sem ele; "
            "depois wsl --shutdown para valer",
        )
    return Item("Limite de memória do Windows (.wslconfig)", True,
                "existe no seu perfil e tem os três ajustes; lembre do "
                "wsl --shutdown se acabou de editar")


def conferir_contas_locais() -> Item:
    """Contas conferidas por leitura de arquivo local — nenhuma rede,
    nenhuma credencial enviada. O que não deixa arquivo local não é
    conferível daqui, e o item diz isso em vez de fingir."""
    achados: list[str] = []
    gitconfig = Path.home() / ".gitconfig"
    if gitconfig.is_file():
        achados.append("conta de repositório configurada (.gitconfig)")
    hosts_gh = Path.home() / ".config" / "gh" / "hosts.yml"
    if hosts_gh.is_file():
        achados.append("autenticação de repositório no terminal (gh)")
    token_hf = Path.home() / ".cache" / "huggingface" / "token"
    if token_hf.is_file():
        achados.append("conta de modelos configurada (token local)")
    ollama = Path.home() / ".ollama"
    if ollama.is_dir():
        achados.append("motor de modelo local já usado antes (.ollama)")
    if achados:
        return Item("Contas (leitura de arquivo local)", True,
                    "; ".join(achados), "", obrigatorio=False)
    return Item(
        "Contas (leitura de arquivo local)", False,
        "nenhuma configuração local de conta encontrada — não dá para "
        "dizer daqui o que existe em serviço nenhum, e este programa não "
        "pergunta à rede",
        "se falta alguma conta, leia PRIMEIRO o COMO-CRIAR-AS-CONTAS.md "
        "(as duas orientações evitam bloqueio de cadastro) e escolha no "
        "O mapa do gratuito; este item é informativo e não impede a aula",
        obrigatorio=False,
    )


def main() -> int:
    itens: list[Item] = []
    itens.append(conferir_python())
    item_motor, motor = conferir_motores()
    itens.append(item_motor)
    itens.append(conferir_dois_containers(motor))
    itens.append(conferir_memoria())
    itens.append(conferir_wslconfig())
    itens.append(conferir_contas_locais())

    print("verifica-ambiente — o que a véspera da primeira aula precisa")
    print()
    serve = True
    for item in itens:
        marca = "✅" if item.ok else "❌"
        sufixo = "" if item.obrigatorio else "  (informativo)"
        print(f"{marca} {item.nome}{sufixo}")
        print(f"   {item.detalhe}")
        if not item.ok and item.remedio:
            print(f"   → o que fazer: {item.remedio}")
        if not item.ok and item.obrigatorio:
            serve = False
        print()

    if serve:
        print("✅ Ambiente serve para a primeira aula. Bom trabalho.")
        return 0
    print("❌ Ambiente NÃO serve ainda — cada ❌ acima diz o que fazer. "
          "Não deixe para a hora da aula: escreva no canal da turma na "
          "véspera, com tempo de trocar de perfil sem pressa.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
