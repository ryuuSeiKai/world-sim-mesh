# TripoSR Local Adapter — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a self-hosted TripoSR Docker sidecar so the photo → voxel → room flow works offline with zero API keys.

**Architecture:** TripoSR runs as a Flask service in a separate container; FastAPI calls it via HTTP through a new `TripoSRAdapter`; the upload UI adds TripoSR as the default provider option.

**Tech Stack:** Flask, PyTorch (CPU), TripoSR (HuggingFace), rembg, Docker Compose, httpx

---

## File Structure

### New files
- `triposr/Dockerfile` — TripoSR container image
- `triposr/app.py` — Flask app: `POST /generate`, `GET /health`
- `triposr/requirements.txt` — Python deps for TripoSR service
- `backend/adapters/triposr.py` — FastAPI adapter calling the sidecar
- `backend/tests/test_triposr_adapter.py` — unit tests for adapter (mocked HTTP)

### Modified files
- `docker-compose.yml` — add `triposr` service, wire `depends_on`
- `backend/adapters/__init__.py` — register `"triposr"` in `get_adapter()`
- `js/upload.js` — add TripoSR as first/default option in provider dropdown

---

## Phase 1: TripoSR Flask Service

### Task 1: Create triposr/requirements.txt

**Files:**
- Create: `triposr/requirements.txt`

- [ ] **Step 1: Create the file**

```
flask==3.0.3
torch==2.3.1
torchvision==0.18.1
rembg==2.0.57
trimesh==4.4.0
numpy==1.26.4
huggingface_hub==0.23.4
einops==0.8.0
omegaconf==2.3.0
transformers==4.41.2
```

- [ ] **Step 2: Commit**

```bash
git add triposr/requirements.txt
git commit -m "feat: add TripoSR service requirements"
```

---

### Task 2: Create triposr/app.py

**Files:**
- Create: `triposr/app.py`

- [ ] **Step 1: Create the Flask app**

```python
# triposr/app.py
import io
import os
import sys
import tempfile

import numpy as np
import torch
import trimesh
from flask import Flask, jsonify, request, send_file
from PIL import Image
from rembg import remove

app = Flask(__name__)

MODEL_CACHE = None


def get_model():
    global MODEL_CACHE
    if MODEL_CACHE is None:
        from tsr.system import TSR
        MODEL_CACHE = TSR.from_pretrained(
            "stabilityai/TripoSR",
            config_name="config.yaml",
            weight_name="model.ckpt",
        )
        MODEL_CACHE.renderer.set_chunk_size(8192)
        MODEL_CACHE.to("cpu")
    return MODEL_CACHE


@app.get("/health")
def health():
    return jsonify({"status": "ok", "model": "TripoSR"})


@app.post("/generate")
def generate():
    if "image" not in request.files:
        return jsonify({"error": "Missing 'image' field"}), 400

    try:
        image_bytes = request.files["image"].read()
        image = Image.open(io.BytesIO(image_bytes)).convert("RGBA")

        # Remove background
        image_no_bg = remove(image)
        image_rgb = Image.new("RGB", image_no_bg.size, (127, 127, 127))
        image_rgb.paste(image_no_bg, mask=image_no_bg.split()[3])

        model = get_model()

        with torch.no_grad():
            scene_codes = model([image_rgb], device="cpu")

        meshes = model.extract_mesh(scene_codes, resolution=64)
        mesh = meshes[0]

        tmp = tempfile.NamedTemporaryFile(suffix=".glb", delete=False)
        mesh.export(tmp.name)
        tmp.close()

        return send_file(tmp.name, mimetype="model/gltf-binary", as_attachment=True, download_name="mesh.glb")

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    # Pre-load model on startup
    get_model()
    app.run(host="0.0.0.0", port=8000)
```

- [ ] **Step 2: Commit**

```bash
git add triposr/app.py
git commit -m "feat: add TripoSR Flask service with health and generate endpoints"
```

---

### Task 3: Create triposr/Dockerfile

**Files:**
- Create: `triposr/Dockerfile`

- [ ] **Step 1: Create the Dockerfile**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install TripoSR from GitHub
RUN pip install --no-cache-dir git+https://github.com/VAST-AI-Research/TripoSR.git

# Pre-download model weights at build time (~1.5GB)
RUN python -c "from huggingface_hub import snapshot_download; snapshot_download('stabilityai/TripoSR')"

COPY app.py .

EXPOSE 8000

ENV PYTORCH_ENABLE_MPS_FALLBACK=1

