# -*- coding: utf-8 -*-
"""A troca local ↔ API é configuração — provado sem rede, com a rede falsa."""

import exemplo.cliente_llm as cliente_llm
import pytest
from exemplo.cliente_llm import ClienteAPI, ClienteLocal, Resposta, cliente


def _rede_falsa(url, corpo, cabecalhos):
    """Grava a chamada e responde como o serviço responderia."""
    _rede_falsa.ultima = (url, corpo, cabecalhos)
    if "generativelanguage" in url:
        return {
            "candidates": [{"content": {"parts": [{"text": "resposta da API"}]}}]
        }
    return {"choices": [{"message": {"content": "resposta local"}}]}


def test_origem_local_fala_com_modelo_url(monkeypatch):
    monkeypatch.setenv("MODELO_ORIGEM", "local")
    monkeypatch.setenv("MODELO_URL", "http://modelo:11434/v1")
    monkeypatch.setenv("MODELO_NOME", "qwen2.5:3b-instruct-q4_K_M")
    monkeypatch.setattr(cliente_llm, "_postar", _rede_falsa)

    resposta = cliente().chamar("olá")
    assert isinstance(resposta, Resposta)
    assert resposta.origem == "local"
    url, corpo, _ = _rede_falsa.ultima
    assert url == "http://modelo:11434/v1/chat/completions"
    assert corpo["model"] == "qwen2.5:3b-instruct-q4_K_M"


def test_origem_api_fala_com_gemini(monkeypatch):
    monkeypatch.setenv("MODELO_ORIGEM", "api")
    monkeypatch.setenv("GEMINI_API_KEY", "chave-de-teste-dos-testes")
    monkeypatch.delenv("MODELO_URL", raising=False)
    monkeypatch.setattr(cliente_llm, "_postar", _rede_falsa)

    resposta = cliente().chamar("olá")
    assert resposta.origem == "api"
    url, _, cabecalhos = _rede_falsa.ultima
    assert "generativelanguage.googleapis.com" in url
    assert cabecalhos["x-goog-api-key"] == "chave-de-teste-dos-testes"


def test_origem_api_sem_chave_falha_com_instrucao(monkeypatch):
    monkeypatch.setenv("MODELO_ORIGEM", "api")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="aistudio"):
        cliente()


def test_a_troca_nao_muda_o_tipo_de_resposta(monkeypatch):
    """O mesmo `chamar()` serve aos dois destinos — só a variável muda."""
    monkeypatch.setattr(cliente_llm, "_postar", _rede_falsa)
    monkeypatch.setenv("MODELO_URL", "http://modelo:11434/v1")
    monkeypatch.setenv("MODELO_NOME", "m")
    monkeypatch.setenv("MODELO_ORIGEM", "local")
    assert type(cliente()) is ClienteLocal
    monkeypatch.setenv("MODELO_ORIGEM", "api")
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    assert type(cliente()) is ClienteAPI


# ── a terceira origem: gravado (D4-E3 slide 27) ─────────────────────────────

def _gravação(tmp_path, usando="local"):
    import json

    conteudo = {
        usando: {
            "pergunta da gravação": {
                "texto": "resposta que saiu na máquina que gravou",
                "modelo": "modelo-da-gravacao",
                "latencia_ms": 1234,
            }
        }
    }
    arquivo = tmp_path / "respostas-gravadas.json"
    arquivo.write_text(json.dumps(conteudo, ensure_ascii=False), encoding="utf-8")
    return arquivo


def test_origem_gravado_devolve_a_latencia_gravada(monkeypatch, tmp_path):
    """O ponto delicado da terceira origem: leitura de arquivo volta em
    microssegundos; a Resposta carrega a latência MEDIDA NA MÁQUINA QUE
    GRAVOU — e o campo de origem diz 'gravado', para ninguém confundir o
    número com o da própria máquina."""
    monkeypatch.setenv("MODELO_ORIGEM", "gravado")
    monkeypatch.setenv("RESPOSTAS_GRAVADAS", str(_gravação(tmp_path)))
    monkeypatch.delenv("GRAVACAO_USAR", raising=False)

    resposta = cliente().chamar("pergunta da gravação")

    assert isinstance(resposta, Resposta)
    assert resposta.origem == "gravado"
    assert resposta.latencia_ms == 1234
    assert resposta.texto == "resposta que saiu na máquina que gravou"
    assert resposta.modelo == "modelo-da-gravacao"


def test_gravacao_usar_escolhe_qual_gravacao(monkeypatch, tmp_path):
    monkeypatch.setenv("MODELO_ORIGEM", "gravado")
    monkeypatch.setenv("RESPOSTAS_GRAVADAS", str(_gravação(tmp_path, usando="api")))
    monkeypatch.setenv("GRAVACAO_USAR", "api")
    resposta = cliente().chamar("pergunta da gravação")
    assert resposta.origem == "gravado"


def test_gravacao_sem_arquivo_falha_com_instrucao(monkeypatch):
    monkeypatch.setenv("MODELO_ORIGEM", "gravado")
    monkeypatch.delenv("RESPOSTAS_GRAVADAS", raising=False)
    with pytest.raises(RuntimeError, match="RESPOSTAS_GRAVADAS"):
        cliente()


def test_gravacao_com_pergunta_de_fora_falha_com_instrucao(monkeypatch, tmp_path):
    """O medir.py só reconhece as vinte perguntas do pacote — e é por elas
    que a gravação é indexada."""
    monkeypatch.setenv("MODELO_ORIGEM", "gravado")
    monkeypatch.setenv("RESPOSTAS_GRAVADAS", str(_gravação(tmp_path)))
    monkeypatch.delenv("GRAVACAO_USAR", raising=False)
    with pytest.raises(RuntimeError, match="gravação não tem"):
        cliente().chamar("pergunta que nunca foi gravada")
