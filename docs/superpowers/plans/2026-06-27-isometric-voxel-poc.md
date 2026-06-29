# Voxelized Isometric Space & Drag-and-Drop System PoC Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a Proof of Concept (PoC) showing an offline Python voxelization script and a Web-based Three.js isometric renderer with drag-and-drop snapping inside a 20x20 room.

**Architecture:** Use Python with `trimesh` (or basic coordinate discretization) to export mesh data into a custom JSON schema. The Three.js frontend loads this JSON and renders the voxel model using `THREE.InstancedMesh` with OrthographicCamera, handling mouse drag-and-drop with snapping on a 20x20 grid.

**Tech Stack:** Python 3, `trimesh`, `numpy`, HTML5, CSS, Three.js (via CDN/ES modules).

---

## File Structure
- `voxelizer.py`: The Python script that voxelizes a 3D mesh and exports the voxel JSON.
- `test_voxelizer.py`: Pytest file validating the voxelization logic.
- `index.html`: The web app containing the Three.js isometric viewport, grid renderer, and drag-and-drop system.
- `server.py`: A lightweight python web server to serve the local files and mock voxel data to bypass CORS issues.

---

### Task 1: Python Voxelization Logic

**Files:**
- Create: `voxelizer.py`
- Test: `test_voxelizer.py`

- [ ] **Step 1: Write the failing test**
  Create `test_voxelizer.py` to assert that voxelization produces a JSON file with correct structure and resolution.
  ```python
  import os
  import json
  import pytest
  from voxelizer import voxelize_mesh

  def test_voxelize_mock_data():
      # Create a simple OBJ file containing a single cube (8 vertices, 12 faces)
      obj_content = (
          "v 0 0 0\n"
          "v 1 0 0\n"
          "v 1 1 0\n"
          "v 0 1 0\n"
          "v 0 0 1\n"
          "v 1 0 1\n"
          "v 1 1 1\n"
          "v 0 1 1\n"
          "f 1 2 3 4\n"
          "f 5 6 7 8\n"
          "f 1 2 6 5\n"
          "f 2 3 7 6\n"
          "f 3 4 8 7\n"
          "f 4 1 5 8\n"
      )
      mesh_path = "temp_cube.obj"
      output_json_path = "temp_voxels.json"
      
      with open(mesh_path, "w") as f:
          f.write(obj_content)
          
      try:
          voxelize_mesh(mesh_path, output_json_path, resolution=4, grid_w=1, grid_d=1)
          
          assert os.path.exists(output_json_path)
          with open(output_json_path, "r") as f:
              data = json.load(f)
              
          assert data["name"] == "Voxelized Model"
          assert data["resolution"] == 4
          assert data["gridUnits"]["w"] == 1
          assert data["gridUnits"]["d"] == 1
          assert len(data["voxels"]) > 0
          assert "x" in data["voxels"][0]
          assert "y" in data["voxels"][0]
          assert "z" in data["voxels"][0]
          assert "color" in data["voxels"][0]
      finally:
          if os.path.exists(mesh_path):
              os.remove(mesh_path)
          if os.path.exists(output_json_path):
              os.remove(output_json_path)
  ```

- [ ] **Step 2: Run test to verify it fails**
  Run: `pytest test_voxelizer.py`
  Expected: FAIL (ImportError: cannot import name 'voxelize_mesh' from 'voxelizer')

- [ ] **Step 3: Write minimal implementation**
  Create `voxelizer.py` using `trimesh` to perform voxelization and output JSON format.
  ```python
  import json
  import numpy as np
  import trimesh

  def voxelize_mesh(mesh_path, output_json_path, resolution=16, grid_w=2, grid_d=2):
      # Load the mesh
      mesh = trimesh.load(mesh_path)
      
      # If it's a scene, extract the main geometry
      if isinstance(mesh, trimesh.Scene):
          if len(mesh.geometry) > 0:
              mesh = list(mesh.geometry.values())[0]
          else:
              raise ValueError("Scene contains no geometry")
              
      # Normalize mesh bounds to [0, 1]
      bounds = mesh.bounds
      size = bounds[1] - bounds[0]
      max_dim = max(size)
      if max_dim > 0:
          mesh.apply_translation(-bounds[0] - size/2.0)
          mesh.apply_scale(1.0 / max_dim)
          mesh.apply_translation(np.array([0.5, 0.5, 0.5]))
          
      # Voxelize the mesh
      voxel_grid = mesh.voxelized(pitch=1.0/resolution)
      
      # Extract filled indices
      filled_indices = voxel_grid.encoding.sparse
      
      voxels_list = []
      for idx in filled_indices:
          # Simple default color for PoC, or sample from texture if available
          color = "#8b5a2b"
          voxels_list.append({
              "x": int(idx[0]),
              "y": int(idx[1]),
              "z": int(idx[2]),
              "color": color
          })
          
      output_data = {
          "name": "Voxelized Model",
          "resolution": resolution,
          "boundingBox": {
              "width": float(size[0]),
              "height": float(size[1]),
              "depth": float(size[2])
          },
          "gridUnits": {
              "w": grid_w,
              "d": grid_d
          },
          "voxels": voxels_list
      }
      
      with open(output_json_path, "w") as f:
          json.dump(output_data, f, indent=2)
  ```

