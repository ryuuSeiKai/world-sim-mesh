"""Tests for voxelizer.py"""

import json
import os
import tempfile

import pytest

from voxelizer import voxelize_mesh

# A simple cube OBJ: 8 vertices, 6 quad faces
CUBE_OBJ = """\
# Simple cube
v 0.0 0.0 0.0
v 1.0 0.0 0.0
v 1.0 1.0 0.0
v 0.0 1.0 0.0
v 0.0 0.0 1.0
v 1.0 0.0 1.0
v 1.0 1.0 1.0
v 0.0 1.0 1.0

f 1 2 3 4
f 5 6 7 8
f 1 2 6 5
f 2 3 7 6
f 3 4 8 7
f 4 1 5 8
"""


def test_voxelize_mesh_cube():
    """Test that voxelize_mesh produces correct JSON structure from a cube OBJ."""
    obj_path = None
    json_path = None
    try:
        # Create a temp .obj file with the cube mesh
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".obj", delete=False
        ) as obj_file:
            obj_file.write(CUBE_OBJ)
            obj_path = obj_file.name

        # Create a temp path for output JSON
        json_fd, json_path = tempfile.mkstemp(suffix=".json")
        os.close(json_fd)

        # Call voxelize_mesh
        result = voxelize_mesh(
            mesh_path=obj_path,
            output_json_path=json_path,
            resolution=4,
            grid_w=1,
            grid_d=1,
        )

        # Verify the JSON file was written and can be loaded
        assert os.path.exists(json_path)
        with open(json_path, "r") as f:
            data = json.load(f)

        # Check top-level keys exist
        assert "name" in data
        assert "resolution" in data
        assert "boundingBox" in data
        assert "gridUnits" in data
        assert "voxels" in data

        # Check name is derived from the filename (without extension)
        assert isinstance(data["name"], str)
        assert len(data["name"]) > 0

        # Check resolution matches input
        assert data["resolution"] == 4

        # Check boundingBox structure
        bbox = data["boundingBox"]
        assert "width" in bbox
        assert "height" in bbox
        assert "depth" in bbox
        assert isinstance(bbox["width"], int)
        assert isinstance(bbox["height"], int)
        assert isinstance(bbox["depth"], int)

        # Check gridUnits
        grid_units = data["gridUnits"]
        assert grid_units["w"] == 1
        assert grid_units["d"] == 1

        # Check voxels array
        voxels = data["voxels"]
        assert isinstance(voxels, list)
        assert len(voxels) > 0  # A cube should produce some voxels

        # Check each voxel has required fields
        for voxel in voxels:
            assert "x" in voxel
            assert "y" in voxel
            assert "z" in voxel
            assert "color" in voxel
            assert isinstance(voxel["x"], int)
            assert isinstance(voxel["y"], int)
            assert isinstance(voxel["z"], int)
            assert isinstance(voxel["color"], str)
            assert voxel["color"].startswith("#")

    finally:
        # Clean up temp files
        if obj_path and os.path.exists(obj_path):
            os.unlink(obj_path)
        if json_path and os.path.exists(json_path):
            os.unlink(json_path)
