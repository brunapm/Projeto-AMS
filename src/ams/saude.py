"""Saúde do stack do AMS: a preparação da subida e uma sonda por dependência.

A rota `/saude` da API e o `scripts/verifica_stack.py` usam as MESMAS funções
daqui. Com uma implementação só, a rota e o verificador não têm como discordar
sobre o que conta como dependência fora do ar.

Adaptado de `api/principal.py` do stack de referência (D4, Atividade
Orientada 1). As bibliotecas de banco, objetos e HTTP são importadas dentro das
funções: assim a API continua importável nos testes da D1, sem stack nenhum de pé.
"""

from __future__ import annotations

import os
import sys


def ambiente(nome: str, padrao: str = "") -> str:
    """Lê uma variável de ambiente. Fica aqui, e não vem de `ams.objetos`,
    porque aquele módulo importa o boto3 logo na primeira linha."""
    return os.environ.get(nome, padrao)


# ── as rotas declaradas no ambiente ──────────────────────────────────────────


def rota_automacao() -> str:
    """A URL da automação; vazia conta como o serviço `automacao` do Compose."""
    return ambiente("AUTOMACAO_URL") or "http://automacao:5678"


def automacao_configurada() -> bool:
    """Falso quando AUTOMACAO_URL ficou vazia de propósito (perfil leve)."""
    return bool(ambiente("AUTOMACAO_URL").strip())


def rota_rastros() -> str:
    """A rota de observabilidade declarada em RASTROS_DESTINO.

    Devolve "hospedada", "local" ou "nenhuma". Só "nenhuma" é falha.
    """
    destino = ambiente("RASTROS_DESTINO")
    if destino == "hospedado":
        return "hospedada"
    return "local" if destino == "local" else "nenhuma"


# ── sondas: cada uma levanta exceção se a dependência estiver fora ───────────


def sonda_banco() -> None:
    import psycopg

    with psycopg.connect(os.environ["BANCO_URL"], connect_timeout=3) as conexao:
        conexao.execute("SELECT 1")


def sonda_objetos() -> None:
    import boto3
    from botocore.config import Config

    from ams import objetos

    # Cliente próprio, com prazo curto e sem novas tentativas: com o serviço
    # fora, o cliente padrão tenta de novo por mais de 10 s, e a rota de saúde
    # estoura o tempo justamente quando precisava dizer o que caiu.
    cliente = boto3.client(
        "s3",
        endpoint_url=os.environ["OBJETOS_URL"],
        aws_access_key_id=os.environ["OBJETOS_ACCESS_KEY"],
        aws_secret_access_key=os.environ["OBJETOS_SECRET_KEY"],
        config=Config(connect_timeout=3, read_timeout=3, retries={"max_attempts": 1}),
    )
    cliente.head_bucket(Bucket=objetos.bucket())


def sonda_automacao() -> None:
    if not automacao_configurada():
        # Vazia no perfil leve: o fluxo é feito em Python. É uma escolha
        # documentada, não um serviço caído.
        return
    import httpx

    httpx.get(f"{rota_automacao()}/healthz", timeout=3.0).raise_for_status()


def sonda_rastros() -> None:
    rota = rota_rastros()
    if rota == "hospedada":
        # Basta a configuração existir: consultar a nuvem a cada chamada da
        # rota de saúde gastaria cota à toa.
        return
    if rota == "nenhuma":
        raise RuntimeError("RASTROS_DESTINO vazia: use 'local' ou 'hospedado'")
    import httpx

    httpx.get(ambiente("RASTROS_URL"), timeout=3.0).raise_for_status()


DEPENDENCIAS = {
    "banco": sonda_banco,
    "objetos": sonda_objetos,
    "automacao": sonda_automacao,
    "rastros": sonda_rastros,
}


# ── preparação idempotente na subida ─────────────────────────────────────────


def preparar_banco() -> None:
    """Cria a extensão de vetores e a tabela `documentos`, se ainda não existem.

    É a tabela do D4-E2 slide 36. O índice vetorial NÃO é criado aqui: criá-lo
    depois da carga é o trabalho do laboratório 03.
    """
    import psycopg

    with psycopg.connect(os.environ["BANCO_URL"], autocommit=True) as conexao:
        conexao.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conexao.execute(
            """
            CREATE TABLE IF NOT EXISTS documentos (
                id        bigserial PRIMARY KEY,
                caminho   text NOT NULL,
                trecho    text NOT NULL,
                criado_em timestamptz DEFAULT now(),
                vetor     vector(384)
            )
            """
        )


def preparar_objetos() -> None:
    """Cria o bucket e os cinco prefixos (D4-E2 slide 27)."""
    from ams import objetos

    objetos.garantir_estrutura()


PREPARACOES = (("banco", preparar_banco), ("objetos", preparar_objetos))

# O que a preparação não conseguiu fazer nesta subida: o nome da dependência e
# o tipo do erro. Só `preparar` escreve aqui; a rota de saúde lê.
PREPARACAO_FALHOU: dict[str, str] = {}


def preparar() -> None:
    """Roda as preparações e NUNCA derruba a subida da API.

    Se uma preparação falhar, a falha aparece como `falhou` na rota de saúde.
    Derrubar a subida apagaria justamente a rota que diz qual dependência faltou.
    """
    PREPARACAO_FALHOU.clear()
    for nome, funcao in PREPARACOES:
        try:
            funcao()
        except Exception as erro:  # noqa: BLE001 — acusar é trabalho da rota
            PREPARACAO_FALHOU[nome] = type(erro).__name__
            # O tipo e a mensagem, nunca a configuração: a URL do banco tem a senha.
            print(f"preparação de {nome} não rodou — {type(erro).__name__}: {erro}",
                  file=sys.stderr)


# ── o estado que a rota de saúde devolve ─────────────────────────────────────


def estado() -> dict:
    """Consulta cada dependência e diz qual falhou. Nunca levanta exceção."""
    detalhe: dict[str, str] = {"api": "ok"}
    for nome, sonda in DEPENDENCIAS.items():
        try:
            sonda()
            detalhe[nome] = "ok"
        except Exception:  # noqa: BLE001 — traduzir em estado é o trabalho daqui
            detalhe[nome] = "falhou"
    if not automacao_configurada():
        detalhe["automacao"] = "não configurada — fluxo em Python"
    if rota_rastros() == "hospedada":
        detalhe["rastros"] = "rota hospedada, não conferida aqui"
    # Uma dependência de pé, mas sem a tabela ou sem os prefixos, não serve à
    # aplicação: a sonda só pergunta "você responde?".
    for nome, tipo in PREPARACAO_FALHOU.items():
        if detalhe.get(nome) == "ok":
            detalhe[nome] = f"falhou na preparação da subida ({tipo})"
    pronto = not any(v.startswith("falhou") for v in detalhe.values())
    return {"pronto": pronto, "detalhe": detalhe}
