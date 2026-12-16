# Para o projeto padrão (AMS) — o que copiar, e para onde

Esta pasta existe para quem leva o **projeto padrão do curso** (o AMS) para
dentro do container. Ela espelha a raiz do repositório: cada arquivo vai no
caminho em que ele aparece aqui.

| Arquivo | Vai para | Para que serve |
|---|---|---|
| `src/ams/exemplo.py` | `src/ams/exemplo.py` | o programa de demonstração que o teste procura (a linha `resultado:`) |
| `src/ams/baseline.py` | `src/ams/baseline.py` | a linha de base da D2, que o `exemplo.py` chama |

```powershell
robocopy .\para-o-projeto-padrao <caminho-do-seu-repositorio> /E
```

```bash
cp -r ./para-o-projeto-padrao/. <caminho-do-seu-repositorio>/
```

**Se você já tem o seu `src/ams/baseline.py`** (a entrega da N2 da D2), copie
só o `exemplo.py` — o seu baseline é o que vale, e o daqui é apenas a cópia
de referência para quem não o tiver à mão.

**Se o seu projeto não é o AMS**, esta pasta não é para você: escreva o seu
`exemplo.py` com o modelo da seção 0 do enunciado, adaptando a chamada ao
seu domínio. São seis linhas.
