import numpy as np
import torch
from skimage.measure import marching_cubes as _mc


def marching_cubes(volume: torch.Tensor, isovalue: float):
    vol_np = volume.detach().cpu().numpy().astype(np.float32)
    verts, faces, _, _ = _mc(vol_np, level=isovalue)
    return (
        torch.from_numpy(verts.copy()).float(),
        torch.from_numpy(faces.astype(np.int64).copy()).long(),
    )
