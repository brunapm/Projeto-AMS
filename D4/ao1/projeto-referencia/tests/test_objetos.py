# -*- coding: utf-8 -*-
"""`objetos` com um serviço falso em memória — sem rede, sem container."""

import exemplo.objetos as objetos_mod
from exemplo.objetos import PREFIXOS, bucket, garantir_estrutura, listar


class ObjetoFalso:
    """O suficiente da API boto3 que o módulo usa, em um dicionário."""

    def __init__(self):
        self.objetos: dict[str, bytes] = {}
        self.buckets: set[str] = set()

    def list_buckets(self):
        return {"Buckets": [{"Name": b} for b in sorted(self.buckets)]}

    def create_bucket(self, Bucket):
        self.buckets.add(Bucket)

    def head_bucket(self, Bucket):
        if Bucket not in self.buckets:
            raise RuntimeError(f"bucket {Bucket} não existe")

    def list_objects_v2(self, Bucket, Prefix=""):
        chaves = [k for k in self.objetos if k.startswith(Prefix)]
        return {"KeyCount": len(chaves), "Contents": [{"Key": k} for k in chaves]}

    def put_object(self, Bucket, Key, Body):
        self.objetos[Key] = Body

    def upload_file(self, Filename, Bucket, Key):
        self.objetos[Key] = Filename


def test_estrutura_cria_bucket_e_cinco_prefixos():
    falso = ObjetoFalso()
    criados = garantir_estrutura(cli=falso)
    assert bucket() in falso.buckets
    assert set(criados) == set(PREFIXOS)
    for prefixo in PREFIXOS:
        assert f"{prefixo}/LEIA-ME.txt" in falso.objetos


def test_estrutura_e_idempotente():
    falso = ObjetoFalso()
    garantir_estrutura(cli=falso)
    segunda = garantir_estrutura(cli=falso)
    assert segunda == []
    assert len([k for k in falso.objetos if k.endswith("LEIA-ME.txt")]) == len(PREFIXOS)


def test_listar_devolve_so_o_prefixo_pedido(monkeypatch):
    falso = ObjetoFalso()
    garantir_estrutura(cli=falso)
    falso.objetos["brutos/nf-001.pdf"] = b"..."
    monkeypatch.setattr(objetos_mod, "bucket", lambda: "projeto")
    chaves = listar("brutos/", cli=falso)
    assert "brutos/nf-001.pdf" in chaves
    assert all(not c.startswith("modelos/") for c in chaves)
