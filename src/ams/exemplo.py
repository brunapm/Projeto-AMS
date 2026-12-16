"""Demonstração do laboratório 01 da D4: uma função tipada, uma linha "resultado:"."""


def main() -> None:
    from ams.baseline import EstadoDaFrota, decidir

    # O caso C01 de D2/lab06-agente-baseline/casos-dataset.csv, com os tipos
    # que carregar_casos aplica. Sem id_caso, acao_correta e grupo: o agente não os vê.
    leitura = {"udi": 806, "ciclo": 9, "tipo_maquina": "M",
               "desgaste_min": 112.0, "delta_temperatura_k": 10.9,
               "rotacao_rpm": 1412.0, "torque_nm": 47.4, "falhou_depois": 0}
    print(f"resultado: decisão da linha de base = {decidir(leitura, EstadoDaFrota())}")


if __name__ == "__main__":
    main()
