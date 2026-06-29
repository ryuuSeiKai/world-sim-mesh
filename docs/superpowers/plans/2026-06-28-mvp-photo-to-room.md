# Space Mesh MVP — Photo-to-Room Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver end-to-end photo → voxel → place → export flow as a static HTML + Docker FastAPI app.

**Architecture:** Four independent layers built sequentially: (1) multi-item engine in the browser, (2) PNG + GIF export, (3) FastAPI voxelization server in Docker, (4) upload UI connecting browser to server.

**Tech Stack:** Three.js (browser), FastAPI + trimesh + httpx (server), Docker, gifenc (GIF encoding)

---

## File Structure

### Frontend (browser)
- Modify: `index.html` — refactor inline `<script>` to support multi-item, export, upload UI
- Create: `js/item-manager.js` — items array, selection, add/remove, collision generalization
- Create: `js/exporter.js` — PNG screenshot + 360° GIF generation
- Create: `js/upload.js` — upload modal, API calls, polling

### Backend (Docker)
- Create: `backend/main.py` — FastAPI app, routes, CORS
- Create: `backend/job_store.py` — in-memory job queue
- Create: `backend/adapters/base.py` — abstract AI adapter interface
- Create: `backend/adapters/tripo3d.py` — Tripo3D API implementation
- Create: `backend/adapters/meshy.py` — Meshy API implementation
- Create: `backend/voxelizer.py` — voxelization logic (extracted from root `voxelizer.py`)
- Create: `backend/requirements.txt` — Python dependencies
- Create: `backend/Dockerfile`
- Create: `docker-compose.yml`

### Tests
- Create: `backend/tests/test_voxelizer.py` — unit tests for voxelization
- Create: `backend/tests/test_job_store.py` — unit tests for job queue
- Create: `backend/tests/test_api.py` — integration tests for API endpoints

---

## Phase 1: Multi-Item Engine

### Task 1: Create item-manager.js module

**Files:**
- Create: `js/item-manager.js`

- [ ] **Step 1: Create the js/ directory and item-manager module**

```javascript
// js/item-manager.js
export class ItemManager {
  constructor(scene) {
    this.scene = scene;
    this.items = [];
    this.selectedId = null;
  }

  add(voxelData, position) {
    const id = crypto.randomUUID();
    const item = {
      id,
      name: voxelData.name,
      mesh: null,
      position: { x: position.x, z: position.z },
      gridUnits: { w: voxelData.gridUnits.w, d: voxelData.gridUnits.d },
      originalW: voxelData.gridUnits.w,
      originalD: voxelData.gridUnits.d,
      rotationState: 0
    };
    this.items.push(item);
    return item;
  }

  remove(id) {
    const idx = this.items.findIndex(i => i.id === id);
    if (idx === -1) return;
    const item = this.items[idx];
    if (item.mesh) this.scene.remove(item.mesh);
    this.items.splice(idx, 1);
    if (this.selectedId === id) this.selectedId = null;
  }

  select(id) {
    this.selectedId = id;
  }

  deselect() {
    this.selectedId = null;
  }

  getSelected() {
    return this.items.find(i => i.id === this.selectedId) || null;
  }

  getAll() {
    return this.items;
  }

  getObstaclesFor(excludeId) {
    return this.items
      .filter(i => i.id !== excludeId)
      .map(i => ({
        minX: i.position.x,
        maxX: i.position.x + i.gridUnits.w,
        minZ: i.position.z,
        maxZ: i.position.z + i.gridUnits.d,
        active: true
      }));
  }

  findFirstAvailablePosition(w, d, room, staticObstacles) {
    for (let x = room.minX; x <= room.maxX - w; x++) {
      for (let z = room.minZ; z <= room.maxZ - d; z++) {
        const allObs = [...staticObstacles, ...this.getObstaclesFor(null)];
        let blocked = false;
        for (const obs of allObs) {
          if (!obs.active) continue;
          if (x < obs.maxX && x + w > obs.minX && z < obs.maxZ && z + d > obs.minZ) {
            blocked = true;
            break;
          }
        }
        if (!blocked) return { x, z };
      }
    }
    return { x: room.minX, z: room.minZ };
  }
}
```

- [ ] **Step 2: Commit**

```bash
git add js/item-manager.js
git commit -m "feat: add ItemManager class for multi-item state management"
```

---

### Task 2: Refactor index.html to use ItemManager

**Files:**
- Modify: `index.html`

- [ ] **Step 1: Add module script import for item-manager.js**

At the top of the `<script type="module">` block, add:

```javascript
import { ItemManager } from "./js/item-manager.js";
```

- [ ] **Step 2: Replace single voxelItem with ItemManager instance**

Replace the line:
```javascript
let voxelItem = null;
```

With:
```javascript
const itemManager = new ItemManager(scene);
let voxelItem = null; // legacy reference to selected item for drag compat
```

- [ ] **Step 3: Modify createVoxelMesh to register with ItemManager**

Update `createVoxelMesh(data)` to add the item to ItemManager and auto-select it:

```javascript
function createVoxelMesh(data) {
  const voxelSize = Math.max(data.gridUnits.w, data.gridUnits.d) / data.resolution;

  const geometry = new THREE.BoxGeometry(
    voxelSize * 0.95, voxelSize * 0.95, voxelSize * 0.95
  );
  const material = new THREE.MeshStandardMaterial({ roughness: 0.7, metalness: 0.1 });

  const count = data.voxels.length;
  const mesh = new THREE.InstancedMesh(geometry, material, count);

  const dummy = new THREE.Object3D();
  const color = new THREE.Color();

  for (let i = 0; i < count; i++) {
    const voxel = data.voxels[i];
    dummy.position.set(
      voxel.x * voxelSize + voxelSize / 2,
      voxel.y * voxelSize + voxelSize / 2,
      voxel.z * voxelSize + voxelSize / 2
    );
    dummy.updateMatrix();
    mesh.setMatrixAt(i, dummy.matrix);
    color.set(voxel.color);
    mesh.setColorAt(i, color);
  }

  mesh.instanceMatrix.needsUpdate = true;
  mesh.instanceColor.needsUpdate = true;

  const group = new THREE.Group();
  const meshGroup = new THREE.Group();
  meshGroup.name = "meshGroup";
  meshGroup.add(mesh);
  group.add(meshGroup);

  group.userData.gridUnits = { w: data.gridUnits.w, d: data.gridUnits.d };
  group.userData.originalW = data.gridUnits.w;
  group.userData.originalD = data.gridUnits.d;

  // Find available position
  const pos = itemManager.findFirstAvailablePosition(
    data.gridUnits.w, data.gridUnits.d, room, obstacles
  );
  group.position.set(pos.x, 0, pos.z);

  scene.add(group);

  // Register with ItemManager
  const item = itemManager.add(data, pos);
  item.mesh = group;
  itemManager.select(item.id);
  voxelItem = group;

  // Update shadow
  shadowPlaceholder.scale.set(data.gridUnits.w, 1, data.gridUnits.d);
  shadowPlaceholder.position.set(pos.x + data.gridUnits.w / 2, 0.01, pos.z + data.gridUnits.d / 2);

  updateStatusUI();
}
```

