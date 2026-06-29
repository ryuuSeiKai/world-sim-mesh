# Space Mesh

**AI-powered isometric voxel room editor.** Take a photo → turn it into 3D voxel furniture → place it in a room. No 3D modeling skills needed.

![A screenshot of the Space Mesh editor — isometric room with placed voxel furniture](screen.png)

---

## What is Space Mesh?

Space Mesh is a full-stack web app that lets anyone design isometric voxel rooms. It combines:

- A **Three.js isometric scene** with grid-snapping, collision detection, rotation, and drag-and-drop
- An **AI pipeline** that turns a 2D photo into a 3D voxel object — no modeling required
- **Multiple AI backends** — local (TripoSR via PyTorch) or cloud (Tripo3D, Meshy) — plugging into the same pipeline
- **Export tools** — screenshots and 360° spinning GIFs of your room
- A **freemium business model** with file uploads, affiliate product links, and a B2B embed API on the roadmap

---

## Quick Start (Development)

```bash
# Clone and start with Docker
git clone <repo-url> && cd world-sim-mesh
docker compose -f docker-compose.yml -f docker-compose.override.yml up --build
```

| Service | URL | Notes |
|---------|-----|-------|
| Frontend (Vite) | http://localhost:9876 | Proxies `/api` to backend |
| API (FastAPI) | http://localhost:8080 | `/api/health`, `/api/voxelize` |
| TripoSR (AI) | http://localhost:8000 | PyTorch model on CPU |

### Without Docker

```bash
# Backend
cd backend && pip install -r requirements.txt
uvicorn main:app --reload --port 8080

# Frontend
npm install && npx vite --port 9876
```

---

## Core Idea

Space Mesh turns **spatial imagination into tangible 3D scenes** — no CAD, no modeling, no steep learning curve.

1. **Pick a room** — set dimensions, toggle obstacles (pillars, partitions)
2. **Place furniture** — browse a library of hand-crafted voxel items, then drag them around with real-time collision detection
3. **Upload a photo** — snap a picture of a real object. The AI pipeline converts it to a 3D mesh, voxelizes it, and places it in your room
4. **Export** — screenshot (free, watermarked) or 360° GIF (premium)

The magic is in step 3: an end-to-end pipeline from 2D image → 3D mesh (via TripoSR/Tripo3D/Meshy) → voxel grid (via trimesh) → in-browser render (via Three.js InstancedMesh).

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Browser (Three.js)                      │
│  ┌─────────┐  ┌──────────┐  ┌─────────┐  ┌──────────────┐  │
│  │ Isometric│  │ Item     │  │ Collision│  │ Export       │  │
│  │ Scene    │  │ Manager  │  │ System   │  │ GIF/Screenshot│  │
│  └────┬────┘  └────┬─────┘  └────┬─────┘  └──────────────┘  │
│       └────────────┴─────────────┘                           │
│                        │  POST /api/voxelize                 │
│                        │  GET  /api/jobs/{id}                │
└────────────────────────┼─────────────────────────────────────┘
                         │
┌────────────────────────┼─────────────────────────────────────┐
│              Backend (FastAPI · port 8080)                    │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Job Store    Pipeline: Adapter → Voxelizer → Response   │  │
│  │  (in-memory)  ┌────────┐  ┌──────────┐  ┌───────────┐  │  │
│  │               │TripoSR │  │Voxelizer │  │  Item     │  │  │
│  │               │Tripo3D │→ │trimesh   │→ │  JSON     │  │  │
│  │               │Meshy   │  │128³      │  │  with     │  │  │
│  │               └────┬───┘  └──────────┘  │  colors   │  │  │
│  └────────────────────┼────────────────────└───────────┘  │  │
└───────────────────────┼────────────────────────────────────────┘
                        │
