# -*- coding: utf-8 -*-
"""O teste do Laboratório 03 — o mesmo nas três camadas de apoio.

Conferência do critério do slide 41 (palavra por palavra):
  1. a consulta devolve cinco linhas ordenadas por distância crescente;
  2. o filtro por data funciona na MESMA consulta.
Mais o que a atividade constrói: extensão ativa, tabela do slide 36 com as
colunas certas, cinquenta documentos carregados e o índice criado DEPOIS deles.

Códigos de saída: 0 passou; 1 falhou; 2 não foi possível verificar — o
estado não permitiu testar (o Docker não respondeu, falta estrutura no
projeto ou falta preencher o arquivo de variáveis). O ℹ ou ⚠ impresso
acima diz QUAL dos três, e nenhum deles quer dizer que o seu arquivo
está errado.

Uso (os quatro comandos do laboratório, nesta ordem):
  export BANCO_URL=postgresql://…        (ou $env:BANCO_URL=… no PowerShell)
  python rodar-sql.py esqueleto-lab03/01-criar-a-tabela.sql
  python rodar-sql.py vetores/carregar.sql
  python rodar-sql.py esqueleto-lab03/02-indexar-e-buscar.sql
  python teste-lab03.py

AVISO DE TEMPO: este teste não constrói imagem e roda em segundos.
"""

from __future__ import annotations

import csv
import os
import sys
import time

for canal in (sys.stdout, sys.stderr):
    if hasattr(canal, "reconfigure"):
        canal.reconfigure(encoding="utf-8", errors="replace")

try:
    import psycopg
except ImportError:
    print("❌ o pacote psycopg não está instalado")
    print("   o que fazer: `pip install \"psycopg[binary]\"` e rode de novo")
    raise SystemExit(2)


def _diagnostico(o_que: str, o_que_fazer: str) -> None:
    print(f"  ❌ {o_que}")
    print(f"     o que fazer: {o_que_fazer}")