- [ ] **Step 4: Update isColliding to include other items as obstacles**

```javascript
function isColliding(x, z, w, d, excludeId) {
  const allObs = [...obstacles, ...itemManager.getObstaclesFor(excludeId)];
  for (const obs of allObs) {
    if (!obs.active) continue;
    if (x < obs.maxX && x + w > obs.minX && z < obs.maxZ && z + d > obs.minZ) {
      return true;
    }
  }
  return false;
}
```

- [ ] **Step 5: Update onMouseDown to select clicked item or deselect**

```javascript
function onMouseDown(e) {
  mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
  mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;
  raycaster.setFromCamera(mouse, camera);

  // Check all items for intersection
  let hitItem = null;
  for (const item of itemManager.getAll()) {
    if (!item.mesh) continue;
    const intersects = raycaster.intersectObjects(item.mesh.children, true);
    if (intersects.length > 0) {
      hitItem = item;
      break;
    }
  }

  if (hitItem) {
    itemManager.select(hitItem.id);
    voxelItem = hitItem.mesh;
    isDragging = true;
    shadowPlaceholder.visible = true;
    if (footprintBoxOutline) footprintBoxOutline.visible = true;
    updateSelectionHighlight();
  } else {
    itemManager.deselect();
    voxelItem = null;
    updateSelectionHighlight();
  }
}
```

- [ ] **Step 6: Add selection highlight function**

```javascript
let selectionOutline = null;

function updateSelectionHighlight() {
  if (selectionOutline) {
    scene.remove(selectionOutline);
    selectionOutline = null;
  }
  const selected = itemManager.getSelected();
  if (!selected || !selected.mesh) return;

  const w = selected.gridUnits.w;
  const d = selected.gridUnits.d;
  const geo = new THREE.BoxGeometry(w, 2, d);
  const mat = new THREE.MeshBasicMaterial({
    color: 0x10b981,
    wireframe: true,
    transparent: true,
    opacity: 0.9
  });
  selectionOutline = new THREE.Mesh(geo, mat);
  selectionOutline.position.set(
    selected.position.x + w / 2, 1, selected.position.z + d / 2
  );
  scene.add(selectionOutline);
}
```

- [ ] **Step 7: Add Delete key handler to remove selected item**

```javascript
window.addEventListener("keydown", (e) => {
  if (e.key === "Delete" || e.key === "Backspace") {
    const selected = itemManager.getSelected();
    if (selected) {
      itemManager.remove(selected.id);
      voxelItem = null;
      updateSelectionHighlight();
      updateStatusUI();
    }
  }
});
```

- [ ] **Step 8: Update onMouseMove to use excludeId in collision**

In `onMouseMove`, replace:
```javascript
const proposedCollides = isColliding(clampedX, clampedZ, gridW, gridD);
```
With:
```javascript
const selected = itemManager.getSelected();
const excludeId = selected ? selected.id : null;
const proposedCollides = isColliding(clampedX, clampedZ, gridW, gridD, excludeId);
```

And replace all other `isColliding(...)` calls in `onMouseMove` similarly:
```javascript
const canMoveX = !isColliding(clampedX, finalZ, gridW, gridD, excludeId);
const canMoveZ = !isColliding(finalX, clampedZ, gridW, gridD, excludeId);
```

- [ ] **Step 9: Update onMouseUp to sync position back to ItemManager**

```javascript
function onMouseUp() {
  if (isDragging && voxelItem) {
    const selected = itemManager.getSelected();
    if (selected) {
      selected.position.x = voxelItem.position.x;
      selected.position.z = voxelItem.position.z;
      updateSelectionHighlight();
    }
  }
  isDragging = false;
  shadowPlaceholder.visible = false;
  if (footprintBoxOutline) footprintBoxOutline.visible = false;
  updateStatusUI();
}
```

- [ ] **Step 10: Update item picker to add items (not replace)**

In `buildItemPicker`, change the click handler:
```javascript
btn.addEventListener("click", () => {
  document.querySelectorAll(".item-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  loadVoxelItem(item.file);
});
```

And update `loadVoxelItem` to NOT remove previous items:
```javascript
function loadVoxelItem(url) {
  fetch(url)
    .then((res) => res.json())
    .then((data) => {
      createVoxelMesh(data);
    })
    .catch((err) => {
      console.error("Failed to load voxel item:", err);
    });
}
```

Remove the old "Remove previous voxel item" block from `createVoxelMesh`:
```javascript
// DELETE these lines:
// if (voxelItem) {
//   scene.remove(voxelItem);
//   voxelItem = null;
// }
```

- [ ] **Step 11: Update rotateChair to work on selected item**

```javascript
function rotateChair() {
  const selected = itemManager.getSelected();
  if (!selected || !selected.mesh) return;

  selected.rotationState = (selected.rotationState + 1) % 4;

  const isRotated = (selected.rotationState % 2 === 1);
  const w = isRotated ? selected.originalD : selected.originalW;
  const d = isRotated ? selected.originalW : selected.originalD;

  selected.gridUnits.w = w;
  selected.gridUnits.d = d;
  selected.mesh.userData.gridUnits.w = w;
  selected.mesh.userData.gridUnits.d = d;

  const meshGroup = selected.mesh.getObjectByName("meshGroup");
  if (meshGroup) {
    meshGroup.position.set(w / 2, 0, d / 2);
    meshGroup.rotation.y = -selected.rotationState * Math.PI / 2;
    meshGroup.children[0].position.set(-selected.originalW / 2, 0, -selected.originalD / 2);
  }

  voxelItem = selected.mesh;
  shadowPlaceholder.scale.set(w, 1, d);
  clampChairToRoom();
  updateSelectionHighlight();
}
```

