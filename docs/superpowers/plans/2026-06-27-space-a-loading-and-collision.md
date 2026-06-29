# Space A Room Loading & Collision Detection Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Load a customizable room boundary (Space A) and implement drag clamping and smooth sliding collision detection for the voxel chair (Space B).

**Architecture:** Define Room bounds and obstacles in JS, clamp chair drags to Room floor, and resolve obstacle collisions with an axis-aligned sliding fallback algorithm. Update visual styling with modern neon/translucent materials and add a dynamic sidebar UI for real-time control.

**Tech Stack:** Three.js, Vanilla HTML5/CSS3, JavaScript (ES modules).

---

## Files to Modify/Create

- **Modify:** `index.html` - Integrate the room setup, collision detection, and HTML control panel.

---

### Task 1: Room Config and Wall Geometry Setup

**Files:**
- Modify: `index.html`

- [ ] **Step 1: Define room configurations**

Add the Room layout state, default boundaries, and obstacle states under interaction variables in `index.html` (around line 53).

```javascript
    // Room (Space A) Configuration
    const room = {
      minX: 2,
      maxX: 18,
      minZ: 2,
      maxZ: 18,
      w: 16,
      d: 16,
      floorMesh: null,
      wallBackLeft: null,
      wallBackRight: null,
      wallFrontLeft: null,
      wallFrontRight: null,
      neonLines: []
    };

    // Obstacles Configuration
    const obstacles = [
      {
        id: "pillar",
        name: "Glass Pillar",
        minX: 7,
        maxX: 9,
        minZ: 7,
        maxZ: 9,
        height: 8,
        color: 0x06b6d4,
        active: true,
        mesh: null
      },
      {
        id: "divider",
        name: "Partition Wall",
        minX: 12,
        maxX: 13,
        minZ: 10,
        maxZ: 14,
        height: 4,
        color: 0xd946ef,
        active: true,
        mesh: null
      }
    ];

    // Chair Rotation State
    let rotationState = 0; // 0, 1, 2, 3
    let footprintBoxOutline = null;
    let collisionStatus = "Idle";
```

- [ ] **Step 2: Add functions to render and update the Room mesh**

Write `updateRoomMeshes` and `addNeonLine` helper functions to dynamically spawn the floor, L-walls, and glass rails with neon highlight trims.

