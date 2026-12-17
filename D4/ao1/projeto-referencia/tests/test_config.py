# -*- coding: utf-8 -*-
"""A configuração vazia vale como ausente — e as regras de rota têm um dono.

O defeito que motivou estes testes: o Compose SEMPRE define as
variáveis que interpola, mesmo vazias, e `os.environ.get(nome, padrao)`
nunca chegava ao padrão — a cadeia vazia virava URL quebrada.
"""

import pytest

from exemplo.config import ambiente


def test_ambiente_devolve_o_valor_quando_preenchida(monkeypatch):
    monkeypatch.setenv("X_TESTE", "http://servico:1234")
    assert ambiente("X_TESTE", "http://padrao") == "http://servico:1234"


def test_ambiente_devolve_o_padrao_quando_ausente(monkeypatch):
    monkeypatch.delenv("X_TESTE", raising=False)
    assert ambiente("X_TESTE", "http://padrao") == "http://padrao"


def test_ambiente_trata_cadeia_vazia_como_ausente(monkeypatch):
    """O caso que o Compose produz: variável definida, valor vazio."""
    monkeypatch.setenv("X_TESTE", "")
    assert ambiente("X_TESTE", "http://padrao") == "http://padrao"


def test_ambiente_trata_espacos_como_ausente(monkeypatch):
    monkeypatch.setenv("X_TESTE", "   ")
    assert ambiente("X_TESTE", "http://padrao") == "http://padrao"


# ── as regras de rota moram num lugar só ─────────────────────────────────────


@pytest.fixture()
def ambiente_limpo(monkeypatch):
    for nome in ("AUTOMACAO_URL", "RASTROS_URL", "LANGFUSE_HOST", "RASTROS_DESTINO"):
        monkeypatch.delenv(nome, raising=False)
    return monkeypatch


def test_rota_rastros_hospedada(ambiente_limpo):
    ambiente_limpo.setenv("RASTROS_DESTINO", "hospedado")
    from api.principal import rota_rastros

    assert rota_rastros() == "hospedada"


def test_rota_rastros_local(ambiente_limpo):
    ambiente_limpo.setenv("RASTROS_DESTINO", "local")
    from api.principal import rota_rastros

    assert rota_rastros() == "local"


def test_rota_rastros_nenhuma_mesmo_com_cadeia_vazia(ambiente_limpo):
    """O Compose define RASTROS_DESTINO="" — nenhuma rota é o estado correto."""
    ambiente_limpo.setenv("RASTROS_DESTINO", "")
    from api.principal import rota_rastros

    assert rota_rastros() == "nenhuma"


def test_rota_rastros_nao_se_deduz_das_variaveis_de_endereco(ambiente_limpo):
    """Endereço preenchido NÃO escolhe a rota: quem escolhe é o destino.

    Sem esta garantia, a rota de saúde diria "hospedada" porque as chaves
    estão no ambiente, enquanto o `exemplo.rastros` mandaria o rastro para o
    coletor local — a rota afirmando um lugar e o dado indo para outro.
    """
    ambiente_limpo.setenv("LANGFUSE_HOST", "https://nuvem.exemplo")
    ambiente_limpo.setenv("RASTROS_URL", "http://rastros:6006")
    from api.principal import rota_rastros

    assert rota_rastros() == "nenhuma"

    ambiente_limpo.setenv("RASTROS_DESTINO", "local")
    assert rota_rastros() == "local"


def test_sonda_rastros_hospedada_nao_bate_na_rede(ambiente_limpo):
    """A presença da configuração já conta — bater gastaria cota à toa."""
    ambiente_limpo.setenv("RASTROS_DESTINO", "hospedado")
    ambiente_limpo.setenv("LANGFUSE_HOST", "https://nuvem.exemplo")
    from api import principal

    principal._sonda_rastros()  # não sobra exceção e não faz pedido HTTP


def test_sonda_rastros_sem_nenhuma_rota_sobe_excecao_nomeada(ambiente_limpo):
    from api import principal

    with pytest.raises(RuntimeError, match="nenhuma rota de rastros"):
        principal._sonda_rastros()


def test_automacao_vazia_vira_o_endereco_do_compose(ambiente_limpo):
    ambiente_limpo.setenv("AUTOMACAO_URL", "")
    from api.principal import automacao_configurada, rota_automacao

    assert rota_automacao() == "http://automacao:5678"
    assert automacao_configurada() is False


def test_automacao_preenchida_e_reconhecida(ambiente_limpo):
    ambiente_limpo.setenv("AUTOMACAO_URL", "https://n8n.exemplo")
    from api.principal import automacao_configurada, rota_automacao

    assert rota_automacao() == "https://n8n.exemplo"
    assert automacao_configurada() is True


def test_sonda_automacao_vazia_e_escolha_documentada_e_nao_bate_na_rede(ambiente_limpo):
    """Vazia no perfil leve: fluxo em Python, e não serviço caído."""
    ambiente_limpo.setenv("AUTOMACAO_URL", "")
    from api import principal

    principal._sonda_automacao()  # não sobra exceção e não faz pedido HTTP