- [ ] **Step 12: Update clampChairToRoom to use excludeId**

Replace the collision check in `clampChairToRoom`:
```javascript
if (isColliding(cx, cz, w, d)) {
```
With:
```javascript
const selected = itemManager.getSelected();
const excludeId = selected ? selected.id : null;
if (isColliding(cx, cz, w, d, excludeId)) {
```

And in `findNearestValidPosition`, add `excludeId` parameter:
```javascript
function findNearestValidPosition(startX, startZ, w, d) {
  const selected = itemManager.getSelected();
  const excludeId = selected ? selected.id : null;
  for (let r = 1; r < 10; r++) {
    for (let dx = -r; dx <= r; dx++) {
      for (let dz = -r; dz <= r; dz++) {
        if (Math.abs(dx) !== r && Math.abs(dz) !== r) continue;
        const tx = startX + dx;
        const tz = startZ + dz;
        if (tx >= room.minX && tx + w <= room.maxX &&
            tz >= room.minZ && tz + d <= room.maxZ) {
          if (!isColliding(tx, tz, w, d, excludeId)) {
            return { x: tx, z: tz };
          }
        }
      }
    }
  }
  return null;
}
```

- [ ] **Step 13: Test manually in browser**

Run: `python server.py` and open `http://localhost:8000`

Verify:
1. Click multiple items in the picker → each adds a new item to the room
2. Click an item in the scene → green wireframe appears
3. Drag selected item → slides along other items (not through them)
4. Press Delete → selected item removed
5. Rotate button → rotates only the selected item

- [ ] **Step 14: Commit**

```bash
git add js/item-manager.js index.html
git commit -m "feat: add multi-item engine with selection, collision, and delete"
```

---

## Phase 2: Export System

### Task 3: Add PNG screenshot export

**Files:**
- Create: `js/exporter.js`
- Modify: `index.html`

- [ ] **Step 1: Create exporter.js with screenshot function**

```javascript
// js/exporter.js
export function captureScreenshot(renderer, scene, camera) {
  const overlays = document.querySelectorAll("#dashboard, #item-picker, #ui-overlay");
  overlays.forEach(el => el.style.display = "none");

  renderer.render(scene, camera);
  const dataUrl = renderer.domElement.toDataURL("image/png");

  overlays.forEach(el => el.style.display = "");

  const link = document.createElement("a");
  link.download = `space-mesh-${Date.now()}.png`;
  link.href = dataUrl;
  link.click();
}
```

- [ ] **Step 2: Add Screenshot button to dashboard in index.html**

In the dashboard HTML, after the status panel closing `</div>`, add:

```html
<div class="control-group" style="margin-top: 16px; border-top: 1px solid rgba(255,255,255,0.1); padding-top: 12px;">
  <button class="btn" id="btn-screenshot">📸 Screenshot</button>
  <button class="btn" id="btn-gif">🎬 360° GIF</button>
</div>
```

- [ ] **Step 3: Import exporter and wire up screenshot button**

At the top of the script module:
```javascript
import { captureScreenshot, capture360Gif } from "./js/exporter.js";
```

At the bottom, with other event listeners:
```javascript
document.getElementById("btn-screenshot").addEventListener("click", () => {
  captureScreenshot(renderer, scene, camera);
});
```

- [ ] **Step 4: Test screenshot in browser**

Run: `python server.py` and open `http://localhost:8000`

Verify: Click Screenshot → PNG file downloads, UI overlays are NOT in the image.

- [ ] **Step 5: Commit**

```bash
git add js/exporter.js index.html
git commit -m "feat: add PNG screenshot export with UI overlay hiding"
```

---

### Task 4: Add 360° GIF export

**Files:**
- Modify: `js/exporter.js`
- Modify: `index.html`

- [ ] **Step 1: Add gifenc library via CDN in index.html importmap**

Update the importmap:
```html
<script type="importmap">
  {
    "imports": {
      "three": "https://unpkg.com/three@0.160.0/build/three.module.js",
      "gifenc": "https://unpkg.com/gifenc@1.0.3/dist/gifenc.esm.js"
    }
  }
</script>
```

- [ ] **Step 2: Implement capture360Gif in exporter.js**

```javascript
// js/exporter.js
import { GIFEncoder, quantize, applyPalette } from "gifenc";

export function captureScreenshot(renderer, scene, camera) {
  const overlays = document.querySelectorAll("#dashboard, #item-picker, #ui-overlay");
  overlays.forEach(el => el.style.display = "none");

  renderer.render(scene, camera);
  const dataUrl = renderer.domElement.toDataURL("image/png");

  overlays.forEach(el => el.style.display = "");

  const link = document.createElement("a");
  link.download = `space-mesh-${Date.now()}.png`;
  link.href = dataUrl;
  link.click();
}

export async function capture360Gif(renderer, scene, camera, onProgress) {
  const overlays = document.querySelectorAll("#dashboard, #item-picker, #ui-overlay");
  overlays.forEach(el => el.style.display = "none");

  const width = 500;
  const height = 500;
  const frames = 36;
  const delay = 80;

  // Save original camera and renderer state
  const origLeft = camera.left;
  const origRight = camera.right;
  const origTop = camera.top;
  const origBottom = camera.bottom;
  const origPosX = camera.position.x;
  const origPosY = camera.position.y;
  const origPosZ = camera.position.z;
  const origSize = renderer.getSize(new (await import("three")).Vector2());

  // Set up square rendering
  const d = 15;
  camera.left = -d;
  camera.right = d;
  camera.top = d;
  camera.bottom = -d;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);

  const gif = GIFEncoder();
  const center = { x: 10, y: 0, z: 10 };
  const radius = 28;
  const cameraHeight = 20;

  const tempCanvas = document.createElement("canvas");
  tempCanvas.width = width;
  tempCanvas.height = height;
  const tempCtx = tempCanvas.getContext("2d");

  for (let i = 0; i < frames; i++) {
    const angle = (i / frames) * Math.PI * 2;
    camera.position.x = center.x + radius * Math.cos(angle);
    camera.position.z = center.z + radius * Math.sin(angle);
    camera.position.y = cameraHeight;
    camera.lookAt(center.x, center.y, center.z);
    camera.updateProjectionMatrix();

    renderer.render(scene, camera);

    tempCtx.drawImage(renderer.domElement, 0, 0);
    const imageData = tempCtx.getImageData(0, 0, width, height);
    const { data } = imageData;

    const palette = quantize(data, 256);
    const indexed = applyPalette(data, palette);
    gif.writeFrame(indexed, width, height, { palette, delay });

    if (onProgress) onProgress(i + 1, frames);

    // Yield to browser to keep UI responsive
    await new Promise(r => setTimeout(r, 0));
  }

  gif.finish();

  // Restore camera and renderer
  camera.left = origLeft;
  camera.right = origRight;
  camera.top = origTop;
  camera.bottom = origBottom;
  camera.position.set(origPosX, origPosY, origPosZ);
  camera.lookAt(0, 0, 0);
  camera.updateProjectionMatrix();
  renderer.setSize(origSize.x, origSize.y);

  overlays.forEach(el => el.style.display = "");

  // Download
  const blob = new Blob([gif.bytes()], { type: "image/gif" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.download = `space-mesh-360-${Date.now()}.gif`;
  link.href = url;
  link.click();
  URL.revokeObjectURL(url);
}
```