CMD ["python", "app.py"]
```

- [ ] **Step 2: Commit**

```bash
git add triposr/Dockerfile
git commit -m "feat: add TripoSR Dockerfile with pre-downloaded model weights"
```

---

## Phase 2: FastAPI Adapter

### Task 4: Write failing test for TripoSR adapter

**Files:**
- Create: `backend/tests/test_triposr_adapter.py`

- [ ] **Step 1: Write the failing test**

```python
# backend/tests/test_triposr_adapter.py
import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
async def test_triposr_adapter_returns_glb_path():
    """Adapter posts image to sidecar and returns a .glb temp file path."""
    from backend.adapters.triposr import TripoSRAdapter

    fake_glb = b"glTF" + b"\x00" * 100

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = fake_glb
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        adapter = TripoSRAdapter()
        path = await adapter.image_to_mesh(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)

    assert path.endswith(".glb")
    assert os.path.exists(path)
    os.unlink(path)


@pytest.mark.asyncio
async def test_triposr_adapter_raises_on_server_error():
    """Adapter raises RuntimeError when sidecar returns 500."""
    from backend.adapters.triposr import TripoSRAdapter
    import httpx

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock(
            side_effect=httpx.HTTPStatusError("500", request=MagicMock(), response=MagicMock())
        )
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        adapter = TripoSRAdapter()
        with pytest.raises(httpx.HTTPStatusError):
            await adapter.image_to_mesh(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)
```

- [ ] **Step 2: Install pytest-asyncio if needed**

```bash
pip install pytest-asyncio
```

- [ ] **Step 3: Run test to verify it fails**

```bash
cd /Users/ryuuvu/Volumes/working/space_mesh && python -m pytest backend/tests/test_triposr_adapter.py -v 2>&1 | tail -10
```

Expected: FAIL with `ModuleNotFoundError: No module named 'backend.adapters.triposr'`

- [ ] **Step 4: Commit the test**

```bash
git add backend/tests/test_triposr_adapter.py
git commit -m "test: add failing tests for TripoSR adapter"
```

---

### Task 5: Implement backend/adapters/triposr.py

**Files:**
- Create: `backend/adapters/triposr.py`

- [ ] **Step 1: Create the adapter**

```python
# backend/adapters/triposr.py
import os
import tempfile

import httpx

from backend.adapters.base import MeshAdapter

TRIPOSR_URL = os.environ.get("TRIPOSR_URL", "http://triposr:8000")


class TripoSRAdapter(MeshAdapter):
    async def image_to_mesh(self, image_bytes: bytes) -> str:
        async with httpx.AsyncClient(timeout=180) as client:
            resp = await client.post(
                f"{TRIPOSR_URL}/generate",
                files={"image": ("image.png", image_bytes, "image/png")},
            )
            resp.raise_for_status()

            tmp = tempfile.NamedTemporaryFile(suffix=".glb", delete=False)
            tmp.write(resp.content)
            tmp.close()
            return tmp.name
```

- [ ] **Step 2: Run tests to verify they pass**

```bash
cd /Users/ryuuvu/Volumes/working/space_mesh && python -m pytest backend/tests/test_triposr_adapter.py -v
```

Expected: 2/2 PASS

- [ ] **Step 3: Commit**

```bash
git add backend/adapters/triposr.py
git commit -m "feat: add TripoSRAdapter calling local sidecar"
```

---

### Task 6: Register TripoSR in adapter factory

**Files:**
- Modify: `backend/adapters/__init__.py`

- [ ] **Step 1: Read the file first**

Read `backend/adapters/__init__.py` to confirm current content.

- [ ] **Step 2: Update the factory**

Replace the entire file with:

```python
from backend.adapters.tripo3d import Tripo3DAdapter
from backend.adapters.meshy import MeshyAdapter
from backend.adapters.triposr import TripoSRAdapter


def get_adapter(provider: str):
    if provider == "tripo3d":
        return Tripo3DAdapter()
    elif provider == "meshy":
        return MeshyAdapter()
    elif provider == "triposr":
        return TripoSRAdapter()
    else:
        raise ValueError(f"Unknown provider: {provider}. Use 'tripo3d', 'meshy', or 'triposr'.")