```javascript
    function updateRoomMeshes() {
      // Clear old meshes
      if (room.floorMesh) scene.remove(room.floorMesh);
      if (room.wallBackLeft) scene.remove(room.wallBackLeft);
      if (room.wallBackRight) scene.remove(room.wallBackRight);
      if (room.wallFrontLeft) scene.remove(room.wallFrontLeft);
      if (room.wallFrontRight) scene.remove(room.wallFrontRight);
      room.neonLines.forEach(l => scene.remove(l));
      room.neonLines = [];

      // Recalculate boundary bounds (centered around x=10, z=10)
      room.minX = 10 - room.w / 2;
      room.maxX = 10 + room.w / 2;
      room.minZ = 10 - room.d / 2;
      room.maxZ = 10 + room.d / 2;

      // Floor Mesh (placed slightly lower to avoid z-fighting)
      const floorGeo = new THREE.PlaneGeometry(room.w, room.d);
      floorGeo.rotateX(-Math.PI / 2);
      const floorMat = new THREE.MeshStandardMaterial({
        color: 0x1f2937,
        roughness: 0.6,
        metalness: 0.3
      });
      room.floorMesh = new THREE.Mesh(floorGeo, floorMat);
      room.floorMesh.position.set(10, -0.01, 10);
      scene.add(room.floorMesh);

      // Back-Left Wall (at x = minX)
      const wallThickness = 0.4;
      const wallHeight = 8;
      const wallBLGeo = new THREE.BoxGeometry(wallThickness, wallHeight, room.d);
      const wallMat = new THREE.MeshStandardMaterial({
        color: 0x111827,
        transparent: true,
        opacity: 0.75,
        roughness: 0.2,
        metalness: 0.1
      });
      room.wallBackLeft = new THREE.Mesh(wallBLGeo, wallMat);
      room.wallBackLeft.position.set(room.minX - wallThickness / 2, wallHeight / 2, 10);
      scene.add(room.wallBackLeft);

      // Back-Right Wall (at z = minZ)
      const wallBRGeo = new THREE.BoxGeometry(room.w, wallHeight, wallThickness);
      room.wallBackRight = new THREE.Mesh(wallBRGeo, wallMat);
      room.wallBackRight.position.set(10, wallHeight / 2, room.minZ - wallThickness / 2);
      scene.add(room.wallBackRight);

      // Front-Left Railing (at z = maxZ)
      const railHeight = 1;
      const railThickness = 0.2;
      const railGeoX = new THREE.BoxGeometry(room.w, railHeight, railThickness);
      const railMat = new THREE.MeshStandardMaterial({
        color: 0x06b6d4,
        transparent: true,
        opacity: 0.4,
        roughness: 0.1
      });
      room.wallFrontLeft = new THREE.Mesh(railGeoX, railMat);
      room.wallFrontLeft.position.set(10, railHeight / 2, room.maxZ + railThickness / 2);
      scene.add(room.wallFrontLeft);

      // Front-Right Railing (at x = maxX)
      const railGeoZ = new THREE.BoxGeometry(railThickness, railHeight, room.d);
      room.wallFrontRight = new THREE.Mesh(railGeoZ, railMat);
      room.wallFrontRight.position.set(room.maxX + railThickness / 2, railHeight / 2, 10);
      scene.add(room.wallFrontRight);

      // Add Neon Edge Trims
      // Magenta trims on tall walls
      addNeonLine([
        new THREE.Vector3(room.minX, wallHeight, room.maxZ),
        new THREE.Vector3(room.minX, wallHeight, room.minZ),
        new THREE.Vector3(room.maxX, wallHeight, room.minZ)
      ], 0xd946ef);

      // Vertical corner line
      addNeonLine([
        new THREE.Vector3(room.minX, 0, room.minZ),
        new THREE.Vector3(room.minX, wallHeight, room.minZ)
      ], 0xd946ef);

      // Cyan trims on low front railings
      addNeonLine([
        new THREE.Vector3(room.minX, railHeight, room.maxZ),
        new THREE.Vector3(room.maxX, railHeight, room.maxZ),
        new THREE.Vector3(room.maxX, railHeight, room.minZ)
      ], 0x06b6d4);
    }

    function addNeonLine(points, colorHex) {
      const lineGeo = new THREE.BufferGeometry().setFromPoints(points);
      const lineMat = new THREE.LineBasicMaterial({ color: colorHex, linewidth: 2 });
      const line = new THREE.Line(lineGeo, lineMat);
      scene.add(line);
      room.neonLines.push(line);
    }
```

- [ ] **Step 3: Call `updateRoomMeshes()`**

Call `updateRoomMeshes()` in `index.html` after defining the grid setup.
Verify in console that room meshes are loaded with no syntax/compilation errors.

- [ ] **Step 4: Commit**

```bash
git add index.html
git commit -m "feat: setup Space A Room configuration and rendering"
```

---

### Task 2: Obstacles Creation & Bounding Box Outline

**Files:**
- Modify: `index.html`

- [ ] **Step 1: Write `updateObstacleMeshes()`**

Implement the rendering of obstacles (Glass Pillar and Partition Wall) on the grid:

```javascript
    function updateObstacleMeshes() {
      obstacles.forEach(obs => {
        if (obs.mesh) {
          scene.remove(obs.mesh);
          obs.mesh = null;
        }
        if (obs.active) {
          const obsW = obs.maxX - obs.minX;
          const obsD = obs.maxZ - obs.minZ;
          const geo = new THREE.BoxGeometry(obsW, obs.height, obsD);
          const mat = new THREE.MeshStandardMaterial({
            color: obs.color,
            transparent: true,
            opacity: 0.6,
            roughness: 0.2,
            metalness: 0.1
          });
          obs.mesh = new THREE.Mesh(geo, mat);
          obs.mesh.position.set(
            obs.minX + obsW / 2,
            obs.height / 2,
            obs.minZ + obsD / 2
          );
          scene.add(obs.mesh);
        }
      });
    }
```

- [ ] **Step 2: Initialize Bounding Box Outline**

Create the wireframe bounding box indicator for the chair:

