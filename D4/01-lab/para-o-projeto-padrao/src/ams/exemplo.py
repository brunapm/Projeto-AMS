"""Demonstração do laboratório 01 da D4: uma função tipada, uma linha "resultado:"."""


def main() -> None:
    from ams.baseline import EstadoDaFrota, decidir

    leitura = {"data": "2026-03-02", "tipo_maquina": "PRENSA", "idade_meses": 48,
               "temperatura_c": 81.5, "vibracao_mm_s": 4.1,
               "horas_desde_manutencao": 96.0, "falhou_depois": 0}
    print(f"resultado: decisão da linha de base = {decidir(leitura, EstadoDaFrota())}")


if __name__ == "__main__":
    main()
