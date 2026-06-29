# TripoSR Local Adapter — Design Spec

**Date:** 2026-06-28

## Goal

Add a self-hosted TripoSR sidecar container so the full photo → voxel → room flow works offline with zero API keys.

## Architecture

```
Browser → FastAPI (:8080) → TripoSRAdapter → TripoSR service (:8000/generate)
                ↓                                        ↓
           voxelizer.py                          returns .glb bytes
                ↓
          voxel JSON → room
```

Two Docker containers in `docker-compose.yml`:
- **`triposr`** — Flask app wrapping TripoSR, exposes `POST /generate`, returns `.glb` bytes
- **`api`** — existing FastAPI server, gains a `TripoSRAdapter` and `depends_on: triposr`

## Components

### 1. `triposr/` directory (new)

| File | Responsibility |
|------|---------------|
| `triposr/Dockerfile` | python:3.11-slim + PyTorch (CPU/MPS) + TripoSR from GitHub |
| `triposr/app.py` | Flask app: `POST /generate` receives image, runs TripoSR, returns `.glb` |
| `triposr/requirements.txt` | flask, torch, rembg, trimesh, huggingface_hub |

### 2. `backend/adapters/triposr.py` (new)

Implements `MeshAdapter.image_to_mesh(image_bytes) -> str`:
- POST image to `http://triposr:8000/generate` (or `http://localhost:8000` for local dev)
- Stream response `.glb` to temp file
- Return temp file path
- Timeout: 180s (M1 can take ~60s)

### 3. `backend/adapters/__init__.py` (modify)

Add `"triposr"` case to `get_adapter()` factory.

### 4. `docker-compose.yml` (modify)

Add `triposr` service, wire `api` to `depends_on: [triposr]`, shared `mesh-tmp` volume.

### 5. `js/upload.js` (modify)

Add `<option value="triposr">TripoSR (local)</option>` as first option in provider dropdown — default choice.

## TripoSR Flask App Detail

`POST /generate`:
- Accepts: `multipart/form-data`, field `image` (PNG or JPEG bytes)
- Runs: `rembg` background removal → TripoSR inference (chunk-size 8192, fast mode) → export `.glb`
- Returns: raw `.glb` bytes, `Content-Type: model/gltf-binary`
- Error: HTTP 500 + JSON `{"error": "...message..."}`

`GET /health`:
- Returns: `{"status": "ok", "model": "TripoSR"}`
- Used by `api` container healthcheck

## Docker / Mac M1 Notes

- PyTorch on Mac M1 in Docker runs on CPU (MPS not available inside Docker Linux containers) — ~60s/image
- Model weights (~1.5GB) downloaded from HuggingFace at build time via `huggingface_hub`
- `PYTORCH_ENABLE_MPS_FALLBACK=1` set but will fall back to CPU inside Docker

## What Doesn't Change

- Job store, polling, voxelizer pipeline — unchanged
- Tripo3D and Meshy adapters — unchanged, still available
- Frontend picker bar — unchanged
- All existing tests — unchanged