┌───────────────────────┼────────────────────────────────────────┐
│           ┌───────────┴───────────┐                            │
│           │ TripoSR Sidecar        │                            │
│           │ (Flask · port 8000)    │                            │
│           │                        │                            │
│           │ Image → rembg BgRem    │                            │
│           │ → TripoSR model        │                            │
│           │ → Marching Cubes 64³   │                            │
│           │ → .glb file            │                            │
│           └────────────────────────┘                            │
│                                                                  │
│           Or cloud APIs: Tripo3D · Meshy                        │
└──────────────────────────────────────────────────────────────────┘
```

### Frontend (Three.js + Vite)

| Module | File | What it does |
|--------|------|-------------|
| Scene | `index.html` | Isometric room shell, walls, railings, neon trim |
| Item Manager | `js/item-manager.js` | Add/remove/select items with UUIDs and grid dimensions |
| Collision | `index.html` (inline) | AABB detection, sliding, spiral fallback |
| Export | `js/exporter.js` | PNG screenshots + 360° GIF via `gifenc` (36 frames) |
| Upload | `js/upload.js` | Photo upload modal with AI provider picker + polling |

### Backend (FastAPI)

| Module | File | What it does |
|--------|------|-------------|
| API | `backend/main.py` | Three endpoints: health, voxelize (async), job poll |
| Voxelizer | `backend/voxelizer.py` | Loads .glb with trimesh → normalizes → voxelizes → vertex-color extraction |
| Job Store | `backend/job_store.py` | In-memory job state machine (pending → processing → done/failed) |

### AI Adapters (Pluggable Architecture)

Each adapter implements `image_to_mesh(image_bytes) -> .glb file path`:

| Adapter | File | Backend | Key |
|---------|------|---------|-----|
| TripoSR | `backend/adapters/triposr.py` | Local PyTorch sidecar | None |
| Tripo3D | `backend/adapters/tripo3d.py` | cloud API | `TRIPO3D_API_KEY` |
| Meshy | `backend/adapters/meshy.py` | cloud API v2 | `MESHY_API_KEY` |

The factory in `backend/adapters/__init__.py` dispatches by provider name.

### TripoSR Sidecar (Flask + PyTorch)

| Module | File | What it does |
|--------|------|-------------|
| App | `triposr/app.py` | Flask server, loads model from HuggingFace once, inference on CPU |
| Shim | `triposr/torchmcubes_shim.py` | Pure-Python marching cubes via scikit-image (no CUDA needed) |

---

## Item Library

Six hand-crafted voxel furniture items live in `assets/items/`:

| Item | Grid Size | Voxel Detail |
|------|-----------|-------------|
| Office Chair | 2×2 | 8³ resolution, blue seat |
| Work Desk | 4×2 | 8³ wooden surface |
| Bookshelf | 3×1 | 8³ with books |
| Floor Lamp | 1×1 | 16³ tall |
| Sofa | 4×2 | 8³ cushioned |
| Coffee Table | 2×2 | 8³ low |

Each item is a JSON file with `{x, y, z, color}` voxel coordinates rendered as Three.js `InstancedMesh` — one draw call per item regardless of voxel count.

---

## The AI Pipeline (Photo → Voxel)

```
Upload Photo → AI Adapter (image_to_mesh) → .glb file → Voxelizer
→ {x, y, z, hex_color}[] → Three.js InstancedMesh → In room
```

This lets anyone bring their own objects into the room. Snap a picture of a lamp, a chair, or anything else — the AI extracts shape, color, and structure.

---

## Roadmap

| Phase | Focus | Status |
|-------|-------|--------|
| **1** | Core Engine — multi-item, camera, collision | ✅ Mostly done |
| **2** | AI Pipeline — photo→mesh, voxelization | ✅ Done (3 backends) |
| **3** | Export & Revenue — GIF, accounts, subscriptions | 🚧 In progress |
| **4** | E-commerce — affiliate links, in-scene shopping | 📋 Planned |
| **5** | Scale — macro environments, B2B API, collab | 🔭 Future |

Full details: [docs/product-roadmap.md](docs/product-roadmap.md)

---

## Business Model

- **Free tier** — basic room editor, 3 items max, watermarked screenshots
- **Pro tier** — $9.99/mo, AI photo→voxel conversion, unlimited items, HD GIF export, no watermark
- **Future** — affiliate commissions (3–10%) on furniture products, B2B API ($49–499/mo per client)

---

## Tech Stack

| Layer | Tech |
|-------|------|
| 3D Engine | Three.js v0.185 (orthographic isometric camera) |
| Frontend | Vanilla JS + Vite |
| Backend | FastAPI + uvicorn |
| AI (local) | TripoSR (PyTorch) via Flask sidecar |
| AI (cloud) | Tripo3D API, Meshy API v2 |
| Voxelization | trimesh + numpy + scipy |
| Container | Docker Compose (3 services) |
| License | Apache 2.0 |

---

## Development

### Project Structure

```
world-sim-mesh/
├── assets/items/          # Voxel furniture library (JSON)
├── backend/
│   ├── adapters/          # AI provider adapters (TripoSR, Tripo3D, Meshy)
│   ├── tests/             # Backend test suite
│   ├── main.py            # FastAPI app
│   ├── voxelizer.py       # Mesh → voxel grid
│   └── job_store.py       # Job state machine
├── docs/
│   └── product-roadmap.md # Full product plan
├── js/
│   ├── item-manager.js    # Item state management
│   ├── exporter.js        # GIF + screenshot export
│   └── upload.js          # AI upload UI
├── triposr/
│   ├── app.py             # Flask TripoSR sidecar
│   ├── torchmcubes_shim.py
│   └── Dockerfile
├── web/
│   ├── Dockerfile         # Nginx production server
│   └── nginx.conf
├── docker-compose.yml     # Production orchestration
├── docker-compose.override.yml  # Dev overrides
├── index.html             # Main SPA
├── vite.config.js
└── package.json
```

### Running Tests

```bash
cd backend && python -m pytest
```

### Configuration

Set via environment variables in `docker-compose.yml`:

- `TRIPO3D_API_KEY` — for Tripo3D cloud adapter
- `MESHY_API_KEY` — for Meshy cloud adapter
