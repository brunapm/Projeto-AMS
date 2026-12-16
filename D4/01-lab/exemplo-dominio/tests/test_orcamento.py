"""Testes do orçamento — as regras da casa, verificadas."""

from __future__ import annotations

import pytest

from oficina.orcamento import custo_mao_de_obra, desconto, fechar_orcamento


def test_servico_fora_da_tabela_levanta_com_o_nome() -> None:
    with pytest.raises(ValueError, match="pintura"):
        custo_mao_de_obra("pintura")


def test_desconto_usa_a_faixa_maior_que_se_aplica() -> None:
    assert desconto(49999) == 0          # abaixo da primeira faixa
    assert desconto(50000) == 5000       # 10 % a partir de R$ 500
    assert desconto(120000) == 18000     # 15 % a partir de R$ 1.000


def test_orcamento_completo_soma_as_quatro_linhas() -> None:
    # 45.000 + 8.000 = 53.000 ≥ R$ 500 → 10 %
    orcamento = fechar_orcamento(pecas_centavos=45000, servico="troca_oleo")
    assert orcamento["mao_de_obra"] == 8000
    assert orcamento["desconto"] == 5300
    assert orcamento["total"] == 47700
    assert orcamento["total"] == (
        orcamento["pecas"]
        + orcamento["mao_de_obra"]
        - orcamento["desconto"]
    )


def test_orcamento_pequeno_nao_tem_desconto() -> None:
    orcamento = fechar_orcamento(pecas_centavos=2450, servico="freios")
    assert orcamento["desconto"] == 0
    assert orcamento["total"] == 2450 + 15000
