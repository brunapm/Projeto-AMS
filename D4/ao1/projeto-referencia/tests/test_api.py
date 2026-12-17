# -*- coding: utf-8 -*-
"""A API funciona sem banco, sem objetos, sem modelo — sondas substituídas.

Se algum módulo só funcionasse com serviço de pé, a camada de configuração
não estaria isolando o acesso — e isso é exatamente o que estes testes
provam que não acontece.
"""

import pytest
from fastapi.testclient import TestClient

import api.principal as principal
from api.adaptador_baseline import decidir


@pytest.fixture()
def cliente_api(monkeypatch):
    """App de teste: preparação de subida e sondas sob controle do teste."""
    monkeypatch.setattr(principal, "_preparar_banco", lambda: None)
    from exemplo import objetos

    monkeypatch.setattr(objetos, "garantir_estrutura", lambda: [])
    # A rota de rastros é declarada, então basta declará-la: o teste quer a
    # rota local, e a presença das LANGFUSE_* no ambiente da máquina deixou
    # de influenciar a decisão (test_config garante que não influencia).
    monkeypatch.setenv("RASTROS_DESTINO", "local")
    monkeypatch.setenv("RASTROS_URL", "http://rastros:6006")
    monkeypatch.setenv("AUTOMACAO_URL", "http://automacao:5678")
    monkeypatch.setenv("BANCO_URL", "postgresql://teste@teste:5432/teste")
    monkeypatch.setattr(objetos, "cliente", lambda: (_ for _ in ()).throw(RuntimeError))
    with TestClient(principal.app) as cliente:
        yield cliente


def _sonda(nome, comportamento, monkeypatch):
    """Substitui a sonda DENTRO do dicionário que a rota consulta."""
    monkeypatch.setitem(principal.DEPENDENCIAS, nome, comportamento)


def _sondas_todas_ok(monkeypatch):
    for nome in principal.DEPENDENCIAS:
        _sonda(nome, lambda: None, monkeypatch)


def test_saude_responde_pronto_com_tudo_ok(cliente_api, monkeypatch):
    _sondas_todas_ok(monkeypatch)
    corpo = cliente_api.get("/health").json()
    assert corpo["pronto"] is True
    assert all(v == "ok" for v in corpo["detalhe"].values())


def test_saude_e_honesta_com_o_banco_fora(cliente_api, monkeypatch):
    """Derrubar o banco muda o estado da rota — e para pior."""
    def banco_fora():
        raise RuntimeError("conexão recusada")

    _sonda("banco", banco_fora, monkeypatch)
    _sonda("objetos", lambda: None, monkeypatch)
    _sonda("automacao", lambda: None, monkeypatch)
    _sonda("rastros", lambda: None, monkeypatch)
    corpo = cliente_api.get("/health").json()
    assert corpo["pronto"] is False
    assert corpo["detalhe"]["banco"] == "falhou"
    assert corpo["detalhe"]["api"] == "ok"


def test_saude_nao_diz_ok_para_o_que_ficou_de_fora(cliente_api, monkeypatch):
    """Três estados, e não dois: escolha documentada não é "ok" nem "falhou".

    No perfil leve, `AUTOMACAO_URL` vazia quer dizer "o fluxo é feito em
    Python" — uma das duas rotas previstas. Dizer "ok" ali afirmaria que um
    serviço respondeu quando não há serviço, que é a mesma mentira pequena que
    o verificador deixou de contar sobre o modelo ausente. E o serviço continua
    PRONTO: prontidão é sobre o que falhou, não sobre o que está de pé.
    """
    _sondas_todas_ok(monkeypatch)
    monkeypatch.setenv("AUTOMACAO_URL", "")
    monkeypatch.setenv("RASTROS_DESTINO", "hospedado")
    monkeypatch.setenv("LANGFUSE_HOST", "https://exemplo-hospedado")

    corpo = cliente_api.get("/health").json()

    assert corpo["detalhe"]["automacao"].startswith("não configurada")
    assert corpo["detalhe"]["rastros"].startswith("rota hospedada")
    assert "falhou" not in corpo["detalhe"].values()
    assert corpo["pronto"] is True


def test_pronto_e_falso_so_quando_algo_falhou_de_fato(cliente_api, monkeypatch):
    """A escolha documentada convive com uma falha real sem escondê-la."""
    _sondas_todas_ok(monkeypatch)
    monkeypatch.setenv("AUTOMACAO_URL", "")
    _sonda("banco", lambda: (_ for _ in ()).throw(RuntimeError("recusada")), monkeypatch)

    corpo = cliente_api.get("/health").json()

    assert corpo["pronto"] is False
    assert corpo["detalhe"]["banco"] == "falhou"
    assert corpo["detalhe"]["automacao"].startswith("não configurada")


