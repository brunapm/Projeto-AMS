# Dockerfile — dois estágios, no padrão do D4-E1 slide 27: a imagem completa
# instala, a imagem enxuta executa. O Python 3.12 é o alvo do curso.
#
# O `--prefix=/instalado` do primeiro estágio e o destino `/usr/local` do
# segundo andam juntos, e é aí que mora o erro fácil: o pip instala as
# bibliotecas em /instalado/lib E os programas de linha de comando (o uvicorn,
# por exemplo) em /instalado/bin. Copiar só o site-packages produz uma imagem
# que constrói sem nenhum aviso e morre na subida com
# "exec: uvicorn: executable file not found in $PATH".
FROM python:3.12 AS construcao
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/instalado -r requirements.txt

FROM python:3.12-slim
WORKDIR /app
COPY --from=construcao /instalado /usr/local
COPY src/ ./src/
COPY api/ ./api/
# O verificador viaja na imagem porque, no perfil completo, ele PRECISA rodar
# de dentro da rede: banco, objetos e modelo não publicam porta e só existem
# pelos nomes de serviço. Ver infra/README.md.
COPY scripts/ ./scripts/
ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "api.principal:app", "--host", "0.0.0.0", "--port", "8000"]
