import asyncio
import base64
import os
import tempfile
import httpx
from backend.adapters.base import MeshAdapter

MESHY_API_KEY = os.environ.get("MESHY_API_KEY", "")
MESHY_BASE_URL = "https://api.meshy.ai/v2"


class MeshyAdapter(MeshAdapter):
    async def image_to_mesh(self, image_bytes: bytes) -> str:
        if not MESHY_API_KEY:
            raise ValueError("MESHY_API_KEY environment variable is not set")
        headers = {"Authorization": f"Bearer {MESHY_API_KEY}"}
        async with httpx.AsyncClient(timeout=120) as client:
            data_uri = f"data:image/png;base64,{base64.b64encode(image_bytes).decode()}"
            task_resp = await client.post(f"{MESHY_BASE_URL}/image-to-3d",
                headers={**headers, "Content-Type": "application/json"},
                json={"image_url": data_uri, "ai_model": "meshy-4"})
            task_resp.raise_for_status()
            task_id = task_resp.json()["result"]

            for _ in range(60):
                r = await client.get(f"{MESHY_BASE_URL}/image-to-3d/{task_id}", headers=headers)
                r.raise_for_status()
                data = r.json()
                if data["status"] == "SUCCEEDED":
                    model_url = data["model_urls"]["glb"]
                    break
                elif data["status"] == "FAILED":
                    raise RuntimeError(f"Meshy failed: {data.get('task_error', {}).get('message', 'unknown')}")
                await asyncio.sleep(3)
            else:
                raise TimeoutError("Meshy timed out")

            mesh_resp = await client.get(model_url)
            mesh_resp.raise_for_status()
            tmp = tempfile.NamedTemporaryFile(suffix=".glb", delete=False)
            tmp.write(mesh_resp.content)
            tmp.close()
            return tmp.name
