# -*- coding: utf-8 -*-
"""`dados` funciona sem serviço nenhum — é o ponto."""

import json

from exemplo.dados import Registro, carregar, resumir, validar


def test_carregar_json_e_jsonl(tmp_path):
    origem_json = tmp_path / "casos.json"
    origem_json.write_text(
        json.dumps([{"id": "a", "texto": "caso um", "prioridade": 2}]),
        encoding="utf-8",
    )
    origem_jsonl = tmp_path / "casos.jsonl"
    origem_jsonl.write_text(
        '{"id": "b", "texto": "caso dois"}\n{"id": "c", "texto": "caso três"}\n',
        encoding="utf-8",
    )
    assert [r.id for r in carregar(origem_json)] == ["a"]
    assert [r.id for r in carregar(origem_jsonl)] == ["b", "c"]


def test_carregar_arquivo_vazio_devolve_lista_vazia(tmp_path):
    vazio = tmp_path / "vazio.jsonl"
    vazio.write_text("", encoding="utf-8")
    assert carregar(vazio) == []


def test_validar_separa_validos_de_problemas():
    bons = [Registro(id="a", texto="ok")]
    validos, problemas = validar(bons)
    assert len(validos) == 1
    assert problemas == []


def test_resumir_conta_por_prioridade():
    registros = [
        Registro(id="a", texto="x", prioridade=1),
        Registro(id="b", texto="y", prioridade=1),
        Registro(id="c", texto="z", prioridade=3),
    ]
    resumo = resumir(registros)
    assert resumo["total"] == 3
    assert resumo["por_prioridade"] == {"1": 2, "3": 1}
