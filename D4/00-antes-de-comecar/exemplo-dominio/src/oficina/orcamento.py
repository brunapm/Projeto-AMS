"""Orçamento da oficina: mão de obra, desconto e total.

Regra da casa: a mão de obra é cobrada por hora de serviço com preço
fixo por tipo de serviço, e orçamento a partir de um valor ganha
desconto progressivo. Tudo em centavos, pela mesma razão da pecas.py.
"""

from __future__ import annotations

MAO_DE_OBRA: dict[str, int] = {
    "troca_oleo": 8000,
    "freios": 15000,
    "revisao": 28000,
}
HORAS: dict[str, float] = {
    "troca_oleo": 1.0,
    "freios": 2.0,
    "revisao": 4.0,
}
# desconto progressivo: orçamento a partir de… ganha…
FAIXAS_DE_DESCONTO: tuple[tuple[int, int], ...] = (
    (50000, 10),   # a partir de R$ 500 → 10 %
    (100000, 15),  # a partir de R$ 1.000 → 15 %
)


def custo_mao_de_obra(servico: str) -> int:
    """Devolve o custo de mão de obra de um serviço, em centavos.

    Serviço fora da tabela levanta ValueError — o balcão prefere saber
    na hora a cobrar um serviço que não existe.
    """
    if servico not in MAO_DE_OBRA:
        raise ValueError(f"serviço fora da tabela: {servico!r}")
    return MAO_DE_OBRA[servico]


def desconto(total_centavos: int) -> int:
    """Devolve o desconto em centavos para um total, pela faixa maior
    que se aplicar. Abaixo da primeira faixa, não há desconto.
    """
    percentual = 0
    for piso, percentual_faixa in FAIXAS_DE_DESCONTO:
        if total_centavos >= piso:
            percentual = percentual_faixa
    return total_centavos * percentual // 100


def fechar_orcamento(pecas_centavos: int, servico: str) -> dict[str, int]:
    """Fecha o orçamento de uma ordem de serviço.

    Recebe o valor das peças (em centavos) e o tipo de serviço; devolve
    um dicionário com as quatro linhas que o cliente vê: peças, mão de
    obra, desconto e total. O desconto incide sobre o valor inteiro
    (peças mais mão de obra), que é a regra da casa.
    """
    mao = custo_mao_de_obra(servico)
    bruto = pecas_centavos + mao
    corta = desconto(bruto)
    return {
        "pecas": pecas_centavos,
        "mao_de_obra": mao,
        "desconto": corta,
        "total": bruto - corta,
    }