def test_decidir_chama_o_adaptador(cliente_api):
    resposta = cliente_api.post("/decidir", json={"texto": "caso", "prioridade": 1})
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["decisao"]["decisao"] == "atender agora"
    assert corpo["decisao"]["fonte"]


def test_decidir_valida_a_entrada(cliente_api):
    assert cliente_api.post("/decidir", json={"prioridade": 1}).status_code == 422


def test_a_entrada_tem_teto_e_o_teto_fala_o_que_fazer(cliente_api):
    """O teto de entrada (D4-E3 slide 8). Sem ele, alguém envia um
    livro — e a rota aceita, porque validação de tamanho não é trabalho da
    rota, é do modelo de entrada. O limite acompanha o que o bloco B1 ensina."""
    livro = "a" * 10_001
    resposta = cliente_api.post("/decidir", json={"texto": livro, "prioridade": 3})
    assert resposta.status_code == 422
    mensagem = resposta.json()["detail"][0]["msg"]
    assert "10" in mensagem  # a mensagem nomeia o teto, não só "inválido"

    na_medida = cliente_api.post("/decidir", json={"texto": "a" * 10_000, "prioridade": 3})
    assert na_medida.status_code == 200


def test_roteador_de_ferramentas_esta_ligado_e_vazio(cliente_api):
    """Contrato de Saída: /tools existe na documentação e não tem rota ainda."""
    caminhos = cliente_api.get("/openapi.json").json()["paths"]
    assert "/decidir" in caminhos
    assert "/health" in caminhos
    assert not any(c.startswith("/tools/") for c in caminhos)


def test_o_adaptador_tem_a_assinatura_do_contrato():
    resultado = decidir("qualquer texto", 2)
    assert set(resultado) >= {"decisao", "fonte"}


def test_a_subida_nao_morre_sem_dependencia_configurada(monkeypatch):
    """A subida REAL, sem nenhuma dependência configurada, e sem substituir
    a preparação: a aplicação tem de subir mesmo assim.

    Este é o único teste do arquivo que NÃO usa o `cliente_api`, e é de
    propósito: aquela fixture troca `_preparar_banco` e `garantir_estrutura`
    por funções vazias, e foi essa troca que deixou o defeito passar — a
    preparação verdadeira nunca rodava aqui, então ninguém notou que ela
    matava o processo. A publicação de referência é que notou, falhando duas
    vezes no provedor com `KeyError: 'OBJETOS_URL'` e nenhuma `/health` de pé
    para dizer isso.

    O que se exige: subir sem exceção, e a rota de saúde ACUSAR as duas.
    """
    for nome in (
        "BANCO_URL",
        "OBJETOS_URL",
        "OBJETOS_ACCESS_KEY",
        "OBJETOS_SECRET_KEY",
        "AUTOMACAO_URL",
        "RASTROS_DESTINO",
        "RASTROS_URL",
    ):
        monkeypatch.delenv(nome, raising=False)

    # Sem `with`, o lifespan não roda e o teste não provaria nada.
    with TestClient(principal.app) as cliente:
        corpo = cliente.get("/health").json()

    assert corpo["detalhe"]["banco"] == "falhou"
    assert corpo["detalhe"]["objetos"] == "falhou"
    assert corpo["pronto"] is False


def test_dependencia_de_pe_mas_sem_preparacao_nao_conta_como_ok(monkeypatch):
    """O serviço RESPONDE, mas a preparação da subida não rodou nele.

    É a brecha que proteger a subida abriu: a sonda só pergunta "você
    responde?", e um armazenamento de pé responde `ok` mesmo sem os cinco
    prefixos, com a aplicação incapaz de usá-lo. Dizer `ok` aqui seria trocar
    uma queda barulhenta por uma mentira silenciosa — a pior das duas, porque
    esta rota é o que o aluno abre no navegador.
    """
    monkeypatch.setattr(principal, "_preparar_banco", lambda: None)
    from exemplo import objetos

    def _falha_na_preparacao():
        raise RuntimeError("armazenamento fora do ar na subida")

    monkeypatch.setattr(objetos, "garantir_estrutura", _falha_na_preparacao)
    monkeypatch.setenv("RASTROS_DESTINO", "local")
    monkeypatch.setenv("AUTOMACAO_URL", "http://automacao:5678")

    with TestClient(principal.app) as cliente:
        # Todas as sondas passam: nada está fora do ar AGORA.
        _sondas_todas_ok(monkeypatch)
        corpo = cliente.get("/health").json()

    assert corpo["detalhe"]["objetos"].startswith("falhou")
    assert "RuntimeError" in corpo["detalhe"]["objetos"]
    assert corpo["detalhe"]["banco"] == "ok"
    assert corpo["pronto"] is False