```javascript
    function initFootprintOutline() {
      if (footprintBoxOutline) {
        scene.remove(footprintBoxOutline);
      }
      // Chair bounds default size 2x2x2
      const geo = new THREE.BoxGeometry(2, 2, 2);
      const mat = new THREE.MeshBasicMaterial({
        color: 0x10b981,
        wireframe: true,
        transparent: true,
        opacity: 0.8
      });
      footprintBoxOutline = new THREE.Mesh(geo, mat);
      footprintBoxOutline.visible = false;
      scene.add(footprintBoxOutline);
    }
```

- [ ] **Step 3: Update Calls & Verify**

Call `updateObstacleMeshes()` and `initFootprintOutline()` during initial startup.
Verify in browser that both obstacles appear in their correct coordinate slots.

- [ ] **Step 4: Commit**

```bash
git add index.html
git commit -m "feat: add static obstacles and initial chair bounding wireframe"
```

---

### Task 3: Boundary Clamping & Collision Check

**Files:**
- Modify: `index.html`

- [ ] **Step 1: Write `isColliding` function**

Implement coordinate-based intersection checks for obstacles:

```javascript
    function isColliding(x, z, w, d) {
      for (const obs of obstacles) {
        if (!obs.active) continue;
        if (x < obs.maxX && x + w > obs.minX && 
            z < obs.maxZ && z + d > obs.minZ) {
          return true;
        }
      }
      return false;
    }
```

- [ ] **Step 2: Update Clamping in drag-and-drop**

Replace the existing grid clamp logic in `onMouseMove(e)` with Room clamping:

```javascript
      // Clamp target position to keep footprint inside Room floor bounds
      let gridX = Math.floor(rawX);
      let gridZ = Math.floor(rawZ);

      const clampedX = Math.max(room.minX, Math.min(room.maxX - gridW, gridX));
      const clampedZ = Math.max(room.minZ, Math.min(room.maxZ - gridD, gridZ));
```

- [ ] **Step 3: Commit**

```bash
git add index.html
git commit -m "feat: add coordinate-based collision check and room clamping"
```

---

### Task 4: Implement Axis-Aligned Sliding Algorithm

**Files:**
- Modify: `index.html`

- [ ] **Step 1: Write sliding resolution logic**

In `onMouseMove(e)`, replace the position update block with sliding logic:

```javascript
      let finalX = voxelItem.position.x;
      let finalZ = voxelItem.position.z;
      let status = "Moving";

      const proposedCollides = isColliding(clampedX, clampedZ, gridW, gridD);

      if (!proposedCollides) {
        finalX = clampedX;
        finalZ = clampedZ;
        status = (clampedX !== gridX || clampedZ !== gridZ) ? "Clamped" : "Moving";
      } else {
        // Evaluate X-sliding and Z-sliding independently
        const canMoveX = !isColliding(clampedX, finalZ, gridW, gridD);
        const canMoveZ = !isColliding(finalX, clampedZ, gridW, gridD);

        if (canMoveX && !canMoveZ) {
          finalX = clampedX;
          status = "Sliding X";
        } else if (!canMoveX && canMoveZ) {
          finalZ = clampedZ;
          status = "Sliding Z";
        } else if (canMoveX && canMoveZ) {
          // Choose direction based on largest delta
          const dx = Math.abs(clampedX - finalX);
          const dz = Math.abs(clampedZ - finalZ);
          if (dx >= dz) {
            finalX = clampedX;
            status = "Sliding X";
          } else {
            finalZ = clampedZ;
            status = "Sliding Z";
          }
        } else {
          status = "Colliding";
        }
      }

      collisionStatus = status;

      // Update positions
      voxelItem.position.set(finalX, 0, finalZ);
      shadowPlaceholder.position.set(finalX + gridW / 2, 0.01, finalZ + gridD / 2);
```

- [ ] **Step 2: Update Bounding Wireframe feedback**

Update `footprintBoxOutline` color and position dynamically during drag:

```javascript
      if (footprintBoxOutline) {
        footprintBoxOutline.position.set(finalX + gridW / 2, 1, finalZ + gridD / 2);
        footprintBoxOutline.scale.set(gridW, 2, gridD);
        
        if (collisionStatus === "Colliding") {
          footprintBoxOutline.material.color.setHex(0xef4444); // Red
        } else if (collisionStatus === "Clamped") {
          footprintBoxOutline.material.color.setHex(0xf59e0b); // Orange
        } else {
          footprintBoxOutline.material.color.setHex(0x10b981); // Green
        }
      }
```

- [ ] **Step 3: Toggle wireframe visibility on MouseDown/Up**

