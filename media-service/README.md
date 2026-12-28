# Task 6 Media Service (Python + uv + gRPC)

Dedicated media service that:
- Reads `media-catalog.json`, clips, and audio tracks from S3-compatible storage (RustFS locally, any S3 in prod) with local disk caching.
- Exposes a gRPC API defined in `../proto/media_service.proto` for the `.NET 10` gateway (`Task6.Api`).
- Renders cinematic trailers (`ffmpeg`) and posters/title overlays (`Pillow`).

## Local Setup

```powershell
cd media-service
uv sync
.\scripts\gen_proto.ps1
uv run media-service
```

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `MEDIA_GRPC_PORT` | `50051` | gRPC listen port |
| `MEDIA_CACHE_PATH` | `./cache` | Local cache directory for downloaded assets and rendered outputs |
| `MEDIA_CATALOG_KEY` | `media-catalog.json` | S3 object key for the catalog JSON |
| `MEDIA_S3_SERVICE_URL` | `http://localhost:9000` | S3/RustFS endpoint URL |
| `MEDIA_S3_BUCKET` | `task6-media` | S3 bucket name |
| `MEDIA_S3_ACCESS_KEY` | `rustfsadmin` | S3 access key |
| `MEDIA_S3_SECRET_KEY` | `rustfsadmin` | S3 secret key |
| `MEDIA_S3_FORCE_PATH_STYLE` | `true` | Path-style addressing for S3-compatible endpoints |