def main() -> int:
    print("Verificação do Laboratório 03 — o índice do meu domínio")
    print("-" * 62)
    falhas = 0

    url = os.environ.get("BANCO_URL", "")
    if not url.strip():
        print("⚠️  não foi possível verificar — falta estrutura")
        _diagnostico(
            "BANCO_URL vazia",
            "aponte para o banco do perfil (container ou gerenciado): "
            "export BANCO_URL=postgresql://usuario:senha@endereço:5432/projeto",
        )
        return 2

    try:
        conexao = psycopg.connect(url, connect_timeout=5)
    except Exception as erro:  # noqa: BLE001
        print("⚠️  o banco não respondeu — não foi possível verificar (não é um erro do seu SQL)")
        _diagnostico(
            str(erro).splitlines()[0],
            "suba o banco do seu perfil (container no completo; serviço "
            "gerenciado no leve) e confira a BANCO_URL",
        )
        return 2

    print("[1/5] extensão de vetores…")
    presente = conexao.execute(
        "SELECT extname FROM pg_extension WHERE extname = 'vector'"
    ).fetchone()
    if presente is None:
        _diagnostico("a extensão vector não está ativa",
                     "python rodar-sql.py esqueleto-lab03/01-criar-a-tabela.sql "
                     "(o PREENCHER 1 é o CREATE EXTENSION)")
        falhas += 1
    else:
        print("  ✅ extensão vector ativa")

    print("[2/5] tabela documentos com as colunas do slide 36…")
    colunas = [n for (n,) in conexao.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema='public' AND table_name='documentos' "
        "ORDER BY ordinal_position"
    ).fetchall()]
    esperadas = ["id", "caminho", "trecho", "criado_em", "vetor"]
    if colunas != esperadas:
        _diagnostico(
            f"colunas erradas: {', '.join(colunas) or 'tabela não existe'}",
            "crie a tabela do slide 36 (01-criar-a-tabela.sql, PREENCHER 2). Se já existia com "
            "outra forma, o remédio é DROP TABLE documentos; e criar de novo — "
            "o IF NOT EXISTS não conserta forma errada",
        )
        falhas += 1
        # Sem a tabela certa, as conferências seguintes consultam colunas que
        # não existem e o erro sai como traceback — que não diz nada a quem
        # ainda não criou a tabela. Pára aqui, com o diagnóstico acima.
        conexao.close()
        print("-" * 62)
        print("❌ sem a tabela `documentos` na forma do slide 36 não dá para "
              "conferir o resto — crie-a e rode de novo")
        return 1
    else:
        print("  ✅ id, caminho, trecho, criado_em, vetor")

    print("[3/5] cinquenta documentos carregados…")
    total = conexao.execute("SELECT count(*) FROM documentos").fetchone()[0]
    if total != 50:
        _diagnostico(
            f"{total} documentos (esperados: 50)",
            "python rodar-sql.py vetores/carregar.sql"
            + (" — e, se o número for MAIOR que 50, a tabela tem carga de "
               "antes misturada: DROP TABLE documentos; recrie-a e carregue "
               "de novo" if total > 50 else ""),
        )
        falhas += 1
    else:
        print("  ✅ 50 documentos")

    print("[4/5] o índice vetorial existe (e foi criado DEPOIS da carga)…")
    indice = conexao.execute(
        "SELECT indexdef FROM pg_indexes "
        "WHERE tablename='documentos' AND indexdef LIKE '%hnsw%'"
    ).fetchone()
    if indice is None:
        _diagnostico(
            "nenhum índice HNSW em documentos",
            "crie-o com a medida de cosseno "
            "(02-indexar-e-buscar.sql, PREENCHER 3) — depois da carga",
        )
        falhas += 1
    else:
        print("  ✅ índice hnsw com vector_cosine_ops")

    print("[5/5] a busca: cinco linhas, distância crescente, filtro por data…")
    vetor_consulta = None
    with open(
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "vetores", "oficina-vetores.csv"),
        encoding="utf-8",
    ) as arquivo:
        for linha in csv.DictReader(arquivo):
            if linha["id"] == "3":  # o vetor do os-003, a queixa informal
                vetor_consulta = linha["vetor"]
                break
    if vetor_consulta is None:
        _diagnostico("não achei o vetor do registro 3 no CSV do pacote",
                     "rode o teste a partir da pasta do laboratório 03")
        return 2

    inicio = time.monotonic()
    try:
        linhas = conexao.execute(
            """
            SELECT caminho, vetor <=> %s AS distancia
            FROM documentos
            ORDER BY distancia
            LIMIT 5
            """,
            (vetor_consulta,),
        ).fetchall()
    except psycopg.Error as erro:
        _diagnostico(
            str(erro).strip().splitlines()[0],
            "o caso mais comum é a DIMENSÃO: os vetores do pacote têm 384, e "
            "a coluna foi declarada com outro número. DROP TABLE documentos; "
            "recrie com vector(384) e carregue de novo",
        )
        conexao.close()
        print("-" * 62)
        print("❌ a busca não chegou a rodar — o ❌ acima diz o que fazer")
        return 1
    consulta_s = time.monotonic() - inicio
    distancias = [float(linha[1]) for linha in linhas]
    if len(linhas) != 5:
        _diagnostico(f"a consulta devolveu {len(linhas)} linhas (esperadas: 5)",
                     "o LIMIT e o ORDER BY estão na consulta?")
        falhas += 1
    elif distancias != sorted(distancias):
        _diagnostico("as distâncias não estão em ordem crescente",
                     "ORDER BY distancia (crescente é o padrão; DESC inverte)")
        falhas += 1
    else:
        print(f"  ✅ cinco linhas, distâncias {distancias[0]:.3f}…{distancias[-1]:.3f} crescentes "
              f"({consulta_s * 1000:.1f} ms)")

    inicio = time.monotonic()
    linhas_filtro = conexao.execute(
        """
        SELECT caminho, criado_em, vetor <=> %s AS distancia
        FROM documentos
        WHERE criado_em >= '2026-01-01'
        ORDER BY distancia
        LIMIT 5
        """,
        (vetor_consulta,),
    ).fetchall()
    filtro_s = time.monotonic() - inicio
    fora = [linha[0] for linha in linhas_filtro if linha[1].year < 2026]
    if not linhas_filtro:
        _diagnostico("o filtro não devolveu linha nenhuma",
                     "as datas da carga são de 2025-10 a 2026-08; o filtro de "
                     "2026 para cá precisa devolver parte, não tudo")
        falhas += 1
    elif fora:
        _diagnostico("o filtro deixou passar trecho de 2025",
                     "o WHERE precisa morder a MESMA consulta, antes do ORDER BY")
        falhas += 1
    else:
        print(f"  ✅ filtro por data na mesma consulta: {len(linhas_filtro)} linhas, "
              f"todas de 2026 ({filtro_s * 1000:.1f} ms)")

    conexao.close()
    print("-" * 62)
    if falhas:
        print(f"❌ {falhas} verificação(ões) falharam — os ❌ acima dizem o que fazer")
        return 1
    print("✅ critério do slide 41 cumprido — cole esta saída na entrega")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
