FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libglib2.0-0 \
        libgl1 \
        libsm6 \
        libxext6 \
        libxrender1 \
    && rm -rf /var/lib/apt/lists/*

# 默认只装 Web/推理依赖；需要训练时用 --build-arg INSTALL_TRAINING=1
ARG INSTALL_TRAINING=0
COPY backend/requirements-base.txt backend/requirements-train.txt /tmp/
RUN pip install --upgrade pip \
    && pip install -r /tmp/requirements-base.txt \
    && if [ "$INSTALL_TRAINING" = "1" ]; then \
         pip install -r /tmp/requirements-train.txt; \
       fi

COPY backend /app/backend

EXPOSE 7800

CMD ["uvicorn", "backend.asgi:app", "--host", "0.0.0.0", "--port", "7800"]