- [ ] **Step 4: Run test to verify it passes**
  Run: `pytest test_voxelizer.py`
  Expected: PASS

- [ ] **Step 5: Commit**
  ```bash
  git add voxelizer.py test_voxelizer.py
  git commit -m "feat: implement python voxelization script and tests"
  ```

---

### Task 2: Setup Web Server & Three.js Isometric Base

**Files:**
- Create: `server.py`
- Create: `index.html`

- [ ] **Step 1: Write static server script**
  Create `server.py` to run a lightweight server serving current files.
  ```python
  import http.server
  import socketserver
  import sys

  PORT = 8000

  class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
      # Ensure CORS is allowed for local test JSON loading
      def end_headers(self):
          self.send_header('Access-Control-Allow-Origin', '*')
          super().end_headers()

  if __name__ == "__main__":
      Handler = MyHTTPRequestHandler
      with socketserver.TCPServer(("", PORT), Handler) as httpd:
          print(f"Serving HTTP on port {PORT}...", flush=True)
          try:
              httpd.serve_forever()
          except KeyboardInterrupt:
              print("\nKeyboard interrupt received, exiting.")
              sys.exit(0)
  ```

- [ ] **Step 2: Create index.html with baseline Isometric View**
  Create `index.html` setting up the CSS styling, Orthographic Camera, Lights, and a 20x20 Grid Helper.
  ```html
  <!DOCTYPE html>
  <html lang="vi">
  <head>
      <meta charset="UTF-8">
      <title>Isometric Voxel Editor PoC</title>
      <style>
          body {
              margin: 0;
              padding: 0;
              overflow: hidden;
              background: #111;
              color: #eee;
              font-family: sans-serif;
          }
          #canvas-container {
              width: 100vw;
              height: 100vh;
          }
          #ui-overlay {
              position: absolute;
              top: 20px;
              left: 20px;
              pointer-events: none;
              background: rgba(0, 0, 0, 0.7);
              padding: 15px;
              border-radius: 8px;
              border: 1px solid #444;
          }
          h1 {
              margin: 0 0 10px 0;
              font-size: 1.2rem;
          }
      </style>
      <script type="importmap">
          {
              "imports": {
                  "three": "https://unpkg.com/three@0.160.0/build/three.module.js",
                  "three/addons/": "https://unpkg.com/three@0.160.0/examples/jsm/"
              }
          }
      </script>
  </head>
  <body>
      <div id="canvas-container"></div>
      <div id="ui-overlay">
          <h1>Isometric Voxel Room (PoC)</h1>
          <div>Kéo thả Item B (khối voxel) để trượt trên sàn.</div>
      </div>

      <script type="module">
          import * as THREE from 'three';

          let scene, camera, renderer;
          let gridHelper;

          function init() {
              const container = document.getElementById('canvas-container');
              
              // 1. Setup Scene
              scene = new THREE.Scene();
              scene.background = new THREE.Color(0x1a1a1a);

              // 2. Setup Orthographic Camera for Isometric View
              const aspect = window.innerWidth / window.innerHeight;
              const d = 15;
              camera = new THREE.OrthographicCamera(-d * aspect, d * aspect, d, -d, 1, 1000);
              camera.position.set(20, 20, 20);
              camera.lookAt(0, 0, 0);

              // 3. Setup Renderer
              renderer = new THREE.WebGLRenderer({ antialias: true });
              renderer.setSize(window.innerWidth, window.innerHeight);
              renderer.shadowMap.enabled = true;
              container.appendChild(renderer.domElement);

              // 4. Setup Lighting
              const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
              scene.add(ambientLight);

              const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
              dirLight.position.set(20, 40, 20);
              dirLight.castShadow = true;
              scene.add(dirLight);

              // 5. Setup 20x20 Grid Helper (aligned with whole cells on XZ plane)
              // Each cell is 1 unit. Size is 20. Grid helper is centered at (10, 0, 10) to start at 0,0
              gridHelper = new THREE.GridHelper(20, 20, 0x4f46e5, 0x444444);
              gridHelper.position.set(10, 0, 10);
              scene.add(gridHelper);

              window.addEventListener('resize', onWindowResize);
              animate();
          }

          function onWindowResize() {
              const aspect = window.innerWidth / window.innerHeight;
              const d = 15;
              camera.left = -d * aspect;
              camera.right = d * aspect;
              camera.top = d;
              camera.bottom = -d;
              camera.updateProjectionMatrix();
              renderer.setSize(window.innerWidth, window.innerHeight);
          }

          function animate() {
              requestAnimationFrame(animate);
              renderer.render(scene, camera);
          }

          init();
      </script>
  </body>
  </html>
  ```