Update `onMouseDown` to make `footprintBoxOutline.visible = true` and `onMouseUp` to set `footprintBoxOutline.visible = false`.

- [ ] **Step 4: Commit**

```bash
git add index.html
git commit -m "feat: implement axis-aligned collision sliding and wireframe feedback"
```

---

### Task 5: Interactive Glassmorphic Control Sidebar

**Files:**
- Modify: `index.html`

- [ ] **Step 1: Add HTML Sidebar UI**

Inject CSS styles and HTML dashboard in `index.html`:

Modify CSS in `<style>`:
```css
    #dashboard {
      position: absolute;
      top: 16px;
      right: 16px;
      width: 320px;
      background: rgba(30, 41, 59, 0.7);
      backdrop-filter: blur(12px);
      border: 1px solid rgba(255, 255, 255, 0.1);
      border-radius: 12px;
      padding: 16px;
      color: #f8fafc;
      font-family: system-ui, sans-serif;
      box-shadow: 0 10px 25px -5px rgba(0,0,0,0.5);
    }
    #dashboard h2 {
      font-size: 16px;
      margin-top: 0;
      border-bottom: 1px solid rgba(255, 255, 255, 0.1);
      padding-bottom: 8px;
      color: #06b6d4;
    }
    .control-group {
      margin-bottom: 16px;
    }
    .control-group label {
      display: flex;
      justify-content: space-between;
      font-size: 13px;
      margin-bottom: 6px;
      color: #cbd5e1;
    }
    .control-group input[type="range"] {
      width: 100%;
      accent-color: #06b6d4;
    }
    .btn {
      width: 100%;
      background: #06b6d4;
      border: none;
      color: #0f172a;
      padding: 8px;
      border-radius: 6px;
      font-weight: 600;
      cursor: pointer;
      margin-bottom: 8px;
      transition: background 0.2s;
    }
    .btn:hover {
      background: #22d3ee;
    }
    .status-panel {
      background: rgba(0,0,0,0.2);
      border-radius: 6px;
      padding: 10px;
      font-size: 12px;
    }
    .status-row {
      display: flex;
      justify-content: space-between;
      margin-bottom: 4px;
    }
    .status-val {
      font-weight: 600;
      font-family: monospace;
    }
```

Add HTML structure to body:
```html
  <div id="dashboard">
    <h2>Space & Collision Control</h2>
    
    <div class="control-group">
      <label>Room Width (Space A): <span id="val-w">16</span></label>
      <input type="range" id="slide-w" min="10" max="18" value="16" step="2" />
    </div>
    
    <div class="control-group">
      <label>Room Depth (Space A): <span id="val-d">16</span></label>
      <input type="range" id="slide-d" min="10" max="18" value="16" step="2" />
    </div>

    <div class="control-group" style="display: flex; gap: 16px;">
      <label style="margin: 0;"><input type="checkbox" id="chk-pillar" checked /> Glass Pillar</label>
      <label style="margin: 0;"><input type="checkbox" id="chk-divider" checked /> Partition Wall</label>
    </div>

    <div class="control-group">
      <button class="btn" id="btn-rotate">🔄 Rotate Chair (90°)</button>
    </div>

    <div class="status-panel">
      <div class="status-row">
        <span>Chair Coordinates:</span>
        <span class="status-val" id="stat-coord">(0, 0)</span>
      </div>
      <div class="status-row">
        <span>Collision State:</span>
        <span class="status-val" id="stat-collision" style="color: #10b981;">Idle</span>
      </div>
    </div>
  </div>
```

- [ ] **Step 2: Bind UI listeners**

Register change listeners for sliders, checkboxes, and buttons:

```javascript
    // Bind UI listeners
    document.getElementById("slide-w").addEventListener("input", (e) => {
      const val = parseInt(e.target.value);
      room.w = val;
      document.getElementById("val-w").innerText = val;
      updateRoomMeshes();
      clampChairToRoom();
    });

    document.getElementById("slide-d").addEventListener("input", (e) => {
      const val = parseInt(e.target.value);
      room.d = val;
      document.getElementById("val-d").innerText = val;
      updateRoomMeshes();
      clampChairToRoom();
    });

    document.getElementById("chk-pillar").addEventListener("change", (e) => {
      obstacles[0].active = e.target.checked;
      updateObstacleMeshes();
      clampChairToRoom();
    });

    document.getElementById("chk-divider").addEventListener("change", (e) => {
      obstacles[1].active = e.target.checked;
      updateObstacleMeshes();
      clampChairToRoom();
    });

    document.getElementById("btn-rotate").addEventListener("click", () => {
      rotateChair();
    });
```

