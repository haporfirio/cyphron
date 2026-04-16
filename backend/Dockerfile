FROM python:3.14-slim

WORKDIR /app
ENV PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium

COPY . .

RUN sed -i 's/\r$//' entrypoint.sh \
    && mkdir -p /app/data /app/reports \
    && chmod +x entrypoint.sh \
    && addgroup --system cyphron \
    && adduser --system --ingroup cyphron cyphron \
    && chown -R cyphron:cyphron /app

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

USER cyphron

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]
