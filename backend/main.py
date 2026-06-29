from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from backend.job_store import JobStore

app = FastAPI(title="Space Mesh Voxelizer API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
job_store = JobStore()


@app.get("/api/health")
def health():
    return {"status": "ok", "providers": ["tripo3d", "meshy"]}


@app.post("/api/voxelize", status_code=202)
async def voxelize(
    background_tasks: BackgroundTasks,
    image: UploadFile = File(...),
    provider: str = Form("tripo3d"),
    resolution: int = Form(16),
):
    job_id = job_store.create()
    image_bytes = await image.read()
    background_tasks.add_task(run_pipeline, job_id, image_bytes, provider, resolution)
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = job_store.get(job_id)
    if job is None:
        return {"status": "not_found", "result": None, "error": "Job not found"}
    return job


async def run_pipeline(job_id: str, image_bytes: bytes, provider: str, resolution: int):
    import logging, traceback
    job_store.update(job_id, status="processing")
    try:
        from backend.adapters import get_adapter
        adapter = get_adapter(provider)
        mesh_path = await adapter.image_to_mesh(image_bytes)
        from backend.voxelizer import voxelize_mesh
        result = voxelize_mesh(mesh_path, resolution)
        job_store.complete(job_id, result)
    except Exception as e:
        logging.error("Pipeline failed: %s\n%s", e, traceback.format_exc())
        job_store.fail(job_id, str(e))
