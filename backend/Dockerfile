FROM python:3.12-slim

# Debian's stockfish installs to /usr/games, which isn't on PATH for non-login shells
RUN apt-get update \
    && apt-get install -y --no-install-recommends stockfish \
    && rm -rf /var/lib/apt/lists/* \
    && ln -s /usr/games/stockfish /usr/local/bin/stockfish

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

ENV DB_PATH=/data/chessanalyst.db \
    STOCKFISH_PATH=/usr/local/bin/stockfish

VOLUME /data
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
