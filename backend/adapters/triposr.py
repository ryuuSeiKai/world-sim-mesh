import os
import tempfile

import httpx

from backend.adapters.base import MeshAdapter

TRIPOSR_URL = os.environ.get("TRIPOSR_URL", "http://triposr:8000")


class TripoSRAdapter(MeshAdapter):
    async def image_to_mesh(self, image_bytes: bytes) -> str:
        async with httpx.AsyncClient(timeout=180) as client:
            resp = await client.post(
                f"{TRIPOSR_URL}/generate",
                files={"image": ("image.png", image_bytes, "image/png")},
            )
            resp.raise_for_status()

            tmp = tempfile.NamedTemporaryFile(suffix=".glb", delete=False)
            tmp.write(resp.content)
            tmp.close()
            return tmp.name