```

- [ ] **Step 3: Run all backend tests to confirm nothing broke**

```bash
cd /Users/ryuuvu/Volumes/working/space_mesh && python -m pytest backend/tests/test_job_store.py backend/tests/test_voxelizer.py backend/tests/test_triposr_adapter.py -v
```

Expected: 9/9 PASS

- [ ] **Step 4: Commit**

```bash
git add backend/adapters/__init__.py
git commit -m "feat: register TripoSR provider in adapter factory"
```

---

## Phase 3: Docker + UI Wiring

### Task 7: Update docker-compose.yml

**Files:**
- Modify: `docker-compose.yml`

- [ ] **Step 1: Read the file first**

Read `docker-compose.yml` to confirm current content.

- [ ] **Step 2: Replace with updated compose**

```yaml
services:
  triposr:
    build:
      context: .
      dockerfile: triposr/Dockerfile
    ports:
      - "8000:8000"
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 30s

  api:
    build:
      context: .
      dockerfile: backend/Dockerfile
    ports:
      - "8080:8080"
    environment:
      - TRIPO3D_API_KEY=${TRIPO3D_API_KEY:-}
      - MESHY_API_KEY=${MESHY_API_KEY:-}
      - TRIPOSR_URL=http://triposr:8000
    volumes:
      - mesh-tmp:/tmp/meshes
    depends_on:
      triposr:
        condition: service_healthy
    restart: unless-stopped

volumes:
  mesh-tmp:
```

- [ ] **Step 3: Commit**

```bash
git add docker-compose.yml
git commit -m "feat: add TripoSR sidecar service to docker-compose"
```

---

### Task 8: Update upload.js to add TripoSR option

**Files:**
- Modify: `js/upload.js`

- [ ] **Step 1: Read the file first**

Read `js/upload.js` and find the `<select id="upload-provider">` block inside the modal HTML string.

- [ ] **Step 2: Replace the provider select options**

Find this section in the modal innerHTML:
```html
<select id="upload-provider" style="width:100%; padding:8px; border-radius:6px; background:#1e293b; border:1px solid rgba(255,255,255,0.1); color:#f8fafc;">
  <option value="tripo3d">Tripo3D</option>
  <option value="meshy">Meshy</option>
</select>
```

Replace with:
```html
<select id="upload-provider" style="width:100%; padding:8px; border-radius:6px; background:#1e293b; border:1px solid rgba(255,255,255,0.1); color:#f8fafc;">
  <option value="triposr">TripoSR (local)</option>
  <option value="tripo3d">Tripo3D (cloud)</option>
  <option value="meshy">Meshy (cloud)</option>
</select>
```

- [ ] **Step 3: Commit**

```bash
git add js/upload.js
git commit -m "feat: add TripoSR as default provider in upload modal"
```

---

## Phase 4: End-to-End Verification

### Task 9: Build and smoke-test Docker

**Files:** none (verification only)

- [ ] **Step 1: Build Docker images**

```bash
cd /Users/ryuuvu/Volumes/working/space_mesh
docker compose build
```

Expected: both `triposr` and `api` images build successfully. First build takes ~10-15 minutes (downloads PyTorch + model weights).

- [ ] **Step 2: Start services**

```bash
docker compose up -d
```

- [ ] **Step 3: Wait for TripoSR to be healthy**

```bash
docker compose ps
```

Wait until `triposr` shows `healthy` (up to 30s after start).

- [ ] **Step 4: Smoke-test TripoSR health**

```bash
curl http://localhost:8000/health
```

Expected: `{"model":"TripoSR","status":"ok"}`

- [ ] **Step 5: Smoke-test FastAPI health**

```bash
curl http://localhost:8080/api/health
```

Expected: `{"status":"ok","providers":["tripo3d","meshy"]}`

- [ ] **Step 6: Test generate endpoint with a real PNG**

```bash
curl -X POST http://localhost:8000/generate \
  -F "image=@/path/to/any/photo.jpg" \
  -o /tmp/test_mesh.glb
file /tmp/test_mesh.glb
```

Expected: `test_mesh.glb: data` (binary GLB file, starts with `glTF`)

- [ ] **Step 7: Commit final state**

```bash
git add .
git commit -m "chore: verify TripoSR end-to-end flow working"
```

---

## Summary

| Phase | Tasks | What's demoable after |
|-------|-------|----------------------|
| 1: TripoSR Service | Tasks 1-3 | TripoSR Docker container builds, `/generate` returns `.glb` |
| 2: FastAPI Adapter | Tasks 4-6 | `provider=triposr` routes through adapter, all unit tests pass |
| 3: Docker + UI | Tasks 7-8 | `docker compose up` starts both services, Upload modal shows TripoSR as default |
| 4: E2E | Task 9 | Full photo → GLB → voxel → room flow works offline |
