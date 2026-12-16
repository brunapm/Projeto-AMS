"""Testes do catálogo de peças — comportamento, não só existência."""

from __future__ import annotations

import pytest

from oficina.pecas import buscar_peca, listar_por_faixa, valor_itens


def test_busca_normaliza_maiusculas_e_espacos() -> None:
    """O balcão digita 'ol-210' ou ' ol-210 ' e recebe a mesma peça."""
    assert buscar_peca(" ol-210 ") == ("OL-210", 4900)


def test_peca_inexistente_devolve_none() -> None:
    assert buscar_peca("XX-999") is None


def test_valor_itens_soma_em_centavos() -> None:
    # 4900 + 3200 = 8100 centavos, sem centavo perdido para ponto flutuante
    assert valor_itens(["OL-210", "FL-114"]) == 8100


def test_codigo_desconhecido_na_lista_levanta_com_o_codigo() -> None:
    with pytest.raises(ValueError, match="XX-999"):
        valor_itens(["OL-210", "XX-999"])


def test_faixa_ordena_do_mais_barato() -> None:
    codigos = listar_por_faixa(minimo_centavos=2000, maximo_centavos=10000)
    precos = [buscar_peca(c)[1] for c in codigos]
    assert precos == sorted(precos)
    assert all(2000 <= p <= 10000 for p in precos)