- [ ] **Step 3: Add progress overlay HTML to index.html**

After the `<div id="item-picker"></div>`, add:

```html
<div id="gif-progress" style="display:none; position:absolute; top:50%; left:50%; transform:translate(-50%,-50%); background:rgba(30,41,59,0.9); backdrop-filter:blur(12px); border:1px solid rgba(255,255,255,0.1); border-radius:12px; padding:24px 40px; color:#f8fafc; font-family:system-ui,sans-serif; text-align:center;">
  <div style="font-size:14px; margin-bottom:8px;">Rendering 360° GIF...</div>
  <div id="gif-progress-text" style="font-size:24px; font-weight:700; color:#06b6d4;">0/36</div>
</div>
```

- [ ] **Step 4: Wire up GIF button with progress**

```javascript
document.getElementById("btn-gif").addEventListener("click", async () => {
  const progressEl = document.getElementById("gif-progress");
  const progressText = document.getElementById("gif-progress-text");
  progressEl.style.display = "block";

  await capture360Gif(renderer, scene, camera, (current, total) => {
    progressText.innerText = `${current}/${total}`;
  });

  progressEl.style.display = "none";
});
```

- [ ] **Step 5: Test GIF export in browser**

Run: `python server.py` and open `http://localhost:8000`

Verify:
1. Place some items in the room
2. Click "🎬 360° GIF"
3. Progress overlay shows "Rendering 360° GIF... 1/36" counting up
4. A .gif file downloads — open it, confirm it loops around the scene

- [ ] **Step 6: Commit**

```bash
git add js/exporter.js index.html
git commit -m "feat: add 360° animated GIF export with orbit camera and progress UI"
```

---

## Phase 3: FastAPI Server (Docker)

### Task 5: Create FastAPI app with health check and job store

**Files:**
- Create: `backend/main.py`
- Create: `backend/job_store.py`
- Create: `backend/requirements.txt`
- Create: `backend/tests/test_job_store.py`

- [ ] **Step 1: Create backend directory structure**

```bash
mkdir -p backend/tests backend/adapters
touch backend/__init__.py backend/tests/__init__.py backend/adapters/__init__.py
```

- [ ] **Step 2: Write failing test for job store**

```python
# backend/tests/test_job_store.py
from backend.job_store import JobStore


def test_create_job():
    store = JobStore()
    job_id = store.create()
    assert job_id is not None
    job = store.get(job_id)
    assert job["status"] == "pending"
    assert job["result"] is None
    assert job["error"] is None


def test_update_job_status():
    store = JobStore()
    job_id = store.create()
    store.update(job_id, status="processing")
    assert store.get(job_id)["status"] == "processing"


def test_complete_job():
    store = JobStore()
    job_id = store.create()
    result = {"name": "test", "voxels": []}
    store.complete(job_id, result)
    job = store.get(job_id)
    assert job["status"] == "done"
    assert job["result"] == result


def test_fail_job():
    store = JobStore()
    job_id = store.create()
    store.fail(job_id, "something went wrong")
    job = store.get(job_id)
    assert job["status"] == "failed"
    assert job["error"] == "something went wrong"


def test_get_nonexistent_job():
    store = JobStore()
    assert store.get("nonexistent") is None
```

- [ ] **Step 3: Run test to verify it fails**

Run: `cd /Users/ryuuvu/Volumes/working/space_mesh && python -m pytest backend/tests/test_job_store.py -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'backend.job_store'`

- [ ] **Step 4: Implement job_store.py**

```python
# backend/job_store.py
import uuid


class JobStore:
    def __init__(self):
        self._jobs = {}

    def create(self):
        job_id = str(uuid.uuid4())
        self._jobs[job_id] = {
            "status": "pending",
            "result": None,
            "error": None,
        }
        return job_id

    def get(self, job_id):
        return self._jobs.get(job_id)

    def update(self, job_id, status):
        if job_id in self._jobs:
            self._jobs[job_id]["status"] = status

    def complete(self, job_id, result):
        if job_id in self._jobs:
            self._jobs[job_id]["status"] = "done"
            self._jobs[job_id]["result"] = result

    def fail(self, job_id, error):
        if job_id in self._jobs:
            self._jobs[job_id]["status"] = "failed"
            self._jobs[job_id]["error"] = error
```

- [ ] **Step 5: Run test to verify it passes**

Run: `cd /Users/ryuuvu/Volumes/working/space_mesh && python -m pytest backend/tests/test_job_store.py -v`

Expected: All 5 tests PASS

- [ ] **Step 6: Create requirements.txt**

```
fastapi==0.115.0
uvicorn==0.30.0
httpx==0.27.0
python-multipart==0.0.9
trimesh==4.4.0
numpy==1.26.4
```

