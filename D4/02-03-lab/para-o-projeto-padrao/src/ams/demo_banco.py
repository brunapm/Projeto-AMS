# -*- coding: utf-8 -*-
"""Demonstração do laboratório 02: lê e escreve no banco pelo nome do serviço."""

import os

import psycopg


def main() -> None:
    with psycopg.connect(os.environ["BANCO_URL"], autocommit=True) as conexao:
        conexao.execute(
            "CREATE TABLE IF NOT EXISTS visitas "
            "(id bigserial PRIMARY KEY, quando timestamptz DEFAULT now())"
        )
        conexao.execute("INSERT INTO visitas VALUES (DEFAULT)")
        total = conexao.execute("SELECT count(*) FROM visitas").fetchone()[0]
    print(f"resultado: visita numero {total} registrada no banco")


if __name__ == "__main__":
    main()
