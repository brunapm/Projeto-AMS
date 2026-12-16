# A imagem do meu projeto — Laboratório 01 (D4-E1, slides 32 e 33).
#
# A estrutura abaixo é a do slide 27 (construção em dois estágios). As linhas
# marcadas com ┌ PREENCHER ┐ são as que faltam; nada mais muda.
#
# Duas regras antes de começar:
#   1. O arquivo de exclusões (.dockerignore) se escreve ANTES da primeira
#      construção (slide 32, item 3).
#   2. Complete os dois blocos do primeiro estágio na ordem em que eles estão —
#      a ordem é parte do exercício, e a folha de observação pede a conta.

# ┌ PREENCHER 1 ┐ A imagem base do estágio de construção, com o nome dele
# (a que o pacote de abertura mandou baixar na véspera):
FROM ???

WORKDIR /app

# ┌ PREENCHER 2 ┐ DUAS linhas, nesta ordem: copiar o arquivo de dependências
# e, numa instrução RUN só, criar a pasta /instalado e instalar as dependências
# nela com --prefix=/instalado (crie a pasta MESMO se o arquivo estiver vazio):
??? ???
??? ???

# ┌ PREENCHER 3 ┐ A imagem base do estágio final (a enxuta):
FROM ???

WORKDIR /app

# Este COPY já está pronto — ele traz as bibliotecas E os programas de linha
# de comando que o pip instalou no primeiro estágio:
COPY --from=construcao /instalado /usr/local

# ┌ PREENCHER 4 ┐ Copiar o seu código (uma linha):
???

# ┌ PREENCHER 5 ┐ Dizer ao Python onde o seu código está (o WORKDIR é /app,
# o código está em /app/src — uma linha ENV):
???

# ┌ PREENCHER 6 ┐ O comando que executa a demonstração do módulo — a que
# imprime a linha começando com "resultado:" (veja o enunciado, seção 0):
CMD ???
