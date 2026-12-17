# The service with its web interface: API on /api, pages on /.
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 HF_HOME=/models HOST=0.0.0.0 PORT=8080 CATO_RAG_WEB_FOLDER=/app/web
WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir ".[service]"

# The image contains the default model, so it starts without internet access.
RUN python -c "from cato_rag.sentence_model import MULTILINGUAL, load_model; load_model(MULTILINGUAL)" \
 && useradd --uid 10001 app && chown -R app /models

COPY --from=web /web/dist ./web
USER 10001
EXPOSE 8080
CMD ["cato-rag-service"]
