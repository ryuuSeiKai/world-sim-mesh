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

  select(id) { this.selectedId = id; }
  deselect() { this.selectedId = null; }
  getSelected() { return this.items.find(i => i.id === this.selectedId) || null; }
  getAll() { return this.items; }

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