- [ ] **Step 3: Run the web server and verify baseline view**
  Run: `python3 server.py` in background, and open `http://localhost:8000` in browser.
  Expected: A dark background with a blue/grey 20x20 grid rendering in isometric perspective.

- [ ] **Step 4: Commit**
  ```bash
  git add server.py index.html
  git commit -m "feat: setup static file server and base isometric scene"
  ```

---

### Task 3: Load Voxel JSON and Render via InstancedMesh

**Files:**
- Create: `itemB_voxels.json` (mock data for client testing)
- Modify: `index.html`

- [ ] **Step 1: Create mockup voxel JSON file**
  Create `itemB_voxels.json` in the root of the project to represent a voxelized chair model for client testing:
  ```json
  {
    "name": "Mock Voxel Chair",
    "resolution": 8,
    "boundingBox": {
      "width": 2.0,
      "height": 2.0,
      "depth": 2.0
    },
    "gridUnits": {
      "w": 2,
      "d": 2
    },
    "voxels": [
      {"x": 0, "y": 0, "z": 0, "color": "#8b5a2b"},
      {"x": 7, "y": 0, "z": 0, "color": "#8b5a2b"},
      {"x": 0, "y": 0, "z": 7, "color": "#8b5a2b"},
      {"x": 7, "y": 0, "z": 7, "color": "#8b5a2b"},
      {"x": 0, "y": 3, "z": 0, "color": "#ffd700"},
      {"x": 1, "y": 3, "z": 0, "color": "#ffd700"},
      {"x": 2, "y": 3, "z": 0, "color": "#ffd700"},
      {"x": 3, "y": 3, "z": 0, "color": "#ffd700"},
      {"x": 4, "y": 3, "z": 0, "color": "#ffd700"},
      {"x": 5, "y": 3, "z": 0, "color": "#ffd700"},
      {"x": 6, "y": 3, "z": 0, "color": "#ffd700"},
      {"x": 7, "y": 3, "z": 0, "color": "#ffd700"},
      {"x": 0, "y": 3, "z": 1, "color": "#ffd700"},
      {"x": 7, "y": 3, "z": 1, "color": "#ffd700"},
      {"x": 0, "y": 3, "z": 2, "color": "#ffd700"},
      {"x": 7, "y": 3, "z": 2, "color": "#ffd700"},
      {"x": 0, "y": 3, "z": 3, "color": "#ffd700"},
      {"x": 7, "y": 3, "z": 3, "color": "#ffd700"},
      {"x": 0, "y": 3, "z": 4, "color": "#ffd700"},
      {"x": 7, "y": 3, "z": 4, "color": "#ffd700"},
      {"x": 0, "y": 3, "z": 5, "color": "#ffd700"},
      {"x": 7, "y": 3, "z": 5, "color": "#ffd700"},
      {"x": 0, "y": 3, "z": 6, "color": "#ffd700"},
      {"x": 7, "y": 3, "z": 6, "color": "#ffd700"},
      {"x": 0, "y": 3, "z": 7, "color": "#ffd700"},
      {"x": 1, "y": 3, "z": 7, "color": "#ffd700"},
      {"x": 2, "y": 3, "z": 7, "color": "#ffd700"},
      {"x": 3, "y": 3, "z": 7, "color": "#ffd700"},
      {"x": 4, "y": 3, "z": 7, "color": "#ffd700"},
      {"x": 5, "y": 3, "z": 7, "color": "#ffd700"},
      {"x": 6, "y": 3, "z": 7, "color": "#ffd700"},
      {"x": 7, "y": 3, "z": 7, "color": "#ffd700"},
      {"x": 0, "y": 4, "z": 7, "color": "#ffd700"},
      {"x": 7, "y": 4, "z": 7, "color": "#ffd700"},
      {"x": 0, "y": 5, "z": 7, "color": "#ffd700"},
      {"x": 7, "y": 5, "z": 7, "color": "#ffd700"},
      {"x": 0, "y": 6, "z": 7, "color": "#ffd700"},
      {"x": 7, "y": 6, "z": 7, "color": "#ffd700"},
      {"x": 0, "y": 7, "z": 7, "color": "#ffd700"},
      {"x": 7, "y": 7, "z": 7, "color": "#ffd700"}
    ]
  }
  ```

