from backend.adapters.tripo3d import Tripo3DAdapter
from backend.adapters.meshy import MeshyAdapter
from backend.adapters.triposr import TripoSRAdapter


def get_adapter(provider: str):
    if provider == "tripo3d":
        return Tripo3DAdapter()
    elif provider == "meshy":
        return MeshyAdapter()
    elif provider == "triposr":
        return TripoSRAdapter()
    else:
        raise ValueError(f"Unknown provider: {provider}. Use 'tripo3d', 'meshy', or 'triposr'.")
