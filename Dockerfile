FROM python:3.14-slim

LABEL org.opencontainers.image.title="sms-etl" \
      org.opencontainers.image.description="Analyzing 'spam' and 'ham' SMS messages" \
      org.opencontainers.image.source="https://github.com/gaayathrimathuria/sms-etl"

COPY --from=ghcr.io/astral-sh/uv:0.12.18 /uv /bin/uv

WORKDIR /sms_etl

COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-install-project --no-cache

COPY src/ ./src/

COPY data/ ./data/

COPY tests/ ./tests/

ENV PATH="/sms_etl/.venv/bin:$PATH" \
    PYTHONPATH="/sms_etl/src"

RUN useradd --create-home app

#create output directory and give ownership to app user so it runs without a mount. a mounted volume overrides this directory
RUN mkdir output && chown app output

USER app

ENTRYPOINT ["python", "-m", "sms_etl.pipeline"]

CMD ["data/sms_sample.tsv"]