- [ ] **Step 3: Implement `clampChairToRoom()`**

Implement room boundary clamping helper when room size/obstacles shrink:

```javascript
    function clampChairToRoom() {
      if (!voxelItem) return;
      const w = voxelItem.userData.gridUnits.w;
      const d = voxelItem.userData.gridUnits.d;

      let cx = voxelItem.position.x;
      let cz = voxelItem.position.z;

      cx = Math.max(room.minX, Math.min(room.maxX - w, cx));
      cz = Math.max(room.minZ, Math.min(room.maxZ - d, cz));

      // Resolve collision if clamped pos overlaps obstacles
      if (isColliding(cx, cz, w, d)) {
        const fallback = findNearestValidPosition(cx, cz, w, d);
        if (fallback) {
          cx = fallback.x;
          cz = fallback.z;
        }
      }

      voxelItem.position.set(cx, 0, cz);
      shadowPlaceholder.position.set(cx + w / 2, 0.01, cz + d / 2);
      updateStatusUI();
    }

    function findNearestValidPosition(startX, startZ, w, d) {
      for (let r = 1; r < 10; r++) {
        for (let dx = -r; dx <= r; dx++) {
          for (let dz = -r; dz <= r; dz++) {
            if (Math.abs(dx) !== r && Math.abs(dz) !== r) continue;
            const tx = startX + dx;
            const tz = startZ + dz;
            if (tx >= room.minX && tx + w <= room.maxX &&
                tz >= room.minZ && tz + d <= room.maxZ) {
              if (!isColliding(tx, tz, w, d)) {
                return { x: tx, z: tz };
              }
            }
          }
        }
      }
      return null;
    }
```

- [ ] **Step 4: Implement chair rotation**

Modify `createVoxelMesh` to support group structure:
```javascript
      const group = new THREE.Group();
      
      const meshGroup = new THREE.Group();
      meshGroup.name = "meshGroup";
      meshGroup.add(mesh);
      group.add(meshGroup);

      group.userData.gridUnits = { w: data.gridUnits.w, d: data.gridUnits.d };
      group.userData.originalW = data.gridUnits.w;
      group.userData.originalD = data.gridUnits.d;
```

Implement `rotateChair` logic:
```javascript
    function rotateChair() {
      if (!voxelItem) return;
      rotationState = (rotationState + 1) % 4;

      const originalW = voxelItem.userData.originalW;
      const originalD = voxelItem.userData.originalD;

      const isRotated = (rotationState % 2 === 1);
      const w = isRotated ? originalD : originalW;
      const d = isRotated ? originalW : originalD;

      voxelItem.userData.gridUnits.w = w;
      voxelItem.userData.gridUnits.d = d;

      const meshGroup = voxelItem.getObjectByName("meshGroup");
      if (meshGroup) {
        meshGroup.position.set(w / 2, 0, d / 2);
        meshGroup.rotation.y = -rotationState * Math.PI / 2;
        meshGroup.children[0].position.set(-originalW / 2, 0, -originalD / 2);
      }

      shadowPlaceholder.scale.set(w, 1, d);
      clampChairToRoom();
    }
```

- [ ] **Step 5: Write Status UI update**

Create a helper function to update HTML status indicators:

```javascript
    function updateStatusUI() {
      if (!voxelItem) return;
      document.getElementById("stat-coord").innerText = `(${voxelItem.position.x}, ${voxelItem.position.z})`;
      const statElem = document.getElementById("stat-collision");
      statElem.innerText = collisionStatus;
      if (collisionStatus === "Colliding") {
        statElem.style.color = "#ef4444";
      } else if (collisionStatus === "Clamped") {
        statElem.style.color = "#f59e0b";
      } else {
        statElem.style.color = "#10b981";
      }
    }
```

Ensure this is called at the end of `onMouseMove`, `onMouseUp`, and `clampChairToRoom`.

- [ ] **Step 6: Commit**

```bash
git add index.html
git commit -m "feat: integrate glassmorphic control sidebar and chair rotation logic"
```
