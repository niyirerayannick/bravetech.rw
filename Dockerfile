FROM node:22-alpine AS assets
WORKDIR /build
COPY package.json package-lock.json ./
COPY copy-htmx.js ./
RUN npm ci --no-audit --no-fund
COPY assets ./assets
COPY templates ./templates
COPY static ./static
RUN npm run build
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 appuser
COPY . .
COPY --from=assets /build/static /app/static
RUN chmod +x /app/entrypoint.sh && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["gunicorn","config.wsgi:application","--bind","0.0.0.0:8000","--workers","2","--access-logfile","-","--error-logfile","-"]
