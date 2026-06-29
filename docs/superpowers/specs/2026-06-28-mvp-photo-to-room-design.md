# Design Specification: Space Mesh MVP — Photo-to-Room Flow

The MVP delivers an end-to-end user journey: upload a photo → AI generates a 3D mesh → server voxelizes it → user places the item in an isometric room (unlimited items) → exports a PNG screenshot or 360° animated GIF.

---

## 1. Architecture

```
┌─────────────────────────────────────────────────┐
│  Browser (Three.js SPA)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ Room     │  │ Item     │  │ Export       │  │
│  │ Engine   │  │ Manager  │  │ (PNG + GIF)  │  │
│  └──────────┘  └──────────┘  └──────────────┘  │
│        │              ▲                          │
│        │              │ voxel JSON               │
│        │       ┌──────┴──────┐                   │
│        │       │ Upload Flow │                   │
│        │       └──────┬──────┘                   │
└────────┼──────────────┼─────────────────────────┘
         │              │ POST /api/voxelize
         │              ▼
┌────────┼──────────────────────────────────────┐
│  Docker Container (FastAPI)                    │
│  ┌──────────┐  ┌───────────┐  ┌───────────┐  │
│  │ API      │  │ AI Adapter│  │ Voxelizer │  │
│  │ Router   │──│ (Tripo3D/ │──│ (trimesh) │  │
│  │          │  │  Meshy)   │  │           │  │
│  └──────────┘  └───────────┘  └───────────┘  │
└───────────────────────────────────────────────┘
```

Four layers, built independently:
1. Multi-item engine — manage N items with selection, per-item collision
2. FastAPI server in Docker — AI adapter + voxelizer pipeline
3. Export system — PNG screenshot + animated GIF (360° orbit)
4. Upload UI — connects browser to server, loading states, error handling

---

## 2. Multi-Item Engine

### Current State
Single `voxelItem` variable, one item at a time.

### New Design

- **Items array** — `items[]` holds all placed voxel groups, each with its own position, rotation state, gridUnits, and unique ID.
- **Selection** — click an item to select it (green wireframe highlight). Click empty floor to deselect. Only the selected item is draggable.
- **Adding items** — clicking an item in the bottom picker adds a new instance to the room at the first available position (auto-placed to avoid collision).
- **Deleting items** — press `Delete`/`Backspace` key while an item is selected to remove it.
- **Collision** — each item's footprint is treated as an obstacle for all other items. The existing AABB sliding logic generalizes: when dragging item X, collide against room bounds + all other items' footprints + static obstacles.
- **Rotation** — the Rotate button applies to the currently selected item only.

### Data Structure Per Item
```javascript
{
  id: string,          // unique identifier (crypto.randomUUID)
  name: string,        // display name from voxel JSON
  mesh: THREE.Group,   // the voxel InstancedMesh group in the scene
  position: { x, z },  // grid position (top-left corner of footprint)
  gridUnits: { w, d }, // current footprint size (swaps on rotation)
  originalW: number,
  originalD: number,
  rotationState: 0-3   // 0°, 90°, 180°, 270°
}
```

---

## 3. FastAPI Server (Docker)

### API Contract

```
POST /api/voxelize
Content-Type: multipart/form-data
Body: { image: File, provider: "tripo3d" | "meshy", resolution: int (default 16) }
Response 202: { job_id: "uuid" }

GET /api/jobs/{job_id}
Response 200: {
  status: "pending" | "processing" | "done" | "failed",
  result: VoxelJSON | null,
  error: string | null
}

GET /api/health
Response 200: { "status": "ok", "providers": ["tripo3d", "meshy"] }
```

Async job-based because AI mesh generation takes 30-120 seconds.

### Voxel JSON Schema (server output must match this)
```json
{
  "name": "string",
  "resolution": 16,
  "boundingBox": { "width": 16, "height": 16, "depth": 16 },
  "gridUnits": { "w": 2, "d": 2 },
  "category": "string",
  "voxels": [{ "x": 0, "y": 0, "z": 0, "color": "#hex" }]
}
```

### Internal Pipeline

1. **API Router** — validates input, creates job, returns job_id
2. **AI Adapter** — abstract interface with `Tripo3DAdapter` and `MeshyAdapter` implementations. Each calls the respective API (image → mesh URL), polls until mesh is ready, downloads `.glb`
3. **Voxelizer** — takes the downloaded `.glb`, runs existing `voxelizer.py` logic, outputs voxel JSON
4. **Job Queue** — simple in-memory dict for MVP (job_id → status/result). No Redis/Celery needed yet.

### Docker Setup

```dockerfile
# Dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
```

Dependencies: fastapi, uvicorn, trimesh, numpy, httpx, python-multipart

`docker-compose.yml` exposes port 8080 and mounts a volume for temporary mesh files.

---

## 4. Export System

### PNG Screenshot
- Capture `renderer.domElement` via `canvas.toDataURL("image/png")`
- Hide UI overlays (dashboard, picker) during capture, restore after
- Trigger download as `space-mesh-{timestamp}.png`

### 360° Animated GIF
- Orbit the camera 360° around the scene center in 36 frames (10° per frame)
- For each frame: rotate camera position around Y axis, render, capture canvas as image data
- Encode all frames into a GIF using a client-side library (gifenc or gif.js)
- Show a progress indicator during generation ("Rendering 12/36...")
- Output: downloadable `.gif` file, ~500x500px resolution

### Camera Orbit Logic
```javascript
for (let i = 0; i < 36; i++) {
  const angle = i * (2 * Math.PI / 36);
  camera.position.x = center.x + radius * Math.cos(angle);
  camera.position.z = center.z + radius * Math.sin(angle);
  camera.position.y = fixedHeight;
  camera.lookAt(center);
  renderer.render(scene, camera);
  // capture frame
}
```

### UI
Two buttons in the dashboard:
- "📸 Screenshot" — instant PNG download
- "🎬 360° GIF" — shows progress overlay while rendering

---

## 5. Upload UI & Integration

### Upload Flow

1. User clicks "➕ Upload Photo" button (in the bottom item picker bar)
2. File input opens — accepts `image/png, image/jpeg`
3. On file select: show a modal with image preview + provider selector (Tripo3D / Meshy) + "Voxelize" button
4. On submit: `POST /api/voxelize` with the image + chosen provider
5. Modal switches to loading state — polls `GET /api/jobs/{id}` every 3 seconds
6. On success: close modal, add new voxel item to room at first available position, auto-select it
7. On failure: show error message in modal with retry button

### Error States
- Network error → "Server unreachable. Is the Docker container running?"
- AI API error → "Mesh generation failed: {provider error message}. Try a different photo."
- Timeout (>3 min) → "Generation is taking too long. Try a simpler image."

### Server URL Config
- Default: `http://localhost:8080` for local dev
- Configurable via a `CONFIG.apiUrl` constant at the top of the script

---

## 6. Build Order

| Phase | Layer | Demoable after? |
|-------|-------|-----------------|
| 1 | Multi-item engine | Yes — room editor with pre-made items |
| 2 | Export system | Yes — full editor with screenshot + GIF |
| 3 | FastAPI server + Docker | Backend testable via curl |
| 4 | Upload UI integration | Full MVP complete |

---

## 7. Out of Scope (Not in MVP)

- No user accounts / auth
- No payment / billing
- No item library persistence (items live in browser session only)
- No share links (download only)
- No room templates (single configurable room)
- No undo/redo
- No real-time collaboration
