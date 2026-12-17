# -*- coding: utf-8 -*-
"""Testes do `rastros` — sem rede e sem serviço de pé, como todos os demais.

O exportador é substituído por um que guarda em memória: o que se confere é
que o trecho registra o que o slide 8 pede, e que a configuração errada dá
erro nomeado. Nada aqui fala com destino nenhum.
"""

from __future__ import annotations

import pytest

from exemplo import rastros


@pytest.fixture()
def em_memoria():
    """iniciar() com exportador de memória; devolve o exportador para leitura."""
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )

    exportador = InMemorySpanExporter()
    rastros.iniciar(destino="qualquer", exportador=exportador)
    yield exportador


def test_trecho_registra_entrada_saida_e_tokens(em_memoria):
    with rastros.trecho("chamada-modelo", prompt_versao="v3") as t:
        t.registrar(entrada="quantas visitas hoje?", saida="3 visitas",
                    tokens_entrada=8, tokens_saida=4)
    rastros.fechar()
    (span,) = em_memoria.get_finished_spans()
    assert span.name == "chamada-modelo"
    assert span.attributes["prompt_versao"] == "v3"
    assert span.attributes["entrada"] == "quantas visitas hoje?"
    assert span.attributes["saida"] == "3 visitas"
    assert span.attributes["tokens_entrada"] == 8
    assert span.attributes["tokens_saida"] == 4


def test_dois_trechos_ficam_dois_registros(em_memoria):
    with rastros.trecho("primeiro"):
        pass
    with rastros.trecho("segundo"):
        pass
    rastros.fechar()  # o processador exporta em lote; o fechar força o despacho
    nomes = [s.name for s in em_memoria.get_finished_spans()]
    assert nomes == ["primeiro", "segundo"]


def test_registrar_depois_de_fechado_erro_nomeado(em_memoria):
    with rastros.trecho("um") as t:
        pass
    with pytest.raises(RuntimeError, match="trecho fechado"):
        t.registrar(entrada="tarde")


def test_destino_desconhecido_erro_nomeado():
    with pytest.raises(RuntimeError, match="desconhecido"):
        rastros._endereco("nuvem-da-vez")


def test_destino_hospedado_sem_chaves_erro_nomeado(monkeypatch):
    for nome in ("LANGFUSE_HOST", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"):
        monkeypatch.setenv(nome, "")
    with pytest.raises(RuntimeError, match="LANGFUSE_HOST"):
        rastros._endereco("hospedado")


def test_destino_local_sem_url_erro_nomeado(monkeypatch):
    monkeypatch.setenv("RASTROS_URL", "")
    with pytest.raises(RuntimeError, match="RASTROS_URL"):
        rastros._endereco("local")


def test_destino_hospedado_monta_rota_e_autenticacao(monkeypatch):
    monkeypatch.setenv("LANGFUSE_HOST", "https://exemplo.teste/")
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk")
    endereco, cabecalhos = rastros._endereco("hospedado")
    assert endereco == "https://exemplo.teste/api/public/otel/v1/traces"
    assert cabecalhos["Authorization"].startswith("Basic ")


def test_destino_local_monta_rota(monkeypatch):
    monkeypatch.setenv("RASTROS_URL", "http://rastros:6006")
    endereco, cabecalhos = rastros._endereco("local")
    assert endereco == "http://rastros:6006/v1/traces"
    assert cabecalhos == {}


def test_iniciar_de_novo_nao_reinicia_o_rastro_do_outro(em_memoria):
    """Chamar iniciar() duas vezes (dois testes no mesmo processo) não pode
    quebrar o trecho do segundo: cada provedor tem o seu tracer."""
    with rastros.trecho("depois-do-reinicio"):
        pass
    rastros.fechar()
    assert em_memoria.get_finished_spans()[-1].name == "depois-do-reinicio"
