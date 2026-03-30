FROM python:3.14-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium

COPY . .

RUN mkdir -p /app/data /app/reports \
    && chmod +x entrypoint.sh \
    && addgroup --system cyphron \
    && adduser --system --ingroup cyphron cyphron \
    && chown -R cyphron:cyphron /app

USER cyphron

EXPOSE 8000

CMD ["./entrypoint.sh"]