- [ ] **Step 2: Update index.html to fetch and render voxels using InstancedMesh**
  Insert the JSON loading and InstancedMesh creation logic.
  ```html
  <!-- Modify script inside index.html -->
  <script type="module">
      import * as THREE from 'three';

      let scene, camera, renderer;
      let gridHelper;
      let voxelItem = null; // Container for our active draggable item

      function init() {
          const container = document.getElementById('canvas-container');
          
          scene = new THREE.Scene();
          scene.background = new THREE.Color(0x1a1a1a);

          const aspect = window.innerWidth / window.innerHeight;
          const d = 15;
          camera = new THREE.OrthographicCamera(-d * aspect, d * aspect, d, -d, 1, 1000);
          camera.position.set(20, 20, 20);
          camera.lookAt(0, 0, 0);

          renderer = new THREE.WebGLRenderer({ antialias: true });
          renderer.setSize(window.innerWidth, window.innerHeight);
          renderer.shadowMap.enabled = true;
          container.appendChild(renderer.domElement);

          const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
          scene.add(ambientLight);

          const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
          dirLight.position.set(20, 40, 20);
          dirLight.castShadow = true;
          scene.add(dirLight);

          gridHelper = new THREE.GridHelper(20, 20, 0x4f46e5, 0x444444);
          gridHelper.position.set(10, 0, 10);
          scene.add(gridHelper);

          loadVoxelItem('itemB_voxels.json');

          window.addEventListener('resize', onWindowResize);
          animate();
      }

      function loadVoxelItem(url) {
          fetch(url)
              .then(res => res.json())
              .then(data => {
                  createVoxelMesh(data);
              })
              .catch(err => console.error("Không thể load file voxel:", err));
      }

      function createVoxelMesh(data) {
          if (voxelItem) {
              scene.remove(voxelItem);
          }

          const resolution = data.resolution;
          const gridW = data.gridUnits.w;
          const gridD = data.gridUnits.d;
          
          // Outer dimensions of the voxel group match the floor grid units
          const voxelSize = 1.0 / (resolution / Math.max(gridW, gridD));

          // InstancedMesh
          const geometry = new THREE.BoxGeometry(voxelSize * 0.95, voxelSize * 0.95, voxelSize * 0.95);
          const material = new THREE.MeshStandardMaterial({
              roughness: 0.7,
              metalness: 0.1
          });

          const instancedMesh = new THREE.InstancedMesh(geometry, material, data.voxels.length);
          instancedMesh.castShadow = true;
          instancedMesh.receiveShadow = true;

          const dummy = new THREE.Object3D();
          data.voxels.forEach((voxel, i) => {
              // Position relative to bottom-left corner anchor
              const px = voxel.x * voxelSize + voxelSize / 2;
              const py = voxel.y * voxelSize + voxelSize / 2;
              const pz = voxel.z * voxelSize + voxelSize / 2;
              
              dummy.position.set(px, py, pz);
              dummy.updateMatrix();
              instancedMesh.setMatrixAt(i, dummy.matrix);

              const color = new THREE.Color(voxel.color);
              instancedMesh.setColorAt(i, color);
          });

          instancedMesh.instanceMatrix.needsUpdate = true;
          instancedMesh.instanceColor.needsUpdate = true;

          // Wrap inside a Group for easier positioning and metadata retention
          voxelItem = new THREE.Group();
          voxelItem.add(instancedMesh);
          voxelItem.userData = {
              gridUnits: data.gridUnits
          };
          
          // Initial position on grid
          voxelItem.position.set(0, 0, 0);
          scene.add(voxelItem);
      }

      function onWindowResize() {
          const aspect = window.innerWidth / window.innerHeight;
          const d = 15;
          camera.left = -d * aspect;
          camera.right = d * aspect;
          camera.top = d;
          camera.bottom = -d;
          camera.updateProjectionMatrix();
          renderer.setSize(window.innerWidth, window.innerHeight);
      }

      function animate() {
          requestAnimationFrame(animate);
          renderer.render(scene, camera);
      }

      init();
  </script>
  ```