- [ ] **Step 7: Implement main.py with health and job endpoints**

```python
# backend/main.py
from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

from backend.job_store import JobStore

app = FastAPI(title="Space Mesh Voxelizer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

job_store = JobStore()


@app.get("/api/health")
def health():
    return {"status": "ok", "providers": ["tripo3d", "meshy"]}


@app.post("/api/voxelize", status_code=202)
async def voxelize(
    background_tasks: BackgroundTasks,
    image: UploadFile = File(...),
    provider: str = Form("tripo3d"),
    resolution: int = Form(16),
):
    job_id = job_store.create()
    image_bytes = await image.read()
    background_tasks.add_task(run_pipeline, job_id, image_bytes, provider, resolution)
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = job_store.get(job_id)
    if job is None:
        return {"status": "not_found", "result": None, "error": "Job not found"}
    return job


async def run_pipeline(job_id: str, image_bytes: bytes, provider: str, resolution: int):
    job_store.update(job_id, status="processing")
    try:
        from backend.adapters import get_adapter
        adapter = get_adapter(provider)
        mesh_path = await adapter.image_to_mesh(image_bytes)

        from backend.voxelizer import voxelize_mesh
        result = voxelize_mesh(mesh_path, resolution)

        job_store.complete(job_id, result)
    except Exception as e:
        job_store.fail(job_id, str(e))
```

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "feat: add FastAPI app with job store, health, and voxelize endpoints"
```

---

### Task 6: Implement AI adapters (Tripo3D + Meshy)

**Files:**
- Create: `backend/adapters/base.py`
- Create: `backend/adapters/tripo3d.py`
- Create: `backend/adapters/meshy.py`
- Modify: `backend/adapters/__init__.py`

- [ ] **Step 1: Create abstract base adapter**

```python
# backend/adapters/base.py
from abc import ABC, abstractmethod


class MeshAdapter(ABC):
    @abstractmethod
    async def image_to_mesh(self, image_bytes: bytes) -> str:
        """Convert an image to a 3D mesh file. Returns path to downloaded .glb file."""
        pass
```

- [ ] **Step 2: Implement Tripo3D adapter**

```python
# backend/adapters/tripo3d.py
import asyncio
import os
import tempfile

import httpx

from backend.adapters.base import MeshAdapter

TRIPO3D_API_KEY = os.environ.get("TRIPO3D_API_KEY", "")
TRIPO3D_BASE_URL = "https://api.tripo3d.ai/v2/openapi"


class Tripo3DAdapter(MeshAdapter):
    async def image_to_mesh(self, image_bytes: bytes) -> str:
        if not TRIPO3D_API_KEY:
            raise ValueError("TRIPO3D_API_KEY environment variable is not set")

        headers = {"Authorization": f"Bearer {TRIPO3D_API_KEY}"}

        async with httpx.AsyncClient(timeout=120) as client:
            # Upload image and create task
            upload_resp = await client.post(
                f"{TRIPO3D_BASE_URL}/upload",
                headers=headers,
                files={"file": ("image.png", image_bytes, "image/png")},
            )
            upload_resp.raise_for_status()
            image_token = upload_resp.json()["data"]["image_token"]

            # Create image-to-model task
            task_resp = await client.post(
                f"{TRIPO3D_BASE_URL}/task",
                headers={**headers, "Content-Type": "application/json"},
                json={"type": "image_to_model", "file": {"type": "png", "file_token": image_token}},
            )
            task_resp.raise_for_status()
            task_id = task_resp.json()["data"]["task_id"]

            # Poll until complete
            for _ in range(60):
                status_resp = await client.get(
                    f"{TRIPO3D_BASE_URL}/task/{task_id}",
                    headers=headers,
                )
                status_resp.raise_for_status()
                data = status_resp.json()["data"]

                if data["status"] == "success":
                    model_url = data["output"]["model"]
                    break
                elif data["status"] == "failed":
                    raise RuntimeError(f"Tripo3D task failed: {data.get('message', 'unknown')}")

                await asyncio.sleep(3)
            else:
                raise TimeoutError("Tripo3D mesh generation timed out after 3 minutes")

            # Download the .glb file
            mesh_resp = await client.get(model_url)
            mesh_resp.raise_for_status()

            tmp = tempfile.NamedTemporaryFile(suffix=".glb", delete=False)
            tmp.write(mesh_resp.content)
            tmp.close()
            return tmp.name
```

- [ ] **Step 3: Implement Meshy adapter**

```python
# backend/adapters/meshy.py
import asyncio
import os
import tempfile

import httpx

from backend.adapters.base import MeshAdapter

MESHY_API_KEY = os.environ.get("MESHY_API_KEY", "")
MESHY_BASE_URL = "https://api.meshy.ai/v2"


class MeshyAdapter(MeshAdapter):
    async def image_to_mesh(self, image_bytes: bytes) -> str:
        if not MESHY_API_KEY:
            raise ValueError("MESHY_API_KEY environment variable is not set")

        headers = {"Authorization": f"Bearer {MESHY_API_KEY}"}

        async with httpx.AsyncClient(timeout=120) as client:
            # Create image-to-3d task
            import base64
            image_b64 = base64.b64encode(image_bytes).decode()
            data_uri = f"data:image/png;base64,{image_b64}"

            task_resp = await client.post(
                f"{MESHY_BASE_URL}/image-to-3d",
                headers={**headers, "Content-Type": "application/json"},
                json={"image_url": data_uri, "ai_model": "meshy-4"},
            )
            task_resp.raise_for_status()
            task_id = task_resp.json()["result"]

            # Poll until complete
            for _ in range(60):
                status_resp = await client.get(
                    f"{MESHY_BASE_URL}/image-to-3d/{task_id}",
                    headers=headers,
                )
                status_resp.raise_for_status()
                data = status_resp.json()

                if data["status"] == "SUCCEEDED":
                    model_url = data["model_urls"]["glb"]
                    break
                elif data["status"] == "FAILED":
                    raise RuntimeError(f"Meshy task failed: {data.get('task_error', {}).get('message', 'unknown')}")

                await asyncio.sleep(3)
            else:
                raise TimeoutError("Meshy mesh generation timed out after 3 minutes")

            # Download the .glb file
            mesh_resp = await client.get(model_url)
            mesh_resp.raise_for_status()

            tmp = tempfile.NamedTemporaryFile(suffix=".glb", delete=False)
            tmp.write(mesh_resp.content)
            tmp.close()
            return tmp.name
