import os
import tempfile
import trimesh
from backend.voxelizer import voxelize_mesh


def _create_test_mesh():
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
        assert result["resolution"] == 8
        assert "boundingBox" in result
        assert all(k in result["boundingBox"] for k in ("width", "height", "depth"))
        assert "gridUnits" in result
        assert all(k in result["gridUnits"] for k in ("w", "d"))
        assert len(result["voxels"]) > 0
        v = result["voxels"][0]
        assert all(k in v for k in ("x", "y", "z", "color"))
        assert v["color"].startswith("#")
    finally:
        os.unlink(mesh_path)


def test_voxelize_mesh_category_defaults_to_custom():
    mesh_path = _create_test_mesh()
    try:
        result = voxelize_mesh(mesh_path, resolution=8)
        assert result["category"] == "custom"
    finally:
        os.unlink(mesh_path)
