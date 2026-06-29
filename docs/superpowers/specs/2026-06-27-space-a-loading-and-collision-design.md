# Design Specification: Space A Room Loading & Boundary Collision Detection

This document specifies the design for introducing **Space A** (the Room shell and its boundaries) to the environment and implementing **Space B** (the chair) drag-and-drop boundary clamping and obstacle collision detection with smooth sliding resolution.

---

## 1. Objectives & Requirements
* **Load Space A Room Frame**: Render a customizable room shell (floor and walls) at the center of the grid coordinate system.
* **Clamping boundaries**: Ensure the dragged chair (Space B) cannot leave the room floor area.
* **Collision Detection**: Prevent the chair from overlapping with room obstacles (e.g. partition walls, pillars).
* **Sliding Interaction**: When the chair is dragged against a wall or obstacle, it should slide along the free axis rather than getting stuck.
* **Dynamic Customization**: Add a glassmorphic sidebar UI to adjust room dimensions, toggle obstacles, rotate the chair, and monitor real-time collision status.

---

## 2. Geometry & Coordinate Mapping

The environment is a grid of size `20x20` cells (coordinates `0` to `20`).

### Space A: Room Coordinates & Components
* **Room Boundary (`room`)**:
  By default, the room occupies a `16x16` region centered on the `20x20` grid:
  - `minX = 2`, `maxX = 18`
  - `minZ = 2`, `maxZ = 18`
* **Room Components**:
  * **Floor**: A flat mesh spanning `[minX, maxX]` in X and `[minZ, maxZ]` in Z.
  * **Tall Back-Left Wall**: Placed at `x = minX`, spanning `z: [minZ, maxZ]`, height = `8`.
  * **Tall Back-Right Wall**: Placed at `z = minZ`, spanning `x: [minX, maxX]`, height = `8`.
  * **Low Front-Left Railing**: Placed at `z = maxZ`, spanning `x: [minX, maxX]`, height = `1` (low glass rail to prevent camera obstruction).
  * **Low Front-Right Railing**: Placed at `x = maxX`, spanning `z: [minZ, maxZ]`, height = `1` (low glass rail).

### Obstacles (Inner Walls & Pillars)
* **Obstacle 1: Glass Pillar**
  - Footprint: `x: [7, 9]`, `z: [7, 9]` (Size `2x2`)
  - Height: `8`
  - Appearance: Semi-transparent cyan neon column.
* **Obstacle 2: Partition Wall**
  - Footprint: `x: [12, 13]`, `z: [10, 14]` (Size `1x4`)
  - Height: `4`
  - Appearance: Frosted glass panel.

---

## 3. Interaction & Collision Algorithm

The chair's bounding footprint is `w` (width) and `d` (depth), and its position is `(gridX, gridZ)`.

### 1. Clamping to Room Bounds
The chair footprint `[gridX, gridX + w]` and `[gridZ, gridZ + d]` must lie entirely within the room's floor bounds:
$$\text{clampedX} = \max(\text{room.minX}, \min(\text{room.maxX} - w, \text{targetX}))$$
$$\text{clampedZ} = \max(\text{room.minZ}, \min(\text{room.maxZ} - d, \text{targetZ}))$$

### 2. AABB Collision Check
An overlap check determines if the chair's footprint overlaps with any active obstacle:
```javascript
function isColliding(x, z, w, d) {
  for (const obs of obstacles) {
    if (!obs.active) continue;
    // Overlap occurs if the projections overlap on both axes:
    if (x < obs.maxX && x + w > obs.minX && 
        z < obs.maxZ && z + d > obs.minZ) {
      return true;
    }
  }
  return false;
}
```

### 3. Axis-Aligned Sliding Resolution
When dragging the chair to a target coordinate `(clampedX, clampedZ)` that is blocked:
1. **Try X-only movement**: Check if `(clampedX, currentZ)` is free of collision. If yes, move to `(clampedX, currentZ)`.
2. **Try Z-only movement**: Check if `(currentX, clampedZ)` is free of collision. If yes, move to `(currentX, clampedZ)`.
3. **Dual Axis free (but combined is blocked)**: If both X-only and Z-only moves are valid (e.g. hitting a corner diagonal), choose the direction with the larger cursor movement delta.
4. **Otherwise**: Keep the position at `(currentX, currentZ)`.

---

## 4. UI Dashboard & Aesthetics
A sidebar panel on the right side of the screen allows testing configurations in real-time:
* **Sliders**: Room Width (`10` to `18`), Room Depth (`10` to `18`). Adjusting these dynamically resizes the floor mesh, repositions the walls, and recalculates room boundaries.
* **Toggles**: Toggle activation of **Glass Pillar** and **Partition Wall** on/off.
* **Rotation**: Rotate the chair 90° about its footprint center, dynamically swapping footprint `w` and `d`.
* **State Monitors**: Visual displays showing current snapped coordinates and collision status.
* **AABB Bounding Box Outline**: A wireframe cube drawn around the chair's footprint that dynamically changes color:
  - **Green**: Safe / free movement.
  - **Orange**: Clamped at room boundary.
  - **Red**: Blocked by obstacle collision.

---

## 5. Test Checklist
* **Clamp Test**: Verify the chair cannot be dragged outside the low glass railings or back walls.
* **Obstacle Test**: Verify the chair cannot overlap the central pillar or the partition wall.
* **Sliding Test**: Drag the chair diagonally into the partition wall and verify it slides smoothly along its edge.
* **Resize Test**: Decrease room size via sliders and verify the chair is automatically pushed inside the new boundaries if it becomes out of bounds.
* **Rotation Test**: Rotate the chair near walls/obstacles and verify it snaps to a valid nearby cell if the rotation causes a collision.