```

- [ ] **Step 4: Create adapter factory in __init__.py**

```python
# backend/adapters/__init__.py
from backend.adapters.tripo3d import Tripo3DAdapter
from backend.adapters.meshy import MeshyAdapter


def get_adapter(provider: str):
    if provider == "tripo3d":
        return Tripo3DAdapter()
    elif provider == "meshy":
        return MeshyAdapter()
    else:
        raise ValueError(f"Unknown provider: {provider}. Use 'tripo3d' or 'meshy'.")
```

- [ ] **Step 5: Commit**

```bash
git add backend/adapters/
git commit -m "feat: add Tripo3D and Meshy AI mesh adapters with polling"
```

---

### Task 7: Extract voxelizer for backend use

**Files:**
- Create: `backend/voxelizer.py`
- Create: `backend/tests/test_voxelizer.py`

- [ ] **Step 1: Write failing test for backend voxelizer**

```python
# backend/tests/test_voxelizer.py
import os
import tempfile
import numpy as np
import trimesh
from backend.voxelizer import voxelize_mesh


def _create_test_mesh():
    """Create a simple cube mesh for testing."""
    mesh = trimesh.creation.box(extents=[1, 1, 1])
    tmp = tempfile.NamedTemporaryFile(suffix=".glb", delete=False)
    mesh.export(tmp.name)
    tmp.close()
    return tmp.name


def test_voxelize_mesh_returns_valid_schema():
    mesh_path = _create_test_mesh()
    try:
        result = voxelize_mesh(mesh_path, resolution=8)
        assert "name" in result
        assert "resolution" in result
        assert result["resolution"] == 8
        assert "boundingBox" in result
        assert "width" in result["boundingBox"]
        assert "height" in result["boundingBox"]
        assert "depth" in result["boundingBox"]
        assert "gridUnits" in result
        assert "w" in result["gridUnits"]
        assert "d" in result["gridUnits"]
        assert "voxels" in result
        assert len(result["voxels"]) > 0
        voxel = result["voxels"][0]
        assert "x" in voxel
        assert "y" in voxel
        assert "z" in voxel
        assert "color" in voxel
        assert voxel["color"].startswith("#")
    finally:
        os.unlink(mesh_path)


def test_voxelize_mesh_category_defaults_to_custom():
    mesh_path = _create_test_mesh()
    try:
        result = voxelize_mesh(mesh_path, resolution=8)
        assert result["category"] == "custom"
    finally:
        os.unlink(mesh_path)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/ryuuvu/Volumes/working/space_mesh && python -m pytest backend/tests/test_voxelizer.py -v`

Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement backend/voxelizer.py**

```python
# backend/voxelizer.py
import os
import numpy as np
import trimesh


