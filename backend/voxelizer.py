import os
import numpy as np
import trimesh


def voxelize_mesh(mesh_path: str, resolution: int = 16) -> dict:
    loaded = trimesh.load(mesh_path)
    if isinstance(loaded, trimesh.Scene):
        geometries = list(loaded.geometry.values())
        if not geometries:
            raise ValueError(f"No geometry found in scene: {mesh_path}")
        mesh = geometries[0]
    else:
        mesh = loaded

    centroid = mesh.bounding_box.centroid
    mesh.apply_translation(-centroid)
    extents = mesh.bounding_box.extents
    max_dim = max(extents)
    if max_dim > 0:
        mesh.apply_scale(1.0 / max_dim)
    mesh.apply_translation([0.5, 0.5, 0.5])

    pitch = 1.0 / resolution
    voxel_grid = mesh.voxelized(pitch)
    filled = np.argwhere(voxel_grid.matrix)

    default_color = "#8b5a2b"
    if hasattr(mesh, "visual") and hasattr(mesh.visual, "vertex_colors") and mesh.visual.vertex_colors is not None:
        colors = mesh.visual.vertex_colors
        avg_color = colors[:, :3].mean(axis=0).astype(int)
        default_color = "#{:02x}{:02x}{:02x}".format(*avg_color)

    voxels = [{"x": int(i[0]), "y": int(i[1]), "z": int(i[2]), "color": default_color} for i in filled]
    shape = voxel_grid.matrix.shape
    aspect = extents[0] / max(extents[2], 0.01)

    return {
        "name": os.path.splitext(os.path.basename(mesh_path))[0],
        "resolution": resolution,
        "boundingBox": {"width": int(shape[0]), "height": int(shape[1]), "depth": int(shape[2])},
        "gridUnits": {"w": max(1, round(2 * aspect)), "d": max(1, round(2 / aspect))},
        "category": "custom",
        "voxels": voxels,
    }
