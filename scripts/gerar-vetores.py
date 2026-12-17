# -*- coding: utf-8 -*-
"""`gerar-vetores.py` — a receita que gera vetores dos SEUS textos.

Gera um vetor de 384 dimensões para cada trecho de um arquivo CSV e grava o
CSV de vetores que o laboratório 03 carrega. Duas rotas, e o critério entre
elas é o mesmo que a disciplina inteira ensina:

  --rota api    (a PADRÃO) usa a chave que você já criou (GEMINI_API_KEY no
                ambiente), não baixa nada, roda em qualquer máquina. Modelo:
                `gemini-embedding-001`, com a dimensão de saída declarada em
                384 na própria chamada.
  --rota local  modelo de vetores em pacote Python (sentence-transformers,
                modelo all-MiniLM-L6-v2), sem chave e sem cota, ao preço de
                mais de um gigabyte de descarga. NÃO é a rota padrão.

Uso:
    python gerar-vetores.py --rota api   --trechos meus-trechos.csv --saida meus-vetores.csv
    python gerar-vetores.py --rota local --trechos meus-trechos.csv --saida meus-vetores.csv

O CSV de entrada precisa das colunas `id` e `trecho` (as do pacote são
`id, caminho, trecho, criado_em`; as demais são ignoradas aqui).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import urllib.request

# Guarda de saída (docs/04 §5.1), depois do último import: este programa imprime
# ✅ e ❌, e o console do Windows usa cp1252 quando a saída é redirecionada para
# arquivo — sem o guarda ele morre no primeiro símbolo, e justamente na entrega,
# que é quando a saída é redirecionada.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DIMENSAO = 384


def _falha(problema: str, o_que_fazer: str) -> "NoReturn":  # noqa: F821
    """Encerra dizendo o que houve e o que fazer, e NUNCA com traço de pilha.

    Traço de pilha é diagnóstico para quem escreveu o programa; para quem está
    no laboratório ele é ruído que esconde a única linha que importa. Toda
    saída por erro deste arquivo passa por aqui.
    """
    print(f"❌ {problema}")
    print(f"   o que fazer: {o_que_fazer}")
    raise SystemExit(1)


def normalizar(vetor: list[float]) -> list[float]:
    """Devolve o vetor com norma 1,0.

    POR QUÊ: quando se pede à rota por API uma dimensão reduzida, o vetor NÃO
    volta normalizado — na conferência deste material mediu-se norma 0,44 em
    vez de 1. A distância de cosseno tolera a diferença (ela só compara
    ângulos), mas a distância EUCLIDIANA não: o aluno que trocar a medida de
    distância na terceira pergunta do slide 42 encontraria uma ordem sem
    sentido e culparia os vetores. Normalizar aqui elimina a armadilha.
    """
    norma = math.sqrt(sum(x * x for x in vetor))
    if norma == 0:
        _falha(
            "um vetor voltou todo zero — o serviço respondeu mal",
            "rode de novo; se repetir, troque de rota (--rota local) e avise o professor",
        )
    return [x / norma for x in vetor]


def ler_trechos(caminho: str) -> list[tuple[str, str]]:
    """Lê o CSV de trechos e devolve [(id, texto), ...]."""
    try:
        with open(caminho, encoding="utf-8", newline="") as arquivo:
            linhas = list(csv.DictReader(arquivo))
    except FileNotFoundError:
        _falha(
            f"não encontrei o arquivo de trechos {caminho!r}",
            "confira o caminho; o arquivo do pacote se chama oficina-trechos.csv "
            "e mora na pasta vetores/",
        )
    except UnicodeDecodeError:
        _falha(
            f"o arquivo {caminho!r} não está em UTF-8",
            "grave-o de novo como UTF-8 (no Excel: Salvar como > CSV UTF-8)",
        )
    if not linhas:
        _falha(
            f"o arquivo {caminho!r} não tem nenhuma linha além do cabeçalho",
            "confira se você gravou os SEUS trechos nele, uma linha por trecho",
        )
    faltando = [c for c in ("id", "trecho") if c not in linhas[0]]
    if faltando:
        _falha(
            f"o CSV de trechos não tem a coluna {faltando[0]!r}",
            "compare o cabeçalho com o do oficina-trechos.csv do pacote: "
            "id, caminho, trecho, criado_em",
        )
    return [(linha["id"], linha["trecho"]) for linha in linhas]


def gravar_vetores(caminho: str, vetores: dict[str, list[float]]) -> None:
    with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["id", "vetor"])
        for identificador, vetor in vetores.items():
            escritor.writerow([identificador, "[" + ",".join(f"{x:.6f}" for x in vetor) + "]"])


def rota_api(textos: list[str]) -> list[list[float]]:
    """Chama a API de embeddings com a chave do ambiente — a chave NUNCA é
    impressa, e o vetor volta com 384 dimensões declaradas na chamada."""
    chave = os.environ.get("GEMINI_API_KEY", "")
    if not chave:
        print("❌ GEMINI_API_KEY vazia — a rota por API precisa da chave que você já criou")
        print("   o que fazer: exporte GEMINI_API_KEY no terminal, ou use --rota local")
        raise SystemExit(1)
    print(f"gerando {len(textos)} vetores de {DIMENSAO} dimensões via API…")
    vetores = []
    for indice, texto in enumerate(textos, start=1):
        pedido = json.dumps(
            {
                "model": "models/gemini-embedding-001",
                "content": {"parts": [{"text": texto}]},
                "outputDimensionality": DIMENSAO,
            }
        ).encode("utf-8")
        requisicao = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-embedding-001:embedContent",
            data=pedido,
            headers={"Content-Type": "application/json", "x-goog-api-key": chave},
        )
        with urllib.request.urlopen(requisicao, timeout=60) as resposta:
            corpo = json.load(resposta)
        vetor = corpo["embedding"]["values"]
        if len(vetor) != DIMENSAO:
            _falha(
                f"a API devolveu {len(vetor)} dimensões, e não {DIMENSAO}",
                "o modelo mudou de comportamento: confira a documentação dele "
                "antes de seguir, porque a tabela do banco espera "
                f"vector({DIMENSAO})",
            )
        vetores.append(normalizar(vetor))
        if indice % 10 == 0:
            print(f"  {indice}/{len(textos)}…")
    return vetores


def rota_local(textos: list[str]) -> list[list[float]]:
    """Modelo de vetores em pacote Python — sem chave, sem cota, com descarga
    de mais de um gigabyte na primeira vez."""
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        print("❌ sentence-transformers não instalado — a rota local o exige")
        print("   o que fazer: `pip install sentence-transformers` "
              "(a descarga passa de um gigabyte; a rota por API evita isso)")
        raise SystemExit(1)
    print(f"carregando o modelo local (a primeira descarga passa de 1 GB)…")
    modelo = SentenceTransformer("all-MiniLM-L6-v2")
    bruto = modelo.encode(textos)
    return [normalizar([float(x) for x in vetor]) for vetor in bruto]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rota", choices=("api", "local"), default="api")
    parser.add_argument("--trechos", required=True, help="CSV com as colunas id e trecho")
    parser.add_argument("--saida", required=True, help="CSV de saída com id e vetor")
    argumentos = parser.parse_args()

    pares = ler_trechos(argumentos.trechos)
    print(f"{len(pares)} trechos lidos de {argumentos.trechos}")
    textos = [texto for _, texto in pares]
    identificadores = [identificador for identificador, _ in pares]

    vetores = rota_api(textos) if argumentos.rota == "api" else rota_local(textos)

    gravar_vetores(argumentos.saida, dict(zip(identificadores, vetores)))
    norma = math.sqrt(sum(x * x for x in vetores[0]))
    print(f"✅ {argumentos.saida} gravado — {len(vetores)} vetores de "
          f"{len(vetores[0])} dimensões, norma 1,0 (conferido: {norma:.4f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