- [ ] **Step 3: Open browser and verify voxel rendering**
  Refresh browser on `http://localhost:8000`.
  Expected: A small 3D voxel chair is rendered at grid position (0,0) on the floor plane.

- [ ] **Step 4: Commit**
  ```bash
  git add itemB_voxels.json index.html
  git commit -m "feat: render voxel models from JSON using InstancedMesh"
  ```

---

### Task 4: Snapping Drag-and-Drop Implementation

**Files:**
- Modify: `index.html`

- [ ] **Step 1: Implement Interaction Listeners and Snapping Equations**
  Insert raycaster, mouse listeners, and floor grid snapping algorithm inside `index.html`.
  ```html
  <!-- Modify script inside index.html -->
  <script type="module">
      import * as THREE from 'three';

      let scene, camera, renderer;
      let gridHelper;
      let voxelItem = null;

      // Interaction Variables
      const raycaster = new THREE.Raycaster();
      const mouse = new THREE.Vector2();
      const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0); // XZ plane at Y=0
      let isDragging = false;
      
      // Visual Snapped Box Projection Helper
      let shadowPlaceholder = null;

      function init() {
          const container = document.getElementById('canvas-container');
          
          scene = new THREE.Scene();
          scene.background = new THREE.Color(0x1a1a1a);

          const aspect = window.innerWidth / window.innerHeight;
          const d = 15;
          camera = new THREE.OrthographicCamera(-d * aspect, d * aspect, d, -d, 1, 1000);
          camera.position.set(20, 20, 20);
          camera.lookAt(0, 0, 0);

          renderer = new THREE.WebGLRenderer({ antialias: true });
          renderer.setSize(window.innerWidth, window.innerHeight);
          renderer.shadowMap.enabled = true;
          container.appendChild(renderer.domElement);

          const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
          scene.add(ambientLight);

          const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
          dirLight.position.set(20, 40, 20);
          dirLight.castShadow = true;
          scene.add(dirLight);

          gridHelper = new THREE.GridHelper(20, 20, 0x4f46e5, 0x444444);
          gridHelper.position.set(10, 0, 10);
          scene.add(gridHelper);

          // Add shadow placeholder mesh to highlight snapping footprint
          const placeholderGeo = new THREE.PlaneGeometry(1, 1);
          placeholderGeo.rotateX(-Math.PI / 2);
          const placeholderMat = new THREE.MeshBasicMaterial({
              color: 0x4f46e5,
              transparent: true,
              opacity: 0.3,
              side: THREE.DoubleSide
          });
          shadowPlaceholder = new THREE.Mesh(placeholderGeo, placeholderMat);
          shadowPlaceholder.position.set(0, 0.01, 0); // Sit slightly above grid to avoid z-fighting
          shadowPlaceholder.visible = false;
          scene.add(shadowPlaceholder);

          loadVoxelItem('itemB_voxels.json');

          // Event Listeners for Interaction
          window.addEventListener('mousedown', onMouseDown);
          window.addEventListener('mousemove', onMouseMove);
          window.addEventListener('mouseup', onMouseUp);
          window.addEventListener('resize', onWindowResize);
          
          animate();
      }

      function loadVoxelItem(url) {
          fetch(url)
              .then(res => res.json())
              .then(data => {
                  createVoxelMesh(data);
              })
              .catch(err => console.error("Không thể load file voxel:", err));
      }

      function createVoxelMesh(data) {
          if (voxelItem) {
              scene.remove(voxelItem);
          }

          const resolution = data.resolution;
          const gridW = data.gridUnits.w;
          const gridD = data.gridUnits.d;
          
          const voxelSize = 1.0 / (resolution / Math.max(gridW, gridD));

          const geometry = new THREE.BoxGeometry(voxelSize * 0.95, voxelSize * 0.95, voxelSize * 0.95);
          const material = new THREE.MeshStandardMaterial({
              roughness: 0.7,
              metalness: 0.1
          });

          const instancedMesh = new THREE.InstancedMesh(geometry, material, data.voxels.length);
          instancedMesh.castShadow = true;
          instancedMesh.receiveShadow = true;

          const dummy = new THREE.Object3D();
          data.voxels.forEach((voxel, i) => {
              const px = voxel.x * voxelSize + voxelSize / 2;
              const py = voxel.y * voxelSize + voxelSize / 2;
              const pz = voxel.z * voxelSize + voxelSize / 2;
              
              dummy.position.set(px, py, pz);
              dummy.updateMatrix();
              instancedMesh.setMatrixAt(i, dummy.matrix);

              const color = new THREE.Color(voxel.color);
              instancedMesh.setColorAt(i, color);
          });

          instancedMesh.instanceMatrix.needsUpdate = true;
          instancedMesh.instanceColor.needsUpdate = true;

          voxelItem = new THREE.Group();
          voxelItem.add(instancedMesh);
          voxelItem.userData = {
              gridUnits: data.gridUnits
          };
          
          voxelItem.position.set(0, 0, 0);
          scene.add(voxelItem);

          // Update footprint size for placeholder
          shadowPlaceholder.scale.set(gridW, 1, gridD);
      }

      function getIntersectionPoint(e) {
          mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
          mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;
          
          raycaster.setFromCamera(mouse, camera);
          
          const intersectionPoint = new THREE.Vector3();
          if (raycaster.ray.intersectPlane(plane, intersectionPoint)) {
              return intersectionPoint;
          }
          return null;
      }

      function onMouseDown(e) {
          if (!voxelItem) return;
          
          mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
          mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;
          raycaster.setFromCamera(mouse, camera);
          
          const intersects = raycaster.intersectObjects(voxelItem.children);
          if (intersects.length > 0) {
              isDragging = true;
              shadowPlaceholder.visible = true;
          }
      }

      function onMouseMove(e) {
          if (!isDragging || !voxelItem) return;

          const point = getIntersectionPoint(e);
          if (point) {
              const gridW = voxelItem.userData.gridUnits.w;
              const gridD = voxelItem.userData.gridUnits.d;

              // Grid snapping math: Snapping from corner coordinates
              // Adjust offset so mouse points close to object anchor
              const rawX = point.x - gridW / 2;
              const rawZ = point.z - gridD / 2;
              
              const gridX = Math.floor(rawX);
              const gridZ = Math.floor(rawZ);

              // Boundary clamp
              const minX = 0;
              const maxX = 20 - gridW;
              const minZ = 0;
              const maxZ = 20 - gridD;

              const snappedX = Math.max(minX, Math.min(gridX, maxX));
              const snappedZ = Math.max(minZ, Math.min(gridZ, maxZ));

              // Update item and shadow positions
              voxelItem.position.set(snappedX, 0, snappedZ);
              shadowPlaceholder.position.set(snappedX + gridW / 2, 0.01, snappedZ + gridD / 2);
          }
      }

      function onMouseUp() {
          isDragging = false;
          if (shadowPlaceholder) {
              shadowPlaceholder.visible = false;
          }
      }

      function onWindowResize() {
          const aspect = window.innerWidth / window.innerHeight;
          const d = 15;
          camera.left = -d * aspect;
          camera.right = d * aspect;
          camera.top = d;
          camera.bottom = -d;
          camera.updateProjectionMatrix();
          renderer.setSize(window.innerWidth, window.innerHeight);
      }

      function animate() {
          requestAnimationFrame(animate);
          renderer.render(scene, camera);
      }

      init();
  </script>
  ```

- [ ] **Step 2: Test drag and drop interaction**
  Open browser and drag the chair.
  Expected: Click and hold on the chair model, move the cursor, verify that it snaps cleanly to the 20x20 grid, cannot be dragged beyond limits `[0, 20]`, and that the visual purple shadow indicates its floor footprint.

- [ ] **Step 3: Commit**
  ```bash
  git add index.html
  git commit -m "feat: add drag-and-drop mechanics with snapping on 20x20 grid"
  ```
