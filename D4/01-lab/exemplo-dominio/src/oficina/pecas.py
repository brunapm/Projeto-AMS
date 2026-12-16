"""Catálogo de peças da oficina, com preço unitário em centavos.

Preços em centavos de propósito: dinheiro em número de ponto flutuante
é a forma clássica de perder centavos sem perceber. O catálogo é uma
constante do módulo — este exemplo não lê nem escreve arquivo.
"""

from __future__ import annotations

CATALOGO: dict[str, int] = {
    "OL-210": 4900,   # óleo do motor 5W30, litro
    "FL-114": 3200,   # filtro de óleo
    "FR-330": 18700,  # pastilha de freio dianteira, jogo
    "PV-052": 9600,   # pneu 185/65 R15
    "AL-701": 2450,   # lâmpada do farol
}


def buscar_peca(codigo: str) -> tuple[str, int] | None:
    """Devolve (codigo, preço em centavos) da peça, ou None se não existe.

    O código é normalizado para maiúsculas antes da busca — o usuário
    do balcão digita "ol-210" e quer a mesma peça.
    """
    chave = codigo.strip().upper()
    if chave not in CATALOGO:
        return None
    return (chave, CATALOGO[chave])


def valor_itens(codigos: list[str]) -> int:
    """Soma o preço das peças de uma lista de códigos, em centavos.

    Código que não existe no catálogo levanta ValueError com o código
    dentro da mensagem — um orçamento com peça inexistente é erro de
    digitação, e erro de digitação se corrige na hora, não se ignora.
    """
    total = 0
    for codigo in codigos:
        peca = buscar_peca(codigo)
        if peca is None:
            raise ValueError(f"peça inexistente no catálogo: {codigo!r}")
        total += peca[1]
    return total


def listar_por_faixa(minimo_centavos: int, maximo_centavos: int) -> list[str]:
    """Devolve os códigos das peças cujo preço fica na faixa, em ordem
    de preço, mais barato primeiro. Faixa inclui os dois extremos.
    """
    escolhidas = [
        (preco, codigo)
        for codigo, preco in CATALOGO.items()
        if minimo_centavos <= preco <= maximo_centavos
    ]
    return [codigo for _preco, codigo in sorted(escolhidas)]
