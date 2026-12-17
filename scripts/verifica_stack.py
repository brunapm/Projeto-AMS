# -*- coding: utf-8 -*-
"""`verifica_stack` — o relatório item a item do stack do AMS.

É o programa que o aluno entrega e que o professor roda para corrigir.
Imprime ✅, ➖ ou ❌ por verificação e, em cada falha ou aviso, o que fazer
(formato do docs/04 §5). Detecta sozinho em que perfil está rodando
(completo ou leve) pelas variáveis de ambiente — o aluno não precisa dizer.

Código de saída: 0 se tudo passa, 1 se algo falha, 2 se a verificação não
pôde ser feita (o caso do perfil completo executado fora da rede do stack) —
serve para verificação automática. O 2 existe para não confundir "o stack está
quebrado" com "o verificador olhou do lugar errado". O modelo ausente NÃO falha
o conjunto: o stack sobe sem ele.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# O programa roda de onde o aluno chamar; o código da aplicação mora em src/.
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ))

# Emojis e acentos precisam sobreviver ao console do Windows mesmo quando a
# saída é redirecionada para arquivo (o PowerShell às vezes usa cp1252 aí).
for _canal in (sys.stdout, sys.stderr):
    if hasattr(_canal, "reconfigure"):
        _canal.reconfigure(encoding="utf-8", errors="replace")

# As dependências vêm antes de qualquer verificação — e se faltarem, o que o
# aluno precisa ler NÃO é um traceback. No perfil completo este programa é
# feito para rodar DE DENTRO do stack, onde elas já estão instaladas; quem o
# chama do próprio terminal com outro ambiente virtual ativo (o do projeto
# dele, por exemplo) tropeça aqui antes de chegar no aviso do lugar errado.
try:
    import httpx  # noqa: E402
    import psycopg  # noqa: E402

    from ams import objetos  # noqa: E402
    from ams.objetos import ambiente  # noqa: E402
except ModuleNotFoundError as _erro:
    print("⚠️  não foi possível verificar — falta uma dependência deste projeto")
    print(f"   o que falta: {_erro.name}")
    print()
    print("   No perfil COMPLETO o jeito certo é de dentro do stack, onde as")
    print("   dependências já estão instaladas (e onde os nomes de serviço")
    print("   existem):")
    print("     docker compose -f infra/docker-compose.yml --env-file infra/.env \\")
    print("       exec api python scripts/verifica_stack.py")
    print()
    print("   Para rodar da SUA máquina (é o caso do perfil leve), instale as")
    print("   dependências DESTE projeto — que não são as do seu projeto:")
    print("     pip install -r requirements.txt")
    raise SystemExit(2)

TITULO = "Verificação do stack do AMS"


class Item:
    """Uma verificação, em três estados.

    `ok` decide se o conjunto falha. `neutro` existe porque há verificação que
    não falha e também não passa — o modelo local ausente é a única hoje.
    Marcá-la com ✅ afirmaria que o serviço responde quando ele não responde,
    e é o tipo de mentira pequena que faz o aluno parar de ler o relatório.
    """

    def __init__(
        self,
        nome: str,
        ok: bool,
        detalhe: str = "",
        remedio: str = "",
        neutro: bool = False,
    ):
        self.nome = nome
        self.ok = ok
        self.detalhe = detalhe
        self.remedio = remedio
        self.neutro = neutro


def _perfil() -> str:
    """Perfil detectado pelas variáveis, sem o aluno precisar dizer."""
    if ambiente("MODELO_ORIGEM", "local") == "api" or "neon.tech" in ambiente("BANCO_URL"):
        return "leve"
    return "completo"


def verificar_banco() -> Item:
    url = ambiente("BANCO_URL")
    if not url:
        return Item(
            "banco responde",
            False,
            "BANCO_URL vazia",
            "no perfil completo basta preencher POSTGRES_PASSWORD no .env; "
            "no perfil leve, cole a URL do Neon",
        )
    try:
        with psycopg.connect(url, connect_timeout=5) as conexao:
            linha = conexao.execute("SELECT 1").fetchone()
        return Item("banco responde", linha is not None, f"SELECT 1 ok ({url.split('@')[-1]})")
    except Exception as erro:  # noqa: BLE001
        return Item(
            "banco responde",
            False,
            str(erro).splitlines()[0],
            "suba o serviço (`docker compose -f infra/docker-compose.yml up -d banco`) "
            "ou confira a BANCO_URL do .env",
        )


def verificar_extensao_vetores() -> Item:
    if not ambiente("BANCO_URL"):
        return Item(
            "extensão de vetores instalada",
            False,
            "BANCO_URL vazia — o banco não está configurado",
            "resolva antes o item do banco",
        )
    try:
        with psycopg.connect(ambiente("BANCO_URL"), connect_timeout=5) as conexao:
            linha = conexao.execute(
                "SELECT extname FROM pg_extension WHERE extname = 'vector'"
            ).fetchone()
        if linha is None:
            return Item(
                "extensão de vetores instalada",
                False,
                "pgvector não está entre as extensões",
                "no perfil completo use a imagem pgvector/pgvector:pg16, que já a traz",
            )
        return Item("extensão de vetores instalada", True, "extensão vector presente")
    except Exception as erro:  # noqa: BLE001
        return Item("extensão de vetores instalada", False, str(erro).splitlines()[0])


# As colunas do D4-E2 slide 36 — a tabela que o projeto cria. Se alguém
# recriar a tabela antiga (texto/metadados), o programa diz a diferença.
COLUNAS_DO_SLIDE = ("id", "caminho", "trecho", "criado_em", "vetor")


def verificar_tabela_documentos() -> Item:
    if not ambiente("BANCO_URL"):
        return Item(
            "tabela de documentos existe",
            False,
            "BANCO_URL vazia — o banco não está configurado",
            "resolva antes o item do banco",
        )
    try:
        with psycopg.connect(ambiente("BANCO_URL"), connect_timeout=5) as conexao:
            linha = conexao.execute("SELECT to_regclass('public.documentos')").fetchone()
            if linha[0] is None:
                return Item(
                    "tabela de documentos existe",
                    False,
                    "public.documentos não existe",
                    "suba a API uma vez (`… up --build`): a tabela é criada na subida",
                )
            colunas = [
                nome
                for (nome,) in conexao.execute(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema = 'public' AND table_name = 'documentos' "
                    "ORDER BY ordinal_position"
                ).fetchall()
            ]
        esperadas = list(COLUNAS_DO_SLIDE)
        if colunas != esperadas:
            faltando = [c for c in esperadas if c not in colunas]
            sobrando = [c for c in colunas if c not in esperadas]
            diferenca = []
            if faltando:
                diferenca.append(f"falta: {', '.join(faltando)}")
            if sobrando:
                diferenca.append(f"sobra: {', '.join(sobrando)}")
            if not diferenca:
                diferenca.append(f"ordem difere: {', '.join(colunas)}")
            return Item(
                "tabela de documentos existe",
                False,
                "colunas diferentes das do slide 36 — " + "; ".join(diferenca),
                "a tabela do projeto é a do D4-E2 slide 36 (id, caminho, trecho, "
                "criado_em, vetor); recrie-a (`DROP TABLE documentos` e suba a API)",
            )
        return Item(
            "tabela de documentos existe",
            True,
            "public.documentos — colunas do slide 36",
        )
    except Exception as erro:  # noqa: BLE001
        return Item("tabela de documentos existe", False, str(erro).splitlines()[0])


def verificar_objetos() -> Item:
    # Antes de tentar a conexão: credencial VAZIA é o caso mais comum, e ele
    # tem nome próprio. Sem `infra/.env`, o Compose avisa que a variável não
    # está definida e segue com cadeia vazia — o servidor de objetos sobe com
    # a credencial PADRÃO dele, a aplicação tenta com a vazia, e a resposta é
    # um 403 que não fala de .env nenhum. Os containers ficam todos `healthy`:
    # esta é a falha que só o verificador pega.
    if not ambiente("OBJETOS_ACCESS_KEY") or not ambiente("OBJETOS_SECRET_KEY"):
        return Item(
            "bucket responde, cinco prefixos",
            False,
            "as chaves de objetos estão VAZIAS — o .env não foi criado ou não foi lido",
            "copie `infra/.env.example` para `infra/.env` e preencha; no perfil "
            "completo as duas chaves são as credenciais que VOCÊ escolhe para o "
            "servidor local (e `OBJETOS_URL=http://objetos:9000`). Depois "
            "`down -v` e `up --wait`: credencial de servidor de objetos, como a "
            "de banco, só vale na PRIMEIRA subida do volume",
        )
    try:
        cli = objetos.cliente()
        cli.head_bucket(Bucket=objetos.bucket())
        presentes = set(objetos.listar("", cli=cli))
        faltando = [p for p in objetos.PREFIXOS if f"{p}/{objetos.MARCADOR}" not in presentes]
        if faltando:
            return Item(
                "bucket responde, cinco prefixos",
                False,
                f"prefixos sem marca: {', '.join(faltando)}",
                "suba a API uma vez — os prefixos são criados na subida "
                "(ou chame objetos.garantir_estrutura())",
            )
        return Item(
            "bucket responde, cinco prefixos",
            True,
            f"{objetos.bucket()}/ com {'/'.join(objetos.PREFIXOS)}",
        )
    except Exception as erro:  # noqa: BLE001
        return Item(
            "bucket responde, cinco prefixos",
            False,
            str(erro).splitlines()[0],
            "confira OBJETOS_URL, OBJETOS_ACCESS_KEY e OBJETOS_SECRET_KEY no .env",
        )


def verificar_modelo() -> Item:
    """Responde OU está declarado como ausente — ausente não falha o conjunto."""
    origem = ambiente("MODELO_ORIGEM", "local")
    if origem == "api":
        return Item(
            "modelo responde",
            True,
            "rota da API configurada — não conferida por chamada, para não exigir chave",
            neutro=True,
        )
    url = ambiente("MODELO_URL")
    if not url:
        return Item(
            "modelo responde",
            True,
            "MODELO_URL vazia — rota local não configurada",
            neutro=True,
        )
    try:
        resposta = httpx.get(f"{url}/models", timeout=5.0)
        resposta.raise_for_status()
        # `.get("data", [])` não serve aqui: o serviço responde 200 com
        # {"data": null} quando NENHUM modelo foi baixado — a chave existe
        # e vale nulo. Com o valor padrão, o `for` recebia None, levantava
        # TypeError e caía no ramo de "serviço inacessível", mandando o
        # aluno subir um serviço que já estava de pé.
        nomes = [m.get("id", "") for m in (resposta.json().get("data") or [])]
        if not nomes:
            return Item(
                "modelo responde",
                True,
                "serviço no ar, NENHUM modelo baixado — ausente, não falha",
                "para baixar, da raiz do projeto: `docker compose -f "
                "infra/docker-compose.yml exec modelo ollama pull "
                "qwen2.5:3b-instruct-q4_K_M` (tarefa do intervalo, D4-E3 slide 24)",
                neutro=True,
            )
        return Item("modelo responde", True, f"modelos carregados: {', '.join(nomes)}")
    except Exception:  # noqa: BLE001
        return Item(
            "modelo responde",
            True,
            "serviço local inacessível — modelo AUSENTE, não falha o conjunto",
            "suba o serviço do modelo ou troque para MODELO_ORIGEM=api no .env",
            neutro=True,
        )


def _sonda_para_item(nome: str, sonda, detalhe_ok: str, remedio: str) -> Item:
    """Envolve uma sonda de `src/ams/saude.py` num Item do relatório.

    As REGRAS (qual rota vale, o que vazia significa) moram na sonda — este
    programa não as reimplementa; só traduz o resultado para o formato do
    docs/04 §5. Uma segunda implementação da mesma regra é o que fazia
    verificador e rota de saúde discordarem.
    """
    try:
        sonda()
    except Exception as erro:  # noqa: BLE001
        return Item(
            f"{nome} responde",
            False,
            str(erro).splitlines()[0] or str(erro),
            remedio,
        )
    return Item(f"{nome} responde", True, detalhe_ok)


def verificar_automacao() -> Item:
    """Perfil leve com AUTOMACAO_URL vazia: rota do fluxo em Python, uma das
    DUAS previstas — aviso, não falha. No perfil completo (e no leve com URL
    preenchida), quem responde é a sonda da API."""
    from ams import saude as principal  # import tardio: as regras são as mesmas da rota

    if _perfil() == "leve" and not principal.automacao_configurada():
        return Item(
            "automação responde",
            True,
            "AUTOMACAO_URL vazia — fluxo feito em Python, uma das duas rotas "
            "previstas (D4-E4)",
            neutro=True,
        )
    url = principal.rota_automacao()
    return _sonda_para_item(
        "automação",
        principal.sonda_automacao,
        f"{url}/healthz",
        "no perfil completo: `… up -d automacao`; no perfil leve, a URL do n8n Cloud",
    )


def verificar_rastros() -> Item:
    """As duas rotas do docs/08 D-08, decididas pela mesma regra que a rota
    de saúde usa. Nenhuma das duas configuradas é a única falha aqui."""
    from ams import saude as principal  # import tardio: as regras são as mesmas da rota

    rota = principal.rota_rastros()
    if rota == "nenhuma":
        return Item(
            "destino de rastros responde",
            False,
            "nenhuma rota configurada — RASTROS_DESTINO está vazia",
            "declare a rota (docs/08 D-08): RASTROS_DESTINO=hospedado com as "
            "três LANGFUSE_*, ou RASTROS_DESTINO=local com a RASTROS_URL",
        )
    detalhe = (
        "rota hospedada (LANGFUSE_* configuradas — não chamadas aqui, para "
        "não gastar cota)"
        if rota == "hospedada"
        else f"{ambiente('RASTROS_URL')} (coletor local)"
    )
    return _sonda_para_item(
        "destino de rastros",
        principal.sonda_rastros,
        detalhe,
        "rota hospedada: preencha LANGFUSE_* no .env; coletor local: `… up -d rastros`",
    )


def verificar_api_e_saude() -> tuple[Item, Item]:
    base = ambiente("API_URL", f"http://localhost:{ambiente('API_PORT', '8000')}")
    try:
        resposta = httpx.get(f"{base}/saude", timeout=10.0)
        resposta.raise_for_status()
        corpo = resposta.json()
    except Exception as erro:  # noqa: BLE001
        falha = Item(
            "API responde na rota de saúde",
            False,
            str(erro).splitlines()[0],
            "suba a API (`… up --build`) e confira a porta em API_PORT",
        )
        return falha, Item(
            "rota de saúde acusa dependência caída",
            False,
            "não conferido — a rota de saúde não respondeu",
        )
    item_api = Item("API responde na rota de saúde", True, f"{base}/saude → {corpo['detalhe']}")
    if not corpo.get("pronto", False):
        # "falhou" e não "diferente de ok": a rota tem três estados, e uma
        # dependência deixada de fora de propósito não é uma dependência caída.
        caidas = [k for k, v in corpo["detalhe"].items() if v == "falhou"]
        item_api = Item(
            "API responde na rota de saúde",
            False,
            f"pronto=false; caídas: {', '.join(caidas)}",
            "veja o detalhe da rota — ela diz qual dependência está fora",
        )
    # Consistência: para cada dependência que a rota diz estar caída, a sonda
    # direta confirma; e nenhuma dependência derrubada pode passar por ok.
    item_honestidade = _conferir_honestidade(corpo)
    return item_api, item_honestidade


def _conferir_honestidade(corpo: dict) -> Item:
    from ams import saude as principal  # import tardio: as sondas são as mesmas da rota

    detalhe = corpo.get("detalhe", {})
    divergencias = []
    for nome, sonda in principal.DEPENDENCIAS.items():
        reportado = detalhe.get(nome)
        try:
            sonda()
            direto_falhou = False
        except Exception:  # noqa: BLE001
            direto_falhou = True
        # A comparação é sobre FALHA, e não sobre o texto: a rota descreve o
        # estado com três palavras ("ok", "falhou", e a da escolha documentada),
        # e o que esta conferência procura é a rota chamar de bom o que a sonda
        # direta reprova, ou o contrário. Comparar texto com texto acusaria
        # divergência onde só há vocabulário mais rico de um lado.
        if reportado is None:
            continue
        if (reportado == "falhou") != direto_falhou:
            estado_direto = "falhou" if direto_falhou else "respondeu"
            divergencias.append(f"{nome}: rota diz \"{reportado}\", sonda direta {estado_direto}")
    if divergencias:
        return Item(
            "rota de saúde acusa dependência caída",
            False,
            "; ".join(divergencias),
            "a rota de saúde deve refletir o estado real — veja as sondas em src/ams/saude.py",
        )
    return Item("rota de saúde acusa dependência caída", True, "rota e sondas diretas concordam")


def _dentro_de_container() -> bool:
    """Verdadeiro quando o programa roda dentro de um container."""
    return Path("/.dockerenv").exists()


def _avisar_lugar_errado() -> None:
    """Explica por que rodar do lado de fora não pode funcionar."""
    print(TITULO)
    print("perfil detectado: completo")
    print("-" * 62)
    print("Este programa está rodando FORA da rede do stack, e no perfil")
    print("completo isso não tem como dar certo: banco, objetos e modelo não")
    print("publicam porta de propósito — eles só existem pelos nomes de")
    print("serviço, dentro da rede do Compose (D4-E2 slide 6). Daqui de fora,")
    print("`banco` não é um endereço.")
    print("")
    # Um comando numa linha só, de propósito: a continuação com barra invertida
    # não vale no terminal padrão do Windows, que é onde a maioria da turma está.
    print("            o que fazer: rode o verificador de dentro da rede, com")
    print("")
    print("            docker compose -f infra/docker-compose.yml"
          " --env-file infra/.env exec api python scripts/verifica_stack.py")
    print("")
    print("No perfil leve não há esse problema: lá os serviços são externos e")
    print("têm endereço público, então o programa roda dos dois lugares.")
    print("-" * 62)
    print("⛔ não foi possível verificar — veja acima onde rodar")


def main() -> int:
    # No perfil completo o verificador precisa enxergar a rede interna. Rodar
    # do lado de fora produziria seis ❌ num stack perfeitamente saudável, e o
    # pior deles mandaria o aluno depurar a rota de saúde, que está certa.
    if _perfil() == "completo" and not _dentro_de_container():
        _avisar_lugar_errado()
        return 2

    itens = [
        verificar_banco(),
        verificar_extensao_vetores(),
        verificar_tabela_documentos(),
        verificar_objetos(),
        verificar_modelo(),
        verificar_automacao(),
        verificar_rastros(),
    ]
    item_api, item_honestidade = verificar_api_e_saude()
    itens.append(item_api)
    itens.append(item_honestidade)

    print(TITULO)
    print(f"perfil detectado: {_perfil()}")
    print("-" * 62)
    falhou = False
    for indice, item in enumerate(itens, start=1):
        if item.neutro:
            marca, situacao = "➖", "aviso"
        elif item.ok:
            marca, situacao = "✅", "ok"
        else:
            marca, situacao = "❌", "crítico"
        linha = f"[{indice:3}] {situacao:8} {item.nome} {marca}"
        if item.detalhe:
            linha += f" — {item.detalhe}"
        print(linha)
        if not item.ok:
            falhou = True
        if item.remedio and (not item.ok or item.neutro):
            print(f"            o que fazer: {item.remedio}")
    print("-" * 62)
    print("❌ há falhas acima" if falhou else "✅ stack de pé, todas as verificações passam")
    return 1 if falhou else 0


if __name__ == "__main__":
    raise SystemExit(main())
