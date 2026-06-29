import asyncio
import os
import tempfile
import httpx
from backend.adapters.base import MeshAdapter

TRIPO3D_API_KEY = os.environ.get("TRIPO3D_API_KEY", "")
TRIPO3D_BASE_URL = "https://api.tripo3d.ai/v2/openapi"


class Tripo3DAdapter(MeshAdapter):
    async def image_to_mesh(self, image_bytes: bytes) -> str:
        if not TRIPO3D_API_KEY:
            raise ValueError("TRIPO3D_API_KEY environment variable is not set")
        headers = {"Authorization": f"Bearer {TRIPO3D_API_KEY}"}
        async with httpx.AsyncClient(timeout=120) as client:
            upload_resp = await client.post(f"{TRIPO3D_BASE_URL}/upload", headers=headers,
                files={"file": ("image.png", image_bytes, "image/png")})
            upload_resp.raise_for_status()
            image_token = upload_resp.json()["data"]["image_token"]

            task_resp = await client.post(f"{TRIPO3D_BASE_URL}/task",
                headers={**headers, "Content-Type": "application/json"},
                json={"type": "image_to_model", "file": {"type": "png", "file_token": image_token}})
            task_resp.raise_for_status()
            task_id = task_resp.json()["data"]["task_id"]

            for _ in range(60):
                r = await client.get(f"{TRIPO3D_BASE_URL}/task/{task_id}", headers=headers)
                r.raise_for_status()
                data = r.json()["data"]
                if data["status"] == "success":
                    model_url = data["output"]["model"]
                    break
                elif data["status"] == "failed":
                    raise RuntimeError(f"Tripo3D task failed: {data.get('message', 'unknown')}")
                await asyncio.sleep(3)
            else:
                raise TimeoutError("Tripo3D timed out")

            mesh_resp = await client.get(model_url)
            mesh_resp.raise_for_status()
            tmp = tempfile.NamedTemporaryFile(suffix=".glb", delete=False)
            tmp.write(mesh_resp.content)
            tmp.close()
            return tmp.name
