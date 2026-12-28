FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
        ffmpeg \
        fontconfig \
        fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /app/cache/assets /app/cache/renders

COPY media-service/pyproject.toml media-service/.python-version media-service/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY proto/ ./proto/
COPY media-service/assets/ ./assets/
COPY media-service/src/ ./src/

RUN uv run python -m grpc_tools.protoc \
        -I ./proto \
        --python_out=./src/media_service/presentation/generated \
        --pyi_out=./src/media_service/presentation/generated \
        --grpc_python_out=./src/media_service/presentation/generated \
        ./proto/media_service.proto \
    && sed -i 's/^import media_service_pb2 as /from . import media_service_pb2 as /' \
        ./src/media_service/presentation/generated/media_service_pb2_grpc.py

RUN uv sync --frozen --no-dev

EXPOSE 50051

CMD ["uv", "run", "--no-dev", "media-service"]
