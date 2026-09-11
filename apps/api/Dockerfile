FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    libglib2.0-0 \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml ./
RUN uv pip install --system \
    "fastapi>=0.115.0" \
    "uvicorn[standard]>=0.34.0" \
    "sqlalchemy>=2.0.36" \
    "psycopg[binary]>=3.2.0" \
    "alembic>=1.14.0" \
    "pydantic-settings>=2.7.0" \
    "redis>=5.2.0" \
    "celery>=5.4.0" \
    "email-validator>=2.2.0" \
    "python-multipart>=0.0.20" \
    "httpx>=0.28.0" \
    "boto3>=1.35.0" \
    "qdrant-client>=1.12.0" \
    "pwdlib[argon2]>=0.2.1" \
    "python-jose[cryptography]>=3.3.0" \
    "pillow>=11.0.0" \
    "insightface>=0.7.3" \
    "onnxruntime>=1.16.0,<1.20.0" \
    "opencv-python-headless>=4.10.0" \
    "pytest>=8.3.0"

COPY . .

RUN chmod +x /app/scripts/entrypoint.sh

ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1
ENV INSIGHTFACE_HOME=/app/.insightface

EXPOSE 8000

ENTRYPOINT ["/app/scripts/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
