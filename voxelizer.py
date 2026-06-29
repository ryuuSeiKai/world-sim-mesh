"""Voxelize a 3D mesh (.glb/.obj) and output a JSON voxel map."""

import argparse
import json
import os

import numpy as np
import trimesh


def voxelize_mesh(
    mesh_path: str,
    output_json_path: str,
    resolution: int = 16,
    grid_w: int = 1,
    grid_d: int = 1,
) -> dict:
    """Load a mesh, voxelize it, and write a JSON voxel map.

    Args:
        mesh_path: Path to a .glb or .obj mesh file.
        output_json_path: Path where the output JSON will be written.
        resolution: Number of voxels along the longest axis.
        grid_w: Grid width in logical units.
        grid_d: Grid depth in logical units.

    Returns:
        The voxel map dictionary that was written to JSON.
    """
    # Load the mesh
    loaded = trimesh.load(mesh_path)

    # Handle Scene objects (e.g. from .glb files) by extracting the first geometry
    if isinstance(loaded, trimesh.Scene):
        geometries = list(loaded.geometry.values())
        if not geometries:
            raise ValueError(f"No geometry found in scene: {mesh_path}")
        mesh = geometries[0]
    else:
        mesh = loaded

    # Normalize mesh to [0, 1] cube
    # 1. Translate to center at origin
    centroid = mesh.bounding_box.centroid
    mesh.apply_translation(-centroid)

    # 2. Scale by 1/max_dim so the mesh fits in a unit cube
    extents = mesh.bounding_box.extents
    max_dim = max(extents)
    if max_dim > 0:
        mesh.apply_scale(1.0 / max_dim)

    # 3. Translate so the mesh occupies [0, 1] range
    mesh.apply_translation([0.5, 0.5, 0.5])

    # Voxelize with pitch = 1.0 / resolution
    pitch = 1.0 / resolution
    voxel_grid = mesh.voxelized(pitch)

    # Extract filled voxel indices
    filled = np.argwhere(voxel_grid.matrix)

    # Default color for PoC
    default_color = "#8b5a2b"

    # Build voxel list
    voxels = []
    for idx in filled:
        voxels.append(
            {
                "x": int(idx[0]),
                "y": int(idx[1]),
                "z": int(idx[2]),
                "color": default_color,
            }
        )

    # Determine bounding box dimensions from the voxel grid matrix shape
    shape = voxel_grid.matrix.shape

    # Build output structure
    name = os.path.splitext(os.path.basename(mesh_path))[0]
    result = {
        "name": name,
        "resolution": resolution,
        "boundingBox": {
            "width": int(shape[0]),
            "height": int(shape[1]),
            "depth": int(shape[2]),
        },
        "gridUnits": {"w": grid_w, "d": grid_d},
        "voxels": voxels,
    }

    # Write JSON
    with open(output_json_path, "w") as f:
        json.dump(result, f, indent=2)

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Voxelize a 3D mesh to JSON.")
    parser.add_argument("mesh_path", help="Path to input mesh (.glb or .obj)")
    parser.add_argument("output_json_path", help="Path for output JSON file")
    parser.add_argument(
        "--resolution",
        type=int,
        default=16,
        help="Voxel resolution along longest axis (default: 16)",
    )
    parser.add_argument(
        "--grid-w", type=int, default=1, help="Grid width in logical units (default: 1)"
    )
    parser.add_argument(
        "--grid-d", type=int, default=1, help="Grid depth in logical units (default: 1)"
    )

    args = parser.parse_args()
    result = voxelize_mesh(
        args.mesh_path,
        args.output_json_path,
        resolution=args.resolution,
        grid_w=args.grid_w,
        grid_d=args.grid_d,
    )
    print(f"Voxelized '{result['name']}': {len(result['voxels'])} voxels written to {args.output_json_path}")