def voxelize_mesh(mesh_path: str, resolution: int = 16) -> dict:
    """Load a mesh, voxelize it, and return a voxel JSON dict matching the schema."""
    loaded = trimesh.load(mesh_path)

    if isinstance(loaded, trimesh.Scene):
        geometries = list(loaded.geometry.values())
        if not geometries:
            raise ValueError(f"No geometry found in scene: {mesh_path}")
        mesh = geometries[0]
    else:
        mesh = loaded

    # Normalize mesh to [0, 1] cube
    centroid = mesh.bounding_box.centroid
    mesh.apply_translation(-centroid)
    extents = mesh.bounding_box.extents
    max_dim = max(extents)
    if max_dim > 0:
        mesh.apply_scale(1.0 / max_dim)
    mesh.apply_translation([0.5, 0.5, 0.5])

    # Voxelize
    pitch = 1.0 / resolution
    voxel_grid = mesh.voxelized(pitch)
    filled = np.argwhere(voxel_grid.matrix)

    # Extract vertex colors if available, otherwise use default
    default_color = "#8b5a2b"

    if hasattr(mesh, "visual") and hasattr(mesh.visual, "vertex_colors") and mesh.visual.vertex_colors is not None:
        colors = mesh.visual.vertex_colors
        avg_color = colors[:, :3].mean(axis=0).astype(int)
        default_color = "#{:02x}{:02x}{:02x}".format(*avg_color)

    voxels = []
    for idx in filled:
        voxels.append({
            "x": int(idx[0]),
            "y": int(idx[1]),
            "z": int(idx[2]),
            "color": default_color,
        })

    shape = voxel_grid.matrix.shape

    # Estimate grid units from aspect ratio
    aspect = extents[0] / max(extents[2], 0.01)
    grid_w = max(1, round(2 * aspect))
    grid_d = max(1, round(2 / aspect))

    name = os.path.splitext(os.path.basename(mesh_path))[0]

    return {
        "name": name,
        "resolution": resolution,
        "boundingBox": {
            "width": int(shape[0]),
            "height": int(shape[1]),
            "depth": int(shape[2]),
        },
        "gridUnits": {"w": grid_w, "d": grid_d},
        "category": "custom",
        "voxels": voxels,
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/ryuuvu/Volumes/working/space_mesh && python -m pytest backend/tests/test_voxelizer.py -v`

Expected: All 2 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/voxelizer.py backend/tests/test_voxelizer.py
git commit -m "feat: add backend voxelizer with valid JSON schema output"
```

---

### Task 8: Create Docker setup

**Files:**
- Create: `backend/Dockerfile`
- Create: `docker-compose.yml`
- Create: `backend/.env.example`

- [ ] **Step 1: Create Dockerfile**

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8080"]
```

- [ ] **Step 2: Create docker-compose.yml**

```yaml
# docker-compose.yml
services:
  api:
    build:
      context: .
      dockerfile: backend/Dockerfile
    ports:
      - "8080:8080"
    environment:
      - TRIPO3D_API_KEY=${TRIPO3D_API_KEY:-}
      - MESHY_API_KEY=${MESHY_API_KEY:-}
    volumes:
      - mesh-tmp:/tmp/meshes
    restart: unless-stopped

volumes:
  mesh-tmp:
```

- [ ] **Step 3: Create .env.example**

```
# backend/.env.example
TRIPO3D_API_KEY=your_tripo3d_api_key_here
MESHY_API_KEY=your_meshy_api_key_here
```

- [ ] **Step 4: Write API integration test**

```python
# backend/tests/test_api.py
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "tripo3d" in data["providers"]
    assert "meshy" in data["providers"]


def test_voxelize_creates_job():
    response = client.post(
        "/api/voxelize",
        data={"provider": "tripo3d", "resolution": "16"},
        files={"image": ("test.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "image/png")},
    )
    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data


def test_get_job_returns_pending():
    # Create a job first
    response = client.post(
        "/api/voxelize",
        data={"provider": "tripo3d", "resolution": "16"},
        files={"image": ("test.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "image/png")},
    )
    job_id = response.json()["job_id"]

    # Check status (will be pending or processing since no real AI key)
    status_resp = client.get(f"/api/jobs/{job_id}")
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] in ("pending", "processing", "failed")


def test_get_nonexistent_job():
    response = client.get("/api/jobs/nonexistent-id")
    assert response.status_code == 200
    assert response.json()["status"] == "not_found"
```

- [ ] **Step 5: Run API tests**

Run: `cd /Users/ryuuvu/Volumes/working/space_mesh && python -m pytest backend/tests/test_api.py -v`

Expected: All 4 tests PASS

- [ ] **Step 6: Build and test Docker container**

```bash
docker compose build
docker compose up -d
curl http://localhost:8080/api/health
```

Expected: `{"status":"ok","providers":["tripo3d","meshy"]}`

```bash
docker compose down
```

- [ ] **Step 7: Commit**

```bash
git add backend/Dockerfile docker-compose.yml backend/.env.example backend/tests/test_api.py
git commit -m "feat: add Docker setup with Dockerfile, compose, and API integration tests"
```

---

## Phase 4: Upload UI Integration

### Task 9: Add upload modal and API connection

**Files:**
- Create: `js/upload.js`
- Modify: `index.html`

- [ ] **Step 1: Create upload.js module**

```javascript
// js/upload.js
const CONFIG = {
  apiUrl: "http://localhost:8080"
};

export function createUploadModal() {
  const modal = document.createElement("div");
  modal.id = "upload-modal";
  modal.style.cssText = `
    display:none; position:fixed; top:0; left:0; right:0; bottom:0;
    background:rgba(0,0,0,0.7); z-index:1000;
    display:none; align-items:center; justify-content:center;
  `;
  modal.innerHTML = `
    <div style="background:rgba(30,41,59,0.95); backdrop-filter:blur(12px); border:1px solid rgba(255,255,255,0.1); border-radius:16px; padding:32px; width:400px; max-width:90vw; color:#f8fafc; font-family:system-ui,sans-serif;">
      <h3 style="margin:0 0 16px 0; font-size:18px; color:#06b6d4;">Upload Photo to Voxelize</h3>
      
      <div id="upload-preview-area" style="margin-bottom:16px; text-align:center;">
        <img id="upload-preview-img" style="max-width:100%; max-height:200px; border-radius:8px; display:none;" />
        <div id="upload-placeholder" style="padding:40px; border:2px dashed rgba(255,255,255,0.2); border-radius:8px; cursor:pointer;">
          Click to select an image
        </div>
      </div>
      
      <input type="file" id="upload-file-input" accept="image/png,image/jpeg" style="display:none;" />
      
      <div style="margin-bottom:16px;">
        <label style="font-size:13px; color:#94a3b8; display:block; margin-bottom:6px;">AI Provider</label>
        <select id="upload-provider" style="width:100%; padding:8px; border-radius:6px; background:#1e293b; border:1px solid rgba(255,255,255,0.1); color:#f8fafc;">
          <option value="tripo3d">Tripo3D</option>
          <option value="meshy">Meshy</option>
        </select>
      </div>
      
      <div id="upload-error" style="display:none; padding:10px; background:rgba(239,68,68,0.2); border-radius:6px; color:#fca5a5; font-size:13px; margin-bottom:12px;"></div>
      
      <div id="upload-loading" style="display:none; text-align:center; padding:20px;">
        <div style="font-size:14px; color:#94a3b8;" id="upload-loading-text">Generating 3D mesh...</div>
      </div>
      
      <div id="upload-actions" style="display:flex; gap:8px;">
        <button id="upload-cancel-btn" style="flex:1; padding:10px; border-radius:6px; background:rgba(255,255,255,0.1); border:1px solid rgba(255,255,255,0.1); color:#f8fafc; cursor:pointer;">Cancel</button>
        <button id="upload-submit-btn" style="flex:1; padding:10px; border-radius:6px; background:#06b6d4; border:none; color:#0f172a; font-weight:600; cursor:pointer;" disabled>Voxelize</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);
  return modal;
}

export function initUpload(onItemReady) {
  const modal = createUploadModal();
  const fileInput = document.getElementById("upload-file-input");
  const previewImg = document.getElementById("upload-preview-img");
  const placeholder = document.getElementById("upload-placeholder");
  const submitBtn = document.getElementById("upload-submit-btn");
  const cancelBtn = document.getElementById("upload-cancel-btn");
  const errorEl = document.getElementById("upload-error");
  const loadingEl = document.getElementById("upload-loading");
  const loadingText = document.getElementById("upload-loading-text");
  const actionsEl = document.getElementById("upload-actions");
  const providerSelect = document.getElementById("upload-provider");

  let selectedFile = null;

  function show() {
    modal.style.display = "flex";
    reset();
  }

  function hide() {
    modal.style.display = "none";
    reset();
  }

  function reset() {
    selectedFile = null;
    previewImg.style.display = "none";
    placeholder.style.display = "block";
    submitBtn.disabled = true;
    errorEl.style.display = "none";
    loadingEl.style.display = "none";
    actionsEl.style.display = "flex";
    fileInput.value = "";
  }

  function showError(msg) {
    errorEl.textContent = msg;
    errorEl.style.display = "block";
    loadingEl.style.display = "none";
    actionsEl.style.display = "flex";
  }

  placeholder.addEventListener("click", () => fileInput.click());
  previewImg.addEventListener("click", () => fileInput.click());

  fileInput.addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (!file) return;
    selectedFile = file;
    const reader = new FileReader();
    reader.onload = (ev) => {
      previewImg.src = ev.target.result;
      previewImg.style.display = "block";
      placeholder.style.display = "none";
      submitBtn.disabled = false;
    };
    reader.readAsDataURL(file);
  });

  cancelBtn.addEventListener("click", hide);

  modal.addEventListener("click", (e) => {
    if (e.target === modal) hide();
  });

  submitBtn.addEventListener("click", async () => {
    if (!selectedFile) return;
    errorEl.style.display = "none";
    loadingEl.style.display = "block";
    actionsEl.style.display = "none";
    loadingText.textContent = "Generating 3D mesh...";

    try {
      const formData = new FormData();
      formData.append("image", selectedFile);
      formData.append("provider", providerSelect.value);
      formData.append("resolution", "16");

      const resp = await fetch(`${CONFIG.apiUrl}/api/voxelize`, {
        method: "POST",
        body: formData,
      });

      if (!resp.ok) throw new Error("Server error: " + resp.status);
      const { job_id } = await resp.json();

      // Poll for result
      let attempts = 0;
      const maxAttempts = 60; // 3 minutes at 3s intervals

      while (attempts < maxAttempts) {
        await new Promise(r => setTimeout(r, 3000));
        attempts++;

        const statusResp = await fetch(`${CONFIG.apiUrl}/api/jobs/${job_id}`);
        const job = await statusResp.json();

        if (job.status === "done") {
          loadingText.textContent = "Done!";
          hide();
          onItemReady(job.result);
          return;
        } else if (job.status === "failed") {
          showError(`Mesh generation failed: ${job.error}. Try a different photo.`);
          return;
        } else {
          loadingText.textContent = `Processing... (${attempts * 3}s)`;
        }
      }

      showError("Generation is taking too long. Try a simpler image.");
    } catch (e) {
      if (e.message.includes("Failed to fetch") || e.message.includes("NetworkError")) {
        showError("Server unreachable. Is the Docker container running?");
      } else {
        showError(e.message);
      }
    }
  });

  return { show, hide };
}
```

- [ ] **Step 2: Add upload button to item picker in index.html**

In the `buildItemPicker` function, after the `catalog.items.forEach(...)` loop, add:

```javascript
// Add upload button at the end
const uploadBtn = document.createElement("button");
uploadBtn.className = "item-btn";
uploadBtn.innerHTML = `
  <span class="icon">➕</span>
  <span>Upload</span>
  <span class="size">Photo</span>
`;
uploadBtn.addEventListener("click", () => {
  uploadUI.show();
});
picker.appendChild(uploadBtn);
```

- [ ] **Step 3: Import and initialize upload module**

At the top of the script:
```javascript
import { initUpload } from "./js/upload.js";
```

After `buildItemPicker` is called (inside the catalog fetch `.then`), initialize:
```javascript
const uploadUI = initUpload((voxelData) => {
  createVoxelMesh(voxelData);
});
```

Note: move the `uploadUI` reference so it's accessible in `buildItemPicker`. The simplest approach is to declare `let uploadUI = null;` before `buildItemPicker` and assign after init:

```javascript
let uploadUI = null;

function buildItemPicker(catalog) {
  const picker = document.getElementById("item-picker");
  picker.innerHTML = "";
  catalog.items.forEach(item => {
    // ... existing item buttons ...
  });

  const uploadBtn = document.createElement("button");
  uploadBtn.className = "item-btn";
  uploadBtn.innerHTML = `
    <span class="icon">➕</span>
    <span>Upload</span>
    <span class="size">Photo</span>
  `;
  uploadBtn.addEventListener("click", () => {
    if (uploadUI) uploadUI.show();
  });
  picker.appendChild(uploadBtn);
}

fetch("assets/items/catalog.json")
  .then(res => res.json())
  .then(catalog => {
    catalogData = catalog;
    buildItemPicker(catalog);
    uploadUI = initUpload((voxelData) => {
      createVoxelMesh(voxelData);
    });
    loadVoxelItem(catalog.items[0].file);
  })
  .catch(() => {
    loadVoxelItem("itemB_voxels.json");
  });
```

- [ ] **Step 4: Test upload flow end-to-end**

1. Start Docker: `docker compose up -d`
2. Start frontend: `python server.py`
3. Open `http://localhost:8000`
4. Click "➕ Upload" button in the picker bar
5. Select an image file
6. Choose a provider, click "Voxelize"
7. Verify polling shows progress
8. If API keys are set: verify new item appears in room
9. If no API keys: verify error message appears correctly

- [ ] **Step 5: Commit**

```bash
git add js/upload.js index.html
git commit -m "feat: add upload modal with AI provider selection and job polling"
```

---

### Task 10: Final integration test and cleanup

**Files:**
- Modify: `index.html` (minor cleanup)

- [ ] **Step 1: Run all backend tests**

```bash
cd /Users/ryuuvu/Volumes/working/space_mesh && python -m pytest backend/tests/ -v
```

Expected: All tests PASS

- [ ] **Step 2: Full end-to-end manual test checklist**

Open `http://localhost:8000` with Docker container running:

1. ✅ Pre-made items load in picker (chair, desk, bookshelf, lamp, sofa, table)
2. ✅ Clicking picker items adds new items to the room (multiple)
3. ✅ Click item in scene → green wireframe selection
4. ✅ Drag selected item → collision sliding works against other items + obstacles
5. ✅ Delete key removes selected item
6. ✅ Rotate button rotates selected item only
7. ✅ Screenshot button downloads PNG (no UI overlays in image)
8. ✅ 360° GIF button shows progress, downloads animated GIF
9. ✅ Upload button opens modal
10. ✅ Upload flow polls server and either adds item or shows error

- [ ] **Step 3: Commit any final fixes**

```bash
git add -A
git commit -m "chore: final MVP integration fixes and cleanup"
```

---

## Summary

| Phase | Tasks | What's demoable after |
|-------|-------|----------------------|
| 1: Multi-Item | Tasks 1-2 | Room editor with unlimited items, collision, selection |
| 2: Export | Tasks 3-4 | + PNG screenshot + 360° GIF export |
| 3: Backend | Tasks 5-8 | + FastAPI server in Docker, testable via curl |
| 4: Integration | Tasks 9-10 | Full MVP: upload photo → voxelize → place → export |
