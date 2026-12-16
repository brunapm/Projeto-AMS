def main() -> None: 
    from oficina.orcamento import fechar_orcamento 
    orcamento = fechar_orcamento(45000, "troca_oleo") 
    print(f"resultado: total do orçamento = {orcamento['total']} centavos")
    
if __name__ == "__main__": 
    main